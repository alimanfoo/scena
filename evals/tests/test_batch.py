"""Exercise the batch runner with deterministic harness turns."""

import json
import os
import signal
import subprocess
import sys
from contextlib import contextmanager, nullcontext

import pytest
import run
from session_log import read_quota_rejection


@pytest.fixture
def batch_runner_and_paths(*, tmp_path, monkeypatch):
    records = tmp_path / "records"
    records.mkdir()
    output = tmp_path / "sessions"
    monkeypatch.setattr(run, "find_eval_records", lambda **_: records)
    monkeypatch.setattr(run, "read_harness_version", lambda **_: "test harness")
    monkeypatch.setattr(run, "limit_file_size", lambda: None)
    monkeypatch.setattr(run, "install_codex_plugin", lambda **_: nullcontext({}))

    def run_eval_batch(*, cases, jobs, commands, options=(), replies=None):
        paths = []
        for name in cases:
            folder = tmp_path / name
            folder.mkdir()
            (folder / run.PROMPT).write_text(name, encoding="utf-8")
            turns = (replies or {}).get(name, [])
            (folder / run.TOML).write_text(
                f"replies = {json.dumps(turns)}\n[expect.files]\n", encoding="utf-8"
            )
            paths.append(str(folder))

        script = (
            "import json, os, signal, sys, time\n"
            "from pathlib import Path\n"
            "name = Path('prompt.scena.xml').read_text(encoding='utf-8')\n" + commands
        )
        command = [sys.executable, "-c", script, str(records)]
        monkeypatch.setattr(run, "build_harness_command", lambda **_: command)
        monkeypatch.setattr(run, "build_resume_command", lambda **_: command)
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
                *options,
                *paths,
            ],
        )
        run.main()

    return run_eval_batch, records, output


