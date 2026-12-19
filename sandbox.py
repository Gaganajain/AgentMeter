"""Runs Python code in a work folder, with a time limit.

Guard rails: no shell, no API key, and a hard stop when time runs out.
This is NOT a full sandbox: the code still runs on this computer.
"""
import os
import subprocess
import sys
import tempfile

# The only settings passed on to the code we run. The API key is not one of them.
SAFE_ENV = ["SYSTEMROOT", "PATH", "TEMP", "TMP", "HOME", "LANG"]


def run_python(args, work_dir, timeout_sec):
    """Run "python <args>" in work_dir. Returns (exit_code, output, timed_out)."""
    env = {name: os.environ[name] for name in SAFE_ENV if name in os.environ}
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    # Output goes to a file, so a stuck program can never block us.
    with tempfile.TemporaryFile() as output_file:
        process = subprocess.Popen([sys.executable, *args], cwd=work_dir, env=env,
                                   stdin=subprocess.DEVNULL, stdout=output_file,
                                   stderr=subprocess.STDOUT)
        timed_out = False
        try:
            process.wait(timeout=timeout_sec)
        except subprocess.TimeoutExpired:
            timed_out = True
            stop_process(process)
        output_file.seek(0)
        output = output_file.read().decode("utf-8", errors="replace")
    return process.returncode, output, timed_out


def stop_process(process):
    """Stop a program and everything it started."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)],
                       capture_output=True)
    else:
        process.kill()
    process.wait()
