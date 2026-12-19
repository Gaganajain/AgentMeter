"""A simple coding agent. Every model gets this same loop, so the test is fair.

The loop: ask the model what to do -> do it -> tell it the result -> repeat,
until it says "done", runs out of steps, or runs out of time.
"""
import json
import re
import shlex
import threading
import time
from pathlib import Path

import requests

from sandbox import run_python

# Where to send requests. Both services understand the same message format.
API_URLS = {
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "anthropic": "https://api.anthropic.com/v1/chat/completions",
}
COMMAND_TIMEOUT_SEC = 30    # limit for one command the agent runs
MAX_RESULT_CHARS = 8000     # longer results are cut, to keep costs sane
MAX_TRIES = 5               # how often to try one request when the API is busy

SYSTEM_PROMPT = """You are a coding agent working in a small Python project folder.
Use the tools to read files, write files and run code until the task is complete.
Check your work by running it. Only standard Python and pytest are available.
When you are finished, call the `done` tool."""


def make_tool(name, description, **parameters):
    """Describe one tool in the format the API expects."""
    return {"type": "function", "function": {
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {p: {"type": "string", "description": d}
                           for p, d in parameters.items()},
            "required": list(parameters),
        }}}


TOOLS = [
    make_tool("read_file", "Read a file.", path="File path, e.g. cart.py"),
    make_tool("write_file", "Create a file, or replace its whole content.",
              path="File path, e.g. cart.py", content="The full new file content"),
    make_tool("run_command", "Run one Python or pytest command. There is no shell, so "
              "no pipes, redirects or '&&'. Output and errors are both returned.",
              command="e.g. 'python cart.py' or 'pytest -q'"),
    make_tool("done", "Say that the task is complete."),
]


# ---------- The tools ----------

def safe_path(work_dir, path):
    """Turn a path from the agent into a real one, but only inside its folder."""
    root = Path(work_dir).resolve()
    full = (root / path).resolve()
    if not full.is_relative_to(root):
        raise ValueError("path is outside the project folder")
    return full


def use_tool(name, args, work_dir, time_left):
    """Do what the agent asked. Returns the text that the agent gets to see."""
    try:
        if name == "read_file":
            result = safe_path(work_dir, args["path"]).read_text(encoding="utf-8")
        elif name == "write_file":
            file = safe_path(work_dir, args["path"])
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(args["content"], encoding="utf-8")
            result = "File saved."
        elif name == "run_command":
            result = run_command(args["command"], work_dir, time_left)
        else:
            result = f"Error: there is no tool called {name}"
    except KeyError as missing:
        result = f"Error: missing argument {missing}"
    except (OSError, ValueError, TypeError) as problem:
        result = f"Error: {problem}"
    if len(result) > MAX_RESULT_CHARS:
        result = result[:MAX_RESULT_CHARS] + "\n... (cut, too long)"
    return result


def run_command(command, work_dir, time_left):
    # Some models send code as:  python - << 'PY' ...code... PY
    heredoc = re.fullmatch(r"python3? -? *<<\s*['\"]?(\w+)['\"]?[ \t]*\n(.*)\n\1\s*",
                           command.strip().replace("\r\n", "\n"), re.DOTALL)
    if heredoc:
        words = ["python", "-c", heredoc.group(2)]
    else:
        words = [w for w in shlex.split(command) if w != "2>&1"]
        if any(w in ("&&", "||", "|", ";", ">", ">>", "<", "<<") for w in words):
            return "Error: there is no shell. Send one plain python or pytest command."

    if words and words[0] in ("python", "python3"):
        python_args = words[1:]
    elif words and words[0] == "pytest":
        python_args = ["-m", "pytest", "-p", "no:cacheprovider", *words[1:]]
    else:
        return "Error: only 'python ...' and 'pytest ...' commands are allowed"
    limit = max(1, min(COMMAND_TIMEOUT_SEC, time_left))
    code, output, timed_out = run_python(python_args, work_dir, limit)
    if timed_out:
        return f"{output}\nStopped: the command took too long."
    return f"{output}\n(exit code {code})"


# ---------- Talking to the model ----------

