"""Runs Python code in a Docker container (a locked box), with a time limit.

The code in the box can only see its own work folder. It has no internet,
no API key and no access to the rest of this computer.
"""
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

IMAGE = "agentmeter-sandbox"
DOCKER_FAILED = 125  # exit code that means Docker itself had a problem


def prepare_sandbox():
    """Check that Docker is running, and build the box the first time."""
    try:
        running = subprocess.run(["docker", "version"], capture_output=True).returncode == 0
    except FileNotFoundError:
        running = False
    if not running:
        sys.exit("Docker is not running. Open Docker Desktop, wait a moment, and try again.")

    found = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True)
    if found.returncode != 0:
        print("Building the Docker sandbox (first time only)...")
        # The Dockerfile goes in through stdin, so no project files are sent along.
        dockerfile = (Path(__file__).parent / "Dockerfile").read_bytes()
        subprocess.run(["docker", "build", "-t", IMAGE, "-"], input=dockerfile, check=True)


def run_python(args, work_dir, timeout_sec):
    """Run "python <args>" in work_dir. Returns (exit_code, output, timed_out)."""
    name = f"agentmeter-{uuid.uuid4().hex[:12]}"
    command = ["docker", "run", "--rm", "--name", name,
               "--network", "none",                    # no internet
               "--memory", "512m", "--cpus", "1", "--pids-limit", "128",
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
               "--read-only", "--tmpfs", "/tmp",       # only /work and /tmp are writable
               "--user", "1000:1000",
               "--env", "PYTHONDONTWRITEBYTECODE=1",
               "--volume", f"{Path(work_dir).resolve()}:/work",
               IMAGE, "python", *args]

    # Output goes to a file, so a stuck program can never block us.
    with tempfile.TemporaryFile() as output_file:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL,
                                   stdout=output_file, stderr=subprocess.STDOUT)
        timed_out = False
        try:
            process.wait(timeout=timeout_sec)
        except subprocess.TimeoutExpired:
            timed_out = True
            subprocess.run(["docker", "rm", "--force", name], capture_output=True)
            process.kill()
            process.wait()
        output_file.seek(0)
        output = output_file.read().decode("utf-8", errors="replace")

    if process.returncode == DOCKER_FAILED and not timed_out:
        raise RuntimeError(f"Docker problem: {output.strip()[:300]}")
    return process.returncode, output, timed_out