def test_results_print_as_they_finish_and_records_are_written_immediately(
    *, batch_runner_and_paths, capsys
):
    run_eval_batch, records, _ = batch_runner_and_paths
    run_eval_batch(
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
    assert slow.passed_count == 1


@pytest.mark.parametrize(
    ("signum", "replies", "saved"),
    [
        (signal.SIGINT, [], {"finished", "interrupt"}),
        (signal.SIGTERM, [], {"finished", "interrupt"}),
        (signal.SIGINT, ["continue"], {"finished"}),
    ],
)
def test_interrupt_keeps_completed_evals_and_skips_later_runs(
    *, batch_runner_and_paths, signum, replies, saved, capsys
):
    run_eval_batch, records, output = batch_runner_and_paths
    with pytest.raises(SystemExit) as stopped:
        run_eval_batch(
            cases=["finished", "interrupt", "queued"],
            jobs=1,
            replies={"interrupt": replies},
            commands=f"""
if name == 'interrupt':
    print(json.dumps({{"session_id": "interrupted"}}))
    os.kill(os.getppid(), {int(signum)})
""",
        )

    assert stopped.value.code == 128 + signum
    assert f"Stopped by {signum.name}." in capsys.readouterr().out
    assert {path.parent.name for path in records.glob("*/play-claude.md")} == saved
    assert len(list(output.glob("*.jsonl"))) == 2


def test_terminal_interrupt_leaves_the_active_harness_running(*, tmp_path):
    harness = (
        "import os, signal; "
        "os.killpg(os.getppid(), signal.SIGINT); "
        "print('finished', flush=True)"
    )
    runner = f"""
import os, signal, sys
from pathlib import Path
import run
with run.handle_interrupts():
    problems = run.run_session_turn(
        command=[sys.executable, '-c', {harness!r}],
        folder=Path.cwd(),
        env=dict(os.environ),
        timeout=5,
    )
    assert problems == []
    assert run.interrupted_by == signal.SIGINT
"""
    folder = tmp_path / "turn"
    folder.mkdir()
    subprocess.run(
        [sys.executable, "-c", runner],
        cwd=folder,
        env={**os.environ, "PYTHONPATH": str(run.EVALS)},
        start_new_session=True,
        timeout=10,
        check=True,
    )
    assert folder.with_suffix(".jsonl").read_text(encoding="utf-8") == "finished\n"


def test_termination_during_environment_cleanup_exits_nonzero(
    *, batch_runner_and_paths, monkeypatch
):
    run_eval_batch, records, _ = batch_runner_and_paths

    @contextmanager
    def prepare_test_environment(**_):
        try:
            yield {}
        finally:
            os.kill(os.getpid(), signal.SIGTERM)

    monkeypatch.setattr(run, "prepare_harness_environment", prepare_test_environment)
    with pytest.raises(SystemExit) as stopped:
        run_eval_batch(cases=["finished"], jobs=1, commands="")

    assert stopped.value.code == 128 + signal.SIGTERM
    assert (records / "finished" / "play-claude.md").is_file()


CLAUDE_REJECTION = {
    "type": "rate_limit_event",
    "rate_limit_info": {
        "status": "rejected",
        "resetsAt": 1797048000,
        "rateLimitType": "five_hour",
        "isUsingOverage": False,
    },
}
CODEX_MESSAGE = "You\u2019ve hit your usage limit. Try again at 5:10 AM."
CODEX_REJECTION = {"type": "turn.failed", "error": {"message": CODEX_MESSAGE}}
CLAUDE_MESSAGE = "You've hit your 5-hour limit · resets 5:10am (Europe/London)"


@pytest.mark.parametrize(
    ("harness", "rejection", "diagnostic"),
    [
        ("claude", CLAUDE_REJECTION, "Resets at 2026-12-12 04:00:00 UTC."),
        ("codex", CODEX_REJECTION, CODEX_MESSAGE),
    ],
)
def test_quota_stops_the_batch_and_leaves_partial_evals_unrecorded(
    *, batch_runner_and_paths, harness, rejection, diagnostic, capsys
):
    run_eval_batch, records, output = batch_runner_and_paths
    with pytest.raises(SystemExit) as stopped:
        run_eval_batch(
            cases=["finished", "partial", "queued"],
            jobs=1,
            options=["--harness", harness, "--runs", "2"],
            commands=f"""
if name == 'partial':
    started = Path(sys.argv[1]) / 'partial-started'
    if started.is_file():
        print({json.dumps(rejection)!r})
        sys.exit(1)
    started.touch()
""",
        )

    assert stopped.value.code == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[2].startswith("[3/6: 3 passed, 0 failed] PASS partial ")
    assert lines[3].startswith(f"Stopped for {harness} quota in partial.")
    assert diagnostic in lines[3]
    assert not any(" FAIL " in line for line in lines)
    assert list(records.glob("*/play-*.md")) == [
        records / "finished" / f"play-{harness}.md"
    ]
    assert len(list(output.glob("*.jsonl"))) == 4


def test_quota_lets_the_other_active_run_finish(*, batch_runner_and_paths, monkeypatch):
    run_eval_batch, records, output = batch_runner_and_paths
    announced = records / "announced"

    def announce(*values, **options):
        if values[0].startswith("Stopped for claude quota"):
            announced.touch()
        print(*values, **options)

    monkeypatch.setattr(run, "print", announce, raising=False)
    with pytest.raises(SystemExit):
        run_eval_batch(
            cases=["rejected", "active", "queued"],
            jobs=2,
            commands=f"""
root = Path(sys.argv[1])
if name == 'active':
    (root / 'active-started').touch()
gate = root / ('announced' if name == 'active' else 'active-started')
deadline = time.monotonic() + 5
while not gate.is_file() and time.monotonic() < deadline:
    time.sleep(0.01)
if not gate.is_file():
    sys.exit(8)
if name == 'rejected':
    print({json.dumps(CLAUDE_REJECTION)!r})
    sys.exit(1)
""",
        )

    active = run.EvalRecord.read(path=records / "active" / "play-claude.md")
    assert active.passed_count == 1
    assert list(records.glob("*/play-claude.md")) == [
        records / "active" / "play-claude.md"
    ]
    assert len(list(output.glob("*.jsonl"))) == 2


@pytest.mark.parametrize(
    ("harness", "events", "expected"),
    [
        (
            "claude",
            [
                {
                    "type": "rate_limit_event",
                    "rate_limit_info": {"status": "allowed_warning"},
                }
            ],
            None,
        ),
        (
            "claude",
            [CLAUDE_REJECTION, {"type": "result", "is_error": False, "num_turns": 1}],
            None,
        ),
        (
            "claude",
            [
                {
                    "type": "rate_limit_event",
                    "rate_limit_info": {"status": "rejected", "isUsingOverage": True},
                }
            ],
            None,
        ),
        (
            "claude",
            [{"type": "rate_limit_event", "rate_limit_info": {"status": "rejected"}}],
            "Usage limit reached.",
        ),
        (
            "claude",
            [
                {
                    "type": "assistant",
                    "error": "rate_limit",
                    "isApiErrorMessage": True,
                    "message": {
                        "content": [
                            {
                                "type": "text",
                                "text": CLAUDE_MESSAGE,
                            }
                        ]
                    },
                }
            ],
            CLAUDE_MESSAGE,
        ),
        ("codex", [{"type": "error", "message": CODEX_MESSAGE}], None),
        (
            "codex",
            [{"type": "turn.failed", "error": {"message": "Too many requests"}}],
            None,
        ),
    ],
)
def test_quota_detection_uses_the_current_turn(*, tmp_path, harness, events, expected):
    previous = CLAUDE_REJECTION if harness == "claude" else CODEX_REJECTION
    earlier = (json.dumps(previous) + "\n").encode()
    stream = tmp_path / "session.jsonl"
    stream.write_bytes(
        earlier + "".join(json.dumps(event) + "\n" for event in events).encode()
    )

    assert (
        read_quota_rejection(stream=stream, offset=len(earlier), harness=harness)
        == expected
    )