def call_model(agent, messages, api_key, max_output_tokens, deadline):
    """Send the conversation to the model. Retries short outages.

    The request runs in a side thread, so we can stop waiting at the deadline.
    """
    answer = {}

    def send():
        try:
            response = requests.post(
                API_URLS[agent.get("provider", "openrouter")],
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": agent["model"], "messages": messages, "tools": TOOLS,
                      "max_tokens": max_output_tokens},
                timeout=300)
            answer["status"] = response.status_code
            answer["data"] = response.json()
        except (requests.RequestException, ValueError) as problem:
            answer["status"] = 0
            answer["data"] = {"error": {"message": type(problem).__name__}}

    for attempt in range(MAX_TRIES):
        answer.clear()
        thread = threading.Thread(target=send, daemon=True)
        thread.start()
        thread.join(max(0, deadline - time.time()))
        if thread.is_alive():
            raise TimeoutError
        data = answer["data"]
        if data.get("choices"):
            return data
        # Retry only problems that may go away: no connection, rate limit, server error.
        status = answer["status"]
        if attempt < MAX_TRIES - 1 and (status in (0, 200, 429) or status >= 500):
            time.sleep(min(5 * (attempt + 1), max(0, deadline - time.time())))
        else:
            break
    message = data.get("error", {}).get("message", "no answer")
    raise RuntimeError(f"API error {status}: {message}")


# ---------- The loop ----------

def run_agent(agent, task_text, work_dir, api_key, config, log=lambda line: None):
    """Run one agent on one task. Returns everything we measured."""
    stats = {"input_tokens": 0, "output_tokens": 0, "reported_cost_usd": 0.0,
             "steps_used": 0, "tool_calls": 0, "finished": False,
             "timed_out": False, "error": ""}
    start = time.time()
    deadline = start + config["run_timeout_sec"]

    files = [str(p.relative_to(work_dir)) for p in sorted(Path(work_dir).rglob("*"))
             if p.is_file()]
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"{task_text}\n\nFiles in the folder: {', '.join(files)}"},
    ]

    said_text = False  # did the model just answer in words, without a tool?
    try:
        while stats["steps_used"] < config["max_steps"] and not stats["finished"]:
            if time.time() >= deadline:
                raise TimeoutError
            stats["steps_used"] += 1
            data = call_model(agent, messages, api_key, config["max_output_tokens"], deadline)

            usage = data.get("usage") or {}
            stats["input_tokens"] += usage.get("prompt_tokens", 0)
            stats["output_tokens"] += usage.get("completion_tokens", 0)
            stats["reported_cost_usd"] += usage.get("cost") or 0

            reply = data["choices"][0]["message"]
            calls = reply.get("tool_calls") or []
            messages.append(reply)

            if not calls:
                log(f"step {stats['steps_used']}: text only, no tool used")
                cut_off = data["choices"][0].get("finish_reason") == "length"
                has_text = bool((reply.get("content") or "").strip()) and not cut_off
                if has_text and said_text:
                    stats["finished"] = True  # said it twice in words: accept that as done
                said_text = has_text
                messages.append({"role": "user", "content":
                                 "Your reply was too long and got cut off, so nothing was "
                                 "saved. Continue in smaller steps, one file at a time."
                                 if cut_off else "Use a tool to continue, or call `done`."})
            else:
                said_text = False

            for call in calls:
                stats["tool_calls"] += 1
                name = call["function"]["name"]
                try:
                    args = json.loads(call["function"]["arguments"] or "{}")
                except json.JSONDecodeError:
                    args = None
                    call["function"]["arguments"] = "{}"  # keep the history valid

                if name == "done":
                    stats["finished"] = True
                    result = "OK"
                elif not isinstance(args, dict):
                    result = "Error: the tool arguments were not valid JSON"
                else:
                    result = use_tool(name, args, work_dir, deadline - time.time())

                detail = (args or {}).get("path") or (args or {}).get("command") or "" \
                    if isinstance(args, dict) else "(broken arguments)"
                log(f"step {stats['steps_used']}: {name} {detail}")
                messages.append({"role": "tool", "tool_call_id": call["id"],
                                 "content": result})
    except TimeoutError:
        stats["timed_out"] = True
    except Exception as problem:  # one bad run must never stop the whole experiment
        stats["error"] = f"{type(problem).__name__}: {problem}"

    stats["messages"] = messages
    stats["wall_time_sec"] = round(time.time() - start, 1)
    return stats


def cost_inr(agent, stats, config):
    """API cost in rupees: tokens x the prices in config.yaml."""
    usd = (stats["input_tokens"] * agent["price_input"]
           + stats["output_tokens"] * agent["price_output"]) / 1_000_000
    return usd * config["usd_to_inr"]
