"""Check where eval records are written and what each run records."""

import argparse
import subprocess
from datetime import UTC, datetime

import pytest
import run


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def test_a_worktree_finds_the_records_of_the_main_checkout(*, tmp_path):
    main = tmp_path / "main"
    main.mkdir()
    git("init", "--quiet", cwd=main)
    git(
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
    git("worktree", "add", "--quiet", "-b", "GH1", str(worktree), cwd=main)
    expected = (main / ".eval-results").resolve()
    assert run.records(checkout=main).resolve() == expected
    assert run.records(checkout=worktree).resolve() == expected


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
    def session(*, folder, skill, **_):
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

    evaluation = run.load(folder=run.EVALS / "routine-main", harness=harness)
    args = argparse.Namespace(skill=skill, harness=harness, model="m", effort="low")
    monkeypatch.setattr(run, "session", session)
    monkeypatch.setattr(run, "records", lambda **_: tmp_path)
    monkeypatch.setattr(run, "version", lambda **_: "harness version")
    clocks = iter([100.0, 103.4])
    monkeypatch.setattr(run, "monotonic", lambda: next(clocks))
    before = datetime.now(UTC)
    result = run.run_once(evaluation=evaluation, out=tmp_path, args=args, env={})
    assert before <= result.started <= datetime.now(UTC)
    content = run.record(
        args=args,
        checkout="abc123",
        evaluation=evaluation,
        run_results=[result],
        when=datetime.now(UTC),
    ).read_text(encoding="utf-8")

    assert f"started {result.started:%Y-%m-%d %H:%M:%S} UTC, 3 s" in content
    suffix = ".log.jsonl" if harness == "codex" else ".jsonl"
    for label, folder in zip(labels, result.folders, strict=True):
        path = folder.with_suffix(suffix).resolve()
        assert f"{label}: `{path}`" in content
    assert content.count("- play:") == labels.count("play")
    if harness == "codex":
        child = result.folders[-1].with_suffix(".child.log.jsonl").resolve()
        assert f"subagent: `{child}`" in content
        assert result.folders[0].with_suffix(".jsonl").name not in content
