"""Check that a runaway command cannot outlive its turn's limit or fill the disk."""

import argparse
import os
import subprocess
import sys
import time

import pytest
import run


def is_process_running(*, pid):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        state = subprocess.run(
            ["ps", "-o", "stat=", "-p", str(pid)],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        if not state or state.startswith("Z"):
            return False
        time.sleep(0.1)
    return True


def test_turn_that_exceeds_its_limit_kills_what_it_started(*, tmp_path):
    folder = tmp_path / "case"
    folder.mkdir()
    # Like a harness, it runs a command in a process group of its own.
    harness = (
        "import subprocess, time; "
        "command = subprocess.Popen(['sleep', '60'], start_new_session=True); "
        "open('command', 'w').write(str(command.pid)); "
        "time.sleep(60)"
    )
    with pytest.raises(subprocess.TimeoutExpired):
        run.run_session_turn(
            command=[sys.executable, "-c", harness],
            folder=folder,
            env=dict(os.environ),
            timeout=2,
        )
    assert not is_process_running(pid=int((folder / "command").read_text()))


def test_no_process_that_the_runner_starts_writes_beyond_the_limit(*, tmp_path):
    runner = (
        "import run, subprocess; "
        "run.FILE_SIZE = 1000; "
        "run.limit_file_size(); "
        "subprocess.run(['sh', '-c', 'head -c 5000 /dev/zero > big'], check=False)"
    )
    subprocess.run(
        [sys.executable, "-c", runner],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(run.EVALS)},
        check=True,
    )
    assert (tmp_path / "big").stat().st_size == 1000


def test_claude_code_does_not_update_itself():
    args = argparse.Namespace(harness="claude", skill="play")
    with run.prepare_harness_environment(args=args) as env:
        assert env["DISABLE_AUTOUPDATER"] == "1"
