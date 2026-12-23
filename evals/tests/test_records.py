"""Check where eval records are written and what each run records."""

import argparse
import subprocess
import sys
from datetime import UTC, datetime

import pytest
import run


def run_git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def test_a_worktree_finds_the_records_of_the_main_checkout(*, tmp_path):
    main = tmp_path / "main"
    main.mkdir()
    run_git("init", "--quiet", cwd=main)
    run_git(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "--quiet",
        "--allow-empty",
        "-m",
        "Start",
        cwd=main,
    )
    worktree = main / ".dreamcatcher" / "GH1"
    run_git("worktree", "add", "--quiet", "-b", "GH1", str(worktree), cwd=main)
    expected = (main / ".eval-results").resolve()
    assert run.find_eval_records(checkout=main).resolve() == expected
    assert run.find_eval_records(checkout=worktree).resolve() == expected


def test_retains_a_codex_child_log_with_a_warning_before_its_header(*, tmp_path):
    folder = tmp_path / "run"
    folder.with_suffix(".jsonl").write_text(
        '{"type":"thread.started","thread_id":"parent"}\n', encoding="utf-8"
    )
    sessions = tmp_path / "sessions"
    sessions.mkdir()
    contents = (
        'warning\n{"type":"session_meta",'
        '"payload":{"id":"child","session_id":"parent"}}\n'
    )
    (sessions / "rollout-child.jsonl").write_text(contents, encoding="utf-8")

    run.retain_codex_session_logs(folder=folder, env={"CODEX_HOME": str(tmp_path)})

    kept = folder.with_suffix(".child.log.jsonl")
    assert kept.read_text(encoding="utf-8") == contents


@pytest.mark.parametrize(
    ("skill", "harness", "labels"),
    [
        ("play", "claude", ["play"]),
        ("author", "claude", ["write"]),
        ("author", "codex", ["write", "play"]),
    ],
)
def test_record_points_to_the_logs_of_each_session_reached(
    *, tmp_path, monkeypatch, skill, harness, labels
):
    def write_session_output(*, folder, skill, **_):
        folder.with_suffix(".jsonl").touch()
        if skill == "author":
            if labels == ["write"]:
                return ["the harness exited with status 1"]
            (folder / run.PROMPT).write_text(
                (evaluation.folder / run.PROMPT).read_text(encoding="utf-8"),
                encoding="utf-8",
            )
        if harness == "codex":
            folder.with_suffix(".log.jsonl").touch()
            if skill == "play":
                folder.with_suffix(".child.log.jsonl").touch()
        return []

    evaluation = run.load_eval(folder=run.EVALS / "routine-main")
    args = argparse.Namespace(skill=skill, harness=harness, model="m", effort="low")
    monkeypatch.setattr(run, "run_session", write_session_output)
    monkeypatch.setattr(run, "find_eval_records", lambda **_: tmp_path)
    monkeypatch.setattr(run, "read_harness_version", lambda **_: "harness version")
    clocks = iter([100.0, 103.4])
    monkeypatch.setattr(run, "monotonic", lambda: next(clocks))
    before = datetime.now(UTC)
    result = run.run_eval_once(evaluation=evaluation, out=tmp_path, args=args, env={})
    assert before <= result.started <= datetime.now(UTC)
    content = run.write_eval_record(
        args=args,
        checkout="abc123",
        evaluation=evaluation,
        run_results=[result],
        when=datetime.now(UTC),
    ).read_text(encoding="utf-8")

    assert f"started {result.started:%Y-%m-%d %H:%M:%S} UTC, 3 s" in content
    suffix = ".log.jsonl" if harness == "codex" else ".jsonl"
    assert list(result.sessions) == labels
    for label, folder in result.sessions.items():
        path = folder.with_suffix(suffix).resolve()
        assert f"{label}: `{path}`" in content
    assert content.count("- play:") == labels.count("play")
    if harness == "codex":
        child = result.sessions["play"].with_suffix(".child.log.jsonl").resolve()
        assert f"subagent: `{child}`" in content
        assert result.sessions["write"].with_suffix(".jsonl").name not in content


