"""Runs every agent on every task several times and saves each run.

Examples:
  python runner.py --agents haiku --tasks 1-2     a small test
  python runner.py                                everything in config.yaml
  python runner.py --fresh                        start over with an empty file

Results go to results/results.csv, one row per run. If you stop it half way,
run the same command again: finished runs are skipped, failed calls are retried.
"""
import argparse
import csv
import json
import shutil
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from dotenv import dotenv_values

from agent import cost_inr, run_agent
from hidden_tests import run_hidden_tests
from sandbox import prepare_sandbox

HERE = Path(__file__).parent
RESULTS = HERE / "results" / "results.csv"
TRANSCRIPTS = HERE / "results" / "transcripts"

COLUMNS = ["run_id", "agent", "model", "task_id", "difficulty", "attempt",
           "input_tokens", "output_tokens", "api_cost_inr", "reported_cost_inr",
           "wall_time_sec", "steps_used", "tool_calls", "tests_passed",
           "tests_total", "success", "timed_out", "error"]


# ---------- Loading things ----------

def load_settings():
    """Read config.yaml and the API keys, e.g. {"openrouter": "sk-..."}."""
    config = yaml.safe_load((HERE / "config.yaml").read_text(encoding="utf-8"))
    env = dotenv_values(HERE / ".env")
    keys = {"openrouter": env.get("OPENROUTER_API_KEY"),
            "anthropic": env.get("ANTHROPIC_API_KEY")}
    return config, keys


def check_keys(agents, keys):
    """Stop early if a chosen agent needs a key that is not in .env."""
    for agent in agents:
        provider = agent.get("provider", "openrouter")
        if not keys[provider]:
            sys.exit(f"{agent['name']} needs {provider.upper()}_API_KEY in the .env file.")


def choose_agents(config, text):
    """Turn "haiku,sonnet" into a list of agents. "all" means every agent."""
    if text == "all":
        return config["agents"]
    by_name = {agent["name"]: agent for agent in config["agents"]}
    names = text.split(",")
    unknown = [name for name in names if name not in by_name]
    if unknown:
        sys.exit(f"Unknown agent {unknown}. Choose from: {', '.join(by_name)}")
    return [by_name[name] for name in names]


def choose_tasks(text):
    """Turn "1-3,5" into a list of task folders. "all" means every task."""
    folders = {int(p.name.split("_")[1]): p
               for p in sorted((HERE / "tasks").glob("task_*"))}
    if text == "all":
        return list(folders.values())
    numbers = []
    for part in text.split(","):
        first, _, last = part.partition("-")
        numbers += range(int(first), int(last or first) + 1)
    unknown = [n for n in numbers if n not in folders]
    if unknown:
        sys.exit(f"Unknown task numbers: {unknown}")
    return [folders[n] for n in numbers]


# ---------- One run ----------

def run_once(agent, task_dir, attempt, config, keys, log=lambda line: None):
    """Run one agent on one task in a fresh temp folder. Returns one result row."""
    meta = json.loads((task_dir / "meta.json").read_text(encoding="utf-8"))
    row = dict.fromkeys(COLUMNS, 0)
    row.update(run_id=f"{agent['name']}__{meta['id']}__{attempt}",
               agent=agent["name"], model=agent["model"], task_id=meta["id"],
               difficulty=meta["difficulty"], attempt=attempt,
               tests_total=meta["tests_total"],
               success=False, timed_out=False, error="")
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work_dir:
            shutil.copytree(task_dir / "starter", work_dir, dirs_exist_ok=True)
            task_text = (task_dir / "task.md").read_text(encoding="utf-8")

            api_key = keys[agent.get("provider", "openrouter")]
            stats = run_agent(agent, task_text, work_dir, api_key, config, log)
            messages = stats.pop("messages")
            row.update({k: v for k, v in stats.items() if k in COLUMNS})
            row["api_cost_inr"] = round(cost_inr(agent, stats, config), 6)
            row["reported_cost_inr"] = round(
                stats["reported_cost_usd"] * config["usd_to_inr"], 6)

            # Keep the whole conversation, so we can see later why a run failed.
            TRANSCRIPTS.mkdir(parents=True, exist_ok=True)
            (TRANSCRIPTS / f"{row['run_id']}.json").write_text(
                json.dumps(messages, indent=1, ensure_ascii=False), encoding="utf-8")

            # Only now do the hidden tests enter the folder.
            row["tests_passed"] = run_hidden_tests(
                work_dir, task_dir, config["test_timeout_sec"])
    except Exception as problem:  # log it and carry on with the next run
        row["error"] = row["error"] or f"{type(problem).__name__}: {problem}"
    row["error"] = " ".join(str(row["error"]).split())
    row["success"] = row["tests_passed"] == row["tests_total"] and not row["error"]
    return row


