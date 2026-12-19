"""Try one agent on one task, once, and watch what it does.

Run it with:  python try_agent.py --agent haiku --task 1
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

import yaml
from dotenv import dotenv_values

from agent import cost_inr, run_agent
from hidden_tests import run_hidden_tests

HERE = Path(__file__).parent
sys.stdout.reconfigure(encoding="utf-8")  # so the rupee sign prints on Windows

parser = argparse.ArgumentParser()
parser.add_argument("--agent", default="haiku", help="a name from config.yaml")
parser.add_argument("--task", type=int, default=1, help="task number")
options = parser.parse_args()

config = yaml.safe_load((HERE / "config.yaml").read_text(encoding="utf-8"))
api_key = dotenv_values(HERE / ".env").get("OPENROUTER_API_KEY")
if not api_key:
    sys.exit("No API key found. Put it in the .env file first.")

agent = next((a for a in config["agents"] if a["name"] == options.agent), None)
task_dir = next((HERE / "tasks").glob(f"task_{options.task:02d}_*"), None)
if agent is None or task_dir is None:
    sys.exit("Unknown agent or task number.")
meta = json.loads((task_dir / "meta.json").read_text(encoding="utf-8"))

print(f"{agent['name']} on {meta['title']} ({meta['difficulty']})\n")
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work_dir:
    shutil.copytree(task_dir / "starter", work_dir, dirs_exist_ok=True)
    task_text = (task_dir / "task.md").read_text(encoding="utf-8")
    stats = run_agent(agent, task_text, work_dir, api_key, config, log=print)
    passed = run_hidden_tests(work_dir, task_dir, config["test_timeout_sec"])

total = meta["tests_total"]
print(f"\nResult:       {'SUCCESS' if passed == total else 'FAILED'} "
      f"({passed}/{total} hidden tests passed)")
print(f"Said done:    {stats['finished']}")
print(f"Time:         {stats['wall_time_sec']} seconds")
print(f"Steps:        {stats['steps_used']} (tools used {stats['tool_calls']} times)")
print(f"Tokens:       {stats['input_tokens']} in, {stats['output_tokens']} out")
print(f"API cost:     ₹{cost_inr(agent, stats, config):.4f}")
print(f"  (OpenRouter itself says ₹{stats['reported_cost_usd'] * config['usd_to_inr']:.4f})")
if stats["timed_out"]:
    print("The agent ran out of time.")
if stats["error"]:
    print("Error:       ", stats["error"])