@pytest.mark.parametrize(
    ("logs", "expected"),
    [
        (['{"type":"system","subtype":"init","model":"exact-1"}'], "exact-1"),
        (
            ['{"type":"turn_context","payload":{"model":"exact-2"}}', "warning"],
            "exact-2",
        ),
        (
            [
                '{"type":"system","subtype":"init","model":"exact-2"}',
                '{"type":"system","subtype":"init","model":"exact-1"}',
            ],
            "exact-1, exact-2",
        ),
        (['{"type":"thread.started","thread_id":"parent"}'], "alias"),
    ],
)
def test_record_names_the_exact_models_in_the_logs(*, tmp_path, logs, expected):
    results = []
    for number, log in enumerate(logs):
        folder = tmp_path / f"run-{number}"
        folder.with_suffix(".jsonl").write_text(log + "\n", encoding="utf-8")
        results.append(
            run.EvalRunResult(
                started=datetime.now(UTC),
                duration=1,
                sessions={"play": folder},
                problems=[],
            )
        )

    assert run.describe_models(run_results=results, requested="alias") == expected


@pytest.mark.parametrize(
    "reference", ["colour.txt", "alias.txt", "unused/../colour.txt"]
)
def test_copies_authored_text_inputs_beside_their_prompts(*, tmp_path, reference):
    source = tmp_path / "author"
    library = source / "library"
    library.mkdir(parents=True)
    (source / run.PROMPT).write_text(
        '<prompt><include from="library/colour.scena.xml"/></prompt>',
        encoding="utf-8",
    )
    (library / "colour.scena.xml").write_text(
        f'<prompt><context from="{reference}"/></prompt>', encoding="utf-8"
    )
    (library / "colour.txt").write_text("green\n", encoding="utf-8")
    if reference == "alias.txt":
        (library / reference).symlink_to("colour.txt")
    elif reference == "unused/../colour.txt":
        (library / "unused").mkdir()
    (source / "log.txt").write_text("output\n", encoding="utf-8")

    playback = tmp_path / "play"
    assert set(run.copy_prompt_inputs(source=source, folder=playback)) == {
        playback / run.PROMPT,
        playback / "library/colour.scena.xml",
    }
    assert not any(run.check.check_prompt(path=playback / run.PROMPT).values())
    assert (playback / "library" / reference).read_text(encoding="utf-8") == "green\n"
    assert not (playback / "log.txt").exists()


def test_eval_record_round_trip(*, tmp_path):
    path = tmp_path / "author-codex.md"
    folder = tmp_path / "session\nfolder"
    folder.with_suffix(".log.jsonl").touch()
    folder.with_suffix(".child.log.jsonl").touch()
    started = datetime(2026, 12, 15, 20, 0, 0, tzinfo=UTC)
    passing_run = run.EvalRunResult(
        started=started, duration=1, sessions={}, problems=[]
    )
    failing_run = run.EvalRunResult(
        started=started,
        duration=2,
        sessions={"write": folder},
        problems=["checking: example.scena.xml:1: unknown routine", "second reason"],
    )
    record = run.EvalRecord(
        title="example: scena:author on codex",
        checkout="abc123, with uncommitted changes",
        metadata={
            "Date": "2026-12-15 20:00 UTC",
            "Harness": "codex 1.0",
            "Model": "model",
            "Effort": "low",
            "Turn timeout": "360 seconds",
        },
        runs=[
            run.RecordedRun.from_result(result=result)
            for result in [passing_run, *([failing_run] * 9)]
        ],
    )

    record.write(path=path)

    loaded = run.EvalRecord.read(path=path)
    assert loaded == record
    assert loaded.passed_count == 1
    assert loaded.runs[-1].reason == (
        "checking: example.scena.xml:1: unknown routine; second reason"
    )
    assert r"session\nfolder.log.jsonl" in path.read_text(encoding="utf-8")