# ---------- The results file ----------

def load_finished_rows():
    """Read earlier results. Rows with an error are dropped so they run again."""
    if not RESULTS.exists():
        return []
    with RESULTS.open(encoding="utf-8", newline="") as file:
        return [row for row in csv.DictReader(file) if not row["error"]]


def save_rows(rows, mode):
    """Write rows to the CSV. mode "w" replaces the file, "a" adds to it."""
    with RESULTS.open(mode, encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS)
        if mode == "w":
            writer.writeheader()
        writer.writerows(rows)


# ---------- The whole experiment ----------

def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    parser = argparse.ArgumentParser()
    parser.add_argument("--agents", default="all", help="e.g. haiku or haiku,sonnet")
    parser.add_argument("--tasks", default="all", help="e.g. 1-2 or 1,3,5")
    parser.add_argument("--attempts", type=int, help="runs per task (default: config.yaml)")
    parser.add_argument("--fresh", action="store_true",
                        help="start over (the old results file is kept as a backup)")
    options = parser.parse_args()

    config, keys = load_settings()
    agents = choose_agents(config, options.agents)
    tasks = choose_tasks(options.tasks)
    attempts = options.attempts or config["attempts_per_task"]
    check_keys(agents, keys)
    prepare_sandbox()

    if options.fresh and RESULTS.exists():
        RESULTS.rename(RESULTS.with_name(f"backup_{time.strftime('%Y%m%d_%H%M%S')}.csv"))
    finished = load_finished_rows()
    save_rows(finished, "w")
    finished_ids = {row["run_id"] for row in finished}

    jobs = [(agent, task, attempt) for task in tasks for agent in agents
            for attempt in range(1, attempts + 1)
            if f"{agent['name']}__{task.name}__{attempt}" not in finished_ids]
    already_done = len(tasks) * len(agents) * attempts - len(jobs)
    print(f"{len(jobs)} runs to do, {already_done} already done.")

    # Several runs happen at the same time. The lock makes them take turns
    # when they save a row or count the money.
    lock = threading.Lock()
    totals = {"spent": 0, "done": 0, "no_credit": False}

    def do_job(job):
        agent, task, attempt = job
        if totals["spent"] >= config["max_spend_inr"] or totals["no_credit"]:
            return
        row = run_once(agent, task, attempt, config, keys)
        with lock:
            save_rows([row], "a")
            totals["spent"] += row["api_cost_inr"]
            totals["done"] += 1
            if "API error 402" in row["error"] or "credit balance" in row["error"]:
                totals["no_credit"] = True  # no point in starting more runs
            result = "ERROR" if row["error"] else "pass" if row["success"] else "FAIL"
            print(f"[{totals['done']}/{len(jobs)}] {agent['name']} | {task.name} | "
                  f"try {attempt}: {result} {row['tests_passed']}/{row['tests_total']} tests, "
                  f"{row['wall_time_sec']}s, ₹{row['api_cost_inr']:.3f} {row['error']}")

    with ThreadPoolExecutor(max_workers=config["parallel_runs"]) as pool:
        list(pool.map(do_job, jobs))

    if totals["no_credit"]:
        print("Stopped: your API account is out of credit. Add some, then run "
              "the same command again to continue.")
    spent = totals["spent"]
    if spent >= config["max_spend_inr"]:
        print(f"Stopped: this session reached the ₹{config['max_spend_inr']} limit.")
    print(f"\nFinished. This session cost ₹{spent:.2f}. Results: {RESULTS}")


if __name__ == "__main__":
    main()
