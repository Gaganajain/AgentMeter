"""Try one agent on one task, once, and watch what it does. Saves no results row.

Run it with:  python try_agent.py --agent haiku --task 1
"""
import argparse
import sys

from runner import check_keys, choose_agents, choose_tasks, load_settings, run_once
from sandbox import prepare_sandbox

sys.stdout.reconfigure(encoding="utf-8")  # so the rupee sign prints on Windows
parser = argparse.ArgumentParser()
parser.add_argument("--agent", default="haiku", help="a name from config.yaml")
parser.add_argument("--task", default="1", help="task number")
options = parser.parse_args()

config, keys = load_settings()
agent = choose_agents(config, options.agent)[0]
task_dir = choose_tasks(options.task)[0]
check_keys([agent], keys)
prepare_sandbox()

print(f"{agent['name']} on {task_dir.name}\n")
row = run_once(agent, task_dir, "try", config, keys, log=print)

print(f"\nResult:    {'SUCCESS' if row['success'] else 'FAILED'} "
      f"({row['tests_passed']}/{row['tests_total']} hidden tests passed)")
print(f"Time:      {row['wall_time_sec']} seconds")
print(f"Steps:     {row['steps_used']} (tools used {row['tool_calls']} times)")
print(f"Tokens:    {row['input_tokens']} in, {row['output_tokens']} out")
print(f"API cost:  ₹{row['api_cost_inr']:.4f} from our price table")
if row["reported_cost_inr"]:
    print(f"           ₹{row['reported_cost_inr']:.4f} charged by OpenRouter")
if row["timed_out"]:
    print("The agent ran out of time.")
if row["error"]:
    print("Error:    ", row["error"])
