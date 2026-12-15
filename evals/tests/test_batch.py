"""Exercise the batch runner with deterministic harness turns."""

import signal
import sys

import pytest
import run


@pytest.fixture
def batch(*, tmp_path, monkeypatch):
    records = tmp_path / "records"
    records.mkdir()
    output = tmp_path / "sessions"
    monkeypatch.setattr(run, "records", lambda **_: records)
    monkeypatch.setattr(run, "version", lambda **_: "test harness")
    monkeypatch.setattr(run, "limit_file_size", lambda: None)

    def execute(*, cases, jobs, commands):
        paths = []
        for name in cases:
            folder = tmp_path / name
            folder.mkdir()
            (folder / run.PROMPT).write_text(name, encoding="utf-8")
            (folder / run.TOML).write_text("[expect.files]\n", encoding="utf-8")
            paths.append(str(folder))

        script = (
            "import os, signal, sys, time\n"
            "from pathlib import Path\n"
            "name = Path('prompt.scena.xml').read_text(encoding='utf-8')\n" + commands
        )
        monkeypatch.setattr(
            run, "command", lambda **_: [sys.executable, "-c", script, str(records)]
        )
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "run.py",
                "--harness",
                "claude",
                "--skill",
                "play",
                "--out",
                str(output),
                "--jobs",
                str(jobs),
                "--runs",
                "1",
                *paths,
            ],
        )
        run.main()

    return execute, records, output


def test_results_print_as_they_finish_and_records_are_written_immediately(
    *, batch, capsys
):
    execute, records, _ = batch
    execute(
        cases=["slow", "fast"],
        jobs=2,
        commands="""
if name == 'fast':
    sys.exit(7)
deadline = time.monotonic() + 5
record = Path(sys.argv[1]) / 'fast' / 'play-claude.md'
while not record.is_file() and time.monotonic() < deadline:
    time.sleep(0.01)
sys.exit(0 if record.is_file() else 8)
""",
    )

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("[1/2: 0 passed, 1 failed] FAIL fast ")
    assert lines[1] == "  the harness exited with status 7"
    assert lines[2].startswith("[2/2: 1 passed, 1 failed] PASS slow ")
    slow = run.EvalRecord.read(path=records / "slow" / "play-claude.md")
    assert slow.passed == 1


@pytest.mark.parametrize("signum", [signal.SIGINT, signal.SIGTERM])
def test_interrupt_keeps_completed_evals_and_skips_later_runs(*, batch, signum, capsys):
    execute, records, output = batch
    with pytest.raises(SystemExit) as stopped:
        execute(
            cases=["finished", "interrupt", "queued"],
            jobs=1,
            commands=f"""
if name == 'interrupt':
    os.kill(os.getppid(), {int(signum)})
""",
        )

    assert stopped.value.code == 128 + signum
    assert f"Stopped by {signum.name}." in capsys.readouterr().out
    assert {path.parent.name for path in records.glob("*/play-claude.md")} == {
        "finished",
        "interrupt",
    }
    assert len(list(output.glob("*.jsonl"))) == 2
