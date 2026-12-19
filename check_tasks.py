"""Checks that every task is fair. Uses no AI, so it costs nothing.

For each task:
  - the reference solution must pass ALL hidden tests
  - the untouched starter code must NOT pass them all

Run it with:  python check_tasks.py
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

from hidden_tests import run_hidden_tests
from sandbox import prepare_sandbox

HERE = Path(__file__).parent
all_good = True
prepare_sandbox()

for task_dir in sorted((HERE / "tasks").glob("task_*")):
    meta = json.loads((task_dir / "meta.json").read_text(encoding="utf-8"))
    total = meta["tests_total"]

    # Test the starter code as it is.
    with tempfile.TemporaryDirectory() as temp:
        shutil.copytree(task_dir / "starter", temp, dirs_exist_ok=True)
        starter_passed = run_hidden_tests(temp, task_dir, 60)

    # Test the starter code with the solution files placed on top.
    with tempfile.TemporaryDirectory() as temp:
        shutil.copytree(task_dir / "starter", temp, dirs_exist_ok=True)
        shutil.copytree(HERE / "solutions" / task_dir.name, temp, dirs_exist_ok=True)
        solution_passed = run_hidden_tests(temp, task_dir, 60)

    good = (solution_passed == total and starter_passed < total
            and meta["id"] == task_dir.name)
    all_good = all_good and good
    print(f"[{' OK ' if good else 'FIX '}] {task_dir.name} ({meta['difficulty']}): "
          f"solution {solution_passed}/{total}, starter {starter_passed}/{total}")

print("\nAll tasks are good!" if all_good else "\nSome tasks need fixing.")
sys.exit(0 if all_good else 1)