@pytest.fixture
def report_checkout_and_records(*, tmp_path, monkeypatch):
    evals = tmp_path / "evals"
    for name in ("described", "play-only", "check-only"):
        folder = evals / name
        folder.mkdir(parents=True)
        (folder / run.PROMPT).touch()
        description = 'description = "Write a prompt."\n' if name == "described" else ""
        diagnostic = (
            '[expect]\ndiagnostic = "prompt.scena.xml:1: test error"\n'
            if name == "check-only"
            else ""
        )
        (folder / run.TOML).write_text(
            description + diagnostic + "[expect.files]\n", encoding="utf-8"
        )
    run_git("init", "--quiet", cwd=tmp_path)
    run_git("add", "evals", cwd=tmp_path)
    run_git(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "--quiet",
        "-m",
        "Add suite",
        cwd=tmp_path,
    )
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True
    )
    checkout = head.strip()
    records = tmp_path / ".eval-results"
    for name, combinations in [
        ("described", ("play-claude", "play-codex", "author-claude", "author-codex")),
        ("play-only", ("play-claude", "play-codex")),
        ("check-only", ("check-claude", "check-codex")),
    ]:
        (records / name).mkdir(parents=True)
        for combination in combinations:
            skill, harness = combination.split("-")
            has_failed = combination == "author-claude"
            outcome = (
                "playing: log.txt holds ['amber'], not ['blue']"
                if has_failed
                else "passed"
            )
            content = (
                f"# {name}: scena:{skill} on {harness}\n\n"
                f"- Date: 2026-12-15 20:00 UTC\n"
                f"- Commit: {checkout}\n"
                f"- Passed: {1 if has_failed else 2} of 2\n\n"
                "## Runs\n\n1. passed\n   - started 2026-12-15 20:00:00 UTC, 1 s\n"
                f"2. {outcome}\n   - started 2026-12-15 20:00:02 UTC, 1 s\n"
            )
            (records / name / f"{combination}.md").write_text(content, encoding="utf-8")
    monkeypatch.setattr(run, "REPOSITORY", tmp_path)
    monkeypatch.setattr(run, "EVALS", evals)
    monkeypatch.setattr(sys, "argv", ["run.py", "--report"])
    return checkout, records


def test_report_summarizes_every_applicable_record(
    *, report_checkout_and_records, capsys
):
    checkout, _ = report_checkout_and_records

    run.main()

    output = capsys.readouterr().out
    assert f"Eval report for {checkout}" in output
    assert "scena:play on claude — 4 of 4 runs passed" in output
    assert "scena:play on codex — 4 of 4 runs passed" in output
    assert "scena:author on claude — 1 of 2 runs passed" in output
    assert "scena:author on codex — 2 of 2 runs passed" in output
    assert "scena:check on claude — 2 of 2 runs passed" in output
    assert "scena:check on codex — 2 of 2 runs passed" in output
    assert "Overall — 15 of 16 runs passed" in output
    assert (
        "described, scena:author on claude, run 2 — "
        "playing: log.txt holds ['amber'], not ['blue']" in output
    )
    assert "Report complete — 0 of 8 records unusable" in output


@pytest.mark.parametrize(
    ("case", "diagnostic"),
    [
        ("missing", "missing record"),
        ("stale", "record measured another commit"),
        ("dirty", "with uncommitted changes"),
        ("truncated", "unreadable record"),
        ("misfiled", "record identifies described: scena:play on claude"),
    ],
)
def test_report_flags_an_unusable_record(
    *, case, diagnostic, report_checkout_and_records, capsys
):
    checkout, records = report_checkout_and_records
    path = records / "play-only" / "play-codex.md"
    content = path.read_text(encoding="utf-8")
    if case == "missing":
        path.unlink()
    elif case == "stale":
        path.write_text(content.replace(checkout, "a" * 40), encoding="utf-8")
    elif case == "dirty":
        path.write_text(
            content.replace(checkout, checkout + run.UNCOMMITTED), encoding="utf-8"
        )
    elif case == "truncated":
        content = content.replace("Passed: 2 of 2", "Passed: 1 of 2")
        path.write_text(content[: content.index("2. passed")] + "2. ", encoding="utf-8")
    else:
        path.write_text(
            content.replace(
                "play-only: scena:play on codex", "described: scena:play on claude"
            ),
            encoding="utf-8",
        )

    with pytest.raises(SystemExit) as stopped:
        run.main()

    assert stopped.value.code == 1
    output = capsys.readouterr().out
    assert "Overall — 13 of 14 runs passed" in output
    assert "Report incomplete — 1 of 8 records unusable" in output
    (problem,) = [
        line for line in output.splitlines() if "play-only, scena:play on codex" in line
    ]
    assert diagnostic in problem
