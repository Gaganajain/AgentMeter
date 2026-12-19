"""Turns results.csv into the "beyond tokens" numbers. Uses no AI, costs nothing.

Run it with:  python metrics.py

The dashboard uses the same functions, so both always show the same numbers.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

HERE = Path(__file__).parent
RESULTS = HERE / "results" / "results.csv"


def load_config():
    return yaml.safe_load((HERE / "config.yaml").read_text(encoding="utf-8"))


def load_runs(path=RESULTS):
    """Read the runs and add two columns: cost_inr and fix_minutes.

    Runs with an error (for example, the API was down) are left out: they say
    nothing about how good the agent is.
    """
    runs = pd.read_csv(path)
    runs = runs[runs["error"].isna()].copy()
    runs["success"] = runs["success"].astype(bool)

    # What OpenRouter really charged. Without that number, use our price table.
    runs["cost_inr"] = runs["reported_cost_inr"].where(
        runs["reported_cost_inr"] > 0, runs["api_cost_inr"])

    minutes = {}
    for file in (HERE / "tasks").glob("*/meta.json"):
        meta = json.loads(file.read_text(encoding="utf-8"))
        minutes[meta["id"]] = meta["est_human_fix_minutes"]
    runs["fix_minutes"] = runs["task_id"].map(minutes)
    return runs


def summarise(runs, hourly_rate, attempts, by=("agent",)):
    """One row of metrics per agent (or per agent and difficulty)."""
    rows = []
    for names, group in runs.groupby(list(by), sort=False):
        failed = group[~group["success"]]
        api_cost = group["cost_inr"].sum()
        human_cost = failed["fix_minutes"].sum() / 60 * hourly_rate
        successes = group["success"].sum()

        # Consistency: of the tasks with all attempts done, how many always passed?
        tasks = group.groupby("task_id")["success"].agg(["count", "all"])
        tasks = tasks[tasks["count"] >= attempts]

        rows.append({
            **dict(zip(by, names)),
            "runs": len(group),
            "success_rate": successes / len(group) * 100,
            "avg_api_cost": api_cost / len(group),
            "avg_time_sec": group["wall_time_sec"].mean(),
            "cost_per_success": api_cost / successes if successes else float("nan"),
            "wasted_spend": failed["cost_inr"].sum(),
            "human_fix_cost": human_cost,
            "true_cost_per_task": (api_cost + human_cost) / len(group),
            "consistency": tasks["all"].mean() * 100 if len(tasks) else float("nan"),
        })
    return pd.DataFrame(rows)


def times(number):
    """Write a ratio in a short way: 3 -> "3x", 1.24 -> "1.2x"."""
    return f"{number:.0f}×" if number >= 10 else f"{number:.1f}×".replace(".0×", "×")


def make_insight(table):
    """One sentence that says what the numbers mean. Always based on the data."""
    if len(table) < 2:
        return "Run at least two agents to compare them."
    cheap = table.loc[table["avg_api_cost"].idxmin()]
    best = table.loc[table["true_cost_per_task"].idxmin()]
    if cheap["agent"] == best["agent"]:
        second = table.drop(best.name)
        second = second.loc[second["true_cost_per_task"].idxmin()]
        return (f"{best['agent']} is the cheapest per run and stays the cheapest after "
                f"counting human fixes: ₹{best['true_cost_per_task']:,.2f} per task, "
                f"against ₹{second['true_cost_per_task']:,.2f} for {second['agent']}.")
    return (f"{cheap['agent']} looks {times(best['avg_api_cost'] / cheap['avg_api_cost'])} "
            f"cheaper per run than {best['agent']}, but really costs "
            f"{times(cheap['true_cost_per_task'] / best['true_cost_per_task'])} more per task "
            f"once you count fixing its failures.")


def recommend(table, budget):
    """Pick the agent with the lowest true cost whose API cost fits the budget."""
    fits = table[table["avg_api_cost"] <= budget]
    if fits.empty:
        cheapest = table.loc[table["avg_api_cost"].idxmin()]
        return None, (f"No agent fits this budget. The cheapest is {cheapest['agent']}, "
                      f"at ₹{cheapest['avg_api_cost']:.2f} per run.")
    best = fits.loc[fits["true_cost_per_task"].idxmin()]
    return best["agent"], (f"It passed {best['success_rate']:.0f}% of these tasks at "
                           f"₹{best['avg_api_cost']:.2f} per run, and has the lowest true cost "
                           f"within your budget: ₹{best['true_cost_per_task']:,.2f} per task.")


def coverage_warnings(runs):
    """Comparing agents is only fair if they did the same tasks equally often."""
    counts = runs.pivot_table(index="task_id", columns="agent", values="run_id",
                              aggfunc="count", fill_value=0)
    uneven = counts[counts.nunique(axis=1) > 1]
    if uneven.empty:
        return []
    return [f"The agents did not do the same runs yet ({len(uneven)} tasks differ), "
            "so do not compare them."]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default=RESULTS, help="another results file")
    options = parser.parse_args()
    if not Path(options.file).exists():
        sys.exit("No results yet. Run runner.py first.")

    config = load_config()
    runs = load_runs(options.file)
    if runs.empty:
        sys.exit("There are no finished runs in the results file.")
    skipped = len(pd.read_csv(options.file)) - len(runs)

    for title, by in (("PER AGENT", ["agent"]),
                      ("PER AGENT AND DIFFICULTY", ["agent", "difficulty"])):
        table = summarise(runs, config["developer_hourly_rate_inr"],
                          config["attempts_per_task"], by)
        # Turn the table on its side, so it fits on the screen.
        table = table.set_index(by).T
        print(f"\n{title}  (money in ₹, rates in %)")
        print(table.to_string(float_format=lambda x: f"{x:.2f}", na_rep="-"))

    print()
    for warning in coverage_warnings(runs):
        print("Note:", warning)
    if skipped:
        print(f"Note: {skipped} runs with errors were left out.")


if __name__ == "__main__":
    main()
