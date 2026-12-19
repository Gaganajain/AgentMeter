"""Checks that the project is set up correctly. Costs nothing to run.

Run it with:  python check_setup.py
"""
import os
from pathlib import Path

import requests
import yaml
from dotenv import load_dotenv

HERE = Path(__file__).parent
API = "https://openrouter.ai/api/v1"

problems = 0


def report(ok, message):
    """Print one result line and count the problems."""
    global problems
    print(("[ OK ] " if ok else "[FIX ] ") + message)
    if not ok:
        problems += 1


# 1. Can we read the settings?
config = yaml.safe_load((HERE / "config.yaml").read_text(encoding="utf-8"))
report(True, f"config.yaml loaded, {len(config['agents'])} agents")

# 2. Does each model exist, and is our price still right?
response = requests.get(f"{API}/models", timeout=30)
response.raise_for_status()
live_models = {m["id"]: m for m in response.json()["data"]}

for agent in config["agents"]:
    live = live_models.get(agent["model"])
    if live is None:
        report(False, f"{agent['name']}: model {agent['model']} not found on OpenRouter")
        continue
    # OpenRouter gives the price per single token; we use per million.
    live_in = float(live["pricing"]["prompt"]) * 1_000_000
    live_out = float(live["pricing"]["completion"]) * 1_000_000
    same = (abs(live_in - agent["price_input"]) < 0.01
            and abs(live_out - agent["price_output"]) < 0.01)
    report(same, f"{agent['name']}: config ${agent['price_input']:.2f} in / "
                 f"${agent['price_output']:.2f} out, live ${live_in:.2f} / ${live_out:.2f}")

# 3. Is the API key there, and does OpenRouter accept it?
load_dotenv(HERE / ".env")
key = os.getenv("OPENROUTER_API_KEY", "").strip()
if not key:
    report(False, "No API key yet: copy .env.example to .env and paste your key")
else:
    response = requests.get(f"{API}/key", timeout=30,
                            headers={"Authorization": f"Bearer {key}"})
    report(response.ok, f"API key check: {'accepted' if response.ok else 'rejected'}")

print("\nAll good!" if problems == 0 else f"\n{problems} thing(s) to fix, see [FIX ] above.")
