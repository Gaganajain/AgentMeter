"""Runs a task's hidden tests on a folder of code and counts the passes.

Used by check_tasks.py now, and by the runner later.
"""
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def run_hidden_tests(work_dir, task_dir, timeout_sec):
    """Copy the hidden tests into work_dir, run them, return how many passed."""
    work_dir = Path(work_dir)
    tests_dir = work_dir / "hidden_tests"
    shutil.rmtree(tests_dir, ignore_errors=True)
    shutil.copytree(Path(task_dir) / "hidden_tests", tests_dir,
                    ignore=shutil.ignore_patterns("__pycache__"))

    # Our own pytest settings, so files left by an agent cannot change them.
    settings = tests_dir / "pytest.ini"
    settings.write_text("[pytest]\n")
    report = tests_dir / "report.xml"

    # The tested code must never see the API key.
    env = {k: v for k, v in os.environ.items() if k != "OPENROUTER_API_KEY"}

    command = [sys.executable, "-m", "pytest", "hidden_tests", "-q",
               "-c", str(settings), "--noconftest", "-p", "no:cacheprovider",
               f"--junitxml={report}"]
    try:
        subprocess.run(command, cwd=work_dir, env=env, timeout=timeout_sec,
                       stdin=subprocess.DEVNULL, capture_output=True)
    except subprocess.TimeoutExpired:
        return 0
    if not report.exists():
        return 0

    # A test passed if its entry in the report has no failure, error or skip.
    cases = ET.parse(report).getroot().iter("testcase")
    return sum(1 for case in cases
               if not any(child.tag in ("failure", "error", "skipped") for child in case))
