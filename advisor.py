"""Turns a founder's idea into a list of small coding tasks, with the help of Claude Haiku.

The AI only guesses WHAT has to be built. Accuracy, cost and time never come from the AI:
the dashboard works them out from our own test results.
"""
import json
import os

import requests
from dotenv import dotenv_values

from metrics import HERE

API_URL = "https://api.anthropic.com/v1/chat/completions"
MODEL = "claude-haiku-5-5"
LEVELS = ("easy", "medium", "hard")
TEST_TASKS = sorted(path.parent.name for path in (HERE / "tasks").glob("*/meta.json"))

PROMPT = """You help founders plan the first version of a software product.
The founder describes an idea. Split the first version into 5 to 8 parts, and estimate how many
small coding tasks each part needs.

One small coding task is about one function or one class with clear rules:
- easy: one simple function, such as checking a password or formatting a price
- medium: a class or a bug fix with several rules, such as a shopping cart or splitting expenses
- hard: several connected rules and edge cases, such as recurring bookings or a formula parser

Write for someone who does not code. Use plain, short words. Do not name or recommend AI models,
and do not mention prices or time. If the text is not an idea for software, return an empty list
of parts and ask for what is missing in "summary".

For every part, "similar" names the one test from the list below whose logic is closest to that
part. Use "none" when nothing on the list is really alike, such as payments, maps or design.

Reply with JSON only, in this form:
{"summary": "one sentence that repeats what they are building",
 "parts": [{"name": "Login", "level": "easy", "tasks": 4, "why": "at most 12 words",
            "similar": "name from the list or none"}],
 "watch_out": "the one part a person should check carefully, and why, in one sentence"}

Tests: """ + ", ".join(TEST_TASKS)


class AdvisorError(Exception):
    """Something went wrong. The message can be shown to the visitor."""


def read_plan(text):
    """Check the AI's answer, so a strange reply can never break the page."""
    try:
        data = json.loads(text[text.index("{"):text.rindex("}") + 1])
        parts = [{"name": str(p["name"])[:60], "level": p["level"],
                  "tasks": min(max(int(p["tasks"]), 1), 50), "why": str(p.get("why", ""))[:160],
                  "similar": p.get("similar") if p.get("similar") in TEST_TASKS else None}
                 for p in data["parts"][:10] if p["level"] in LEVELS]
        return {"summary": str(data["summary"])[:400], "parts": parts,
                "watch_out": str(data.get("watch_out", ""))[:400]}
    except (ValueError, KeyError, TypeError):
        raise AdvisorError("The plan came back in a form we could not read. Please try again.")


def make_plan(idea):
    """Ask Claude Haiku to split the idea into parts. Costs about ₹0.10."""
    # .env on your own computer, the host's secret settings when the app is online
    key = dotenv_values(HERE / ".env").get("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise AdvisorError("The planner has no API key yet. The owner of this site can add "
                           "ANTHROPIC_API_KEY to the .env file or the host's secrets.")
    try:
        response = requests.post(
            API_URL, timeout=60, headers={"Authorization": f"Bearer {key}"},
            json={"model": MODEL, "max_tokens": 6000,
                  "messages": [{"role": "system", "content": PROMPT},
                               {"role": "user", "content": idea[:2000]}]})
    except requests.RequestException:
        raise AdvisorError("We could not reach the planner. Check your internet connection "
                           "and try again.")
    if not response.ok:
        raise AdvisorError(f"The planner is not available right now (error "
                           f"{response.status_code}). Please try again in a minute.")
    return read_plan(response.json()["choices"][0]["message"].get("content") or "")
