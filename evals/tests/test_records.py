"""Check that every worktree of a repository finds the same records."""

import subprocess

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
