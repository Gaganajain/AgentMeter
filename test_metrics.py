"""Checks the maths in metrics.py with small numbers worked out by hand.

Run it with:  python -m pytest test_metrics.py
"""
import pandas as pd
import pytest

from metrics import (comparable_runs, likely_accuracy, load_runs, make_insight, plan_costs,
                     price_only_costs, recommend, summarise)


def make_runs(*rows):
    columns = ["agent", "task_id", "success", "cost_inr", "wall_time_sec", "fix_minutes"]
    runs = pd.DataFrame(rows, columns=columns)
    runs["run_id"] = range(len(runs))
    return runs


def test_metrics_by_hand():
    runs = make_runs(
        ("cheap", "t1", True, 1, 10, 15),
        ("cheap", "t1", True, 1, 10, 15),
        ("cheap", "t2", True, 2, 20, 60),
        ("cheap", "t2", False, 4, 40, 60),
    )
    row = summarise(runs, hourly_rate=800, attempts=2).iloc[0]
    assert row["runs"] == 4
    assert row["success_rate"] == 75            # 3 of 4 passed
    assert row["avg_api_cost"] == 2             # 8 / 4
    assert row["avg_time_sec"] == 20            # 80 / 4
    assert row["cost_per_success"] == pytest.approx(8 / 3)
    assert row["wasted_spend"] == 4             # the one failed run
    assert row["human_fix_cost"] == 800         # 60 minutes at 800 per hour
    assert row["true_cost_per_task"] == 202     # (8 + 800) / 4
    assert row["consistency"] == 50             # t1 always passed, t2 did not


def test_no_success_and_unfinished_attempts():
    runs = make_runs(("bad", "t1", False, 1, 10, 30))
    row = summarise(runs, hourly_rate=600, attempts=3).iloc[0]
    assert pd.isna(row["cost_per_success"])     # cannot divide by zero successes
    assert pd.isna(row["consistency"])          # only 1 of 3 attempts done
    assert row["true_cost_per_task"] == 301     # 1 + 300


def test_cheap_agent_can_cost_more():
    runs = make_runs(("cheap", "t1", False, 1, 5, 60), ("cheap", "t2", True, 1, 5, 60),
                     ("dear", "t1", True, 50, 5, 60), ("dear", "t2", True, 50, 5, 60))
    table = summarise(runs, 800, 1).set_index("agent")
    assert table.loc["cheap", "true_cost_per_task"] == 401
    assert table.loc["dear", "true_cost_per_task"] == 50

    table = table.reset_index()
    assert make_insight(table) == (
        "cheap looks 50× cheaper per run than dear, but really costs 8× more per task "
        "once you count fixing its failures.")
    assert recommend(table, budget=100)[0] == "dear"
    assert recommend(table, budget=10)[0] == "cheap"
    assert recommend(table, budget=0.5)[0] is None


def test_insight_when_the_cheap_agent_really_wins():
    runs = make_runs(("cheap", "t1", True, 1, 5, 60), ("dear", "t1", True, 50, 5, 60))
    assert make_insight(summarise(runs, 800, 1)) == (
        "dear costs 50× more per run than cheap, but that did not pay off here: "
        "it passed 100% of its runs, cheap passed 100%.")


def test_unfinished_agents_are_left_out():
    runs = make_runs(("a", "t1", True, 1, 1, 1), ("a", "t2", True, 1, 1, 1),
                     ("b", "t1", True, 1, 1, 1), ("b", "t2", True, 1, 1, 1),
                     ("c", "t1", True, 1, 1, 1))
    kept, notes = comparable_runs(runs)
    assert set(kept["agent"]) == {"a", "b"}
    assert notes == ["c is left out: it finished 1 of 2 runs."]


def test_loading_a_file(tmp_path):
    file = tmp_path / "results.csv"
    file.write_text(
        "run_id,agent,task_id,api_cost_inr,reported_cost_inr,success,error\n"
        "1,a,task_01_password_check,5,3,True,\n"
        "2,a,task_01_password_check,5,0,False,\n"
        "3,a,task_01_password_check,0,0,False,API error 500\n")
    runs = load_runs(file)
    assert list(runs["cost_inr"]) == [3, 5]     # real charge first, else our table
    assert list(runs["success"]) == [True, False]
    assert list(runs["fix_minutes"]) == [10, 10]


def test_likely_accuracy_is_careful():
    low, high = likely_accuracy(39, 39)
    assert round(low) == 91 and high == 100
    low, high = likely_accuracy(38, 39)
    assert round(low) == 87 and round(high, 1) == 99.5


def test_plan_costs_adds_up_the_levels():
    levels = pd.DataFrame([
        dict(agent="a", difficulty="easy", avg_api_cost=1, true_cost_per_task=2,
             avg_time_sec=60, success_rate=100),
        dict(agent="a", difficulty="hard", avg_api_cost=10, true_cost_per_task=30,
             avg_time_sec=120, success_rate=50)])
    parts = [{"level": "easy", "tasks": 3}, {"level": "hard", "tasks": 1}]
    row = plan_costs(parts, levels).iloc[0]
    assert (row["tasks"], row["ai_price"], row["true_cost"], row["minutes"],
            row["accuracy"]) == (4, 13, 36, 5, 87.5)


def test_price_only_costs():
    runs = pd.DataFrame([dict(difficulty="easy", input_tokens=1000, output_tokens=500),
                         dict(difficulty="easy", input_tokens=3000, output_tokens=1500)])
    model = {"label": "x", "price_input": 1, "price_output": 2}
    row = price_only_costs([{"level": "easy", "tasks": 10}], runs, [model], 100).iloc[0]
    assert row["per_task"] == pytest.approx(0.4) and row["ai_price"] == pytest.approx(4)
