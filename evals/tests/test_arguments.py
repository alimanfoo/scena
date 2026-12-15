"""Check the eval runner's command line."""

import sys
from pathlib import Path

import pytest
import run


@pytest.mark.parametrize(
    ("cache", "options", "expected"),
    [
        (None, [], Path.home() / ".cache" / "scena-evals"),
        ("", [], Path.home() / ".cache" / "scena-evals"),
        ("/cache", [], Path("/cache/scena-evals")),
        ("/cache", ["--out", "other"], Path("other")),
    ],
)
def test_output_directory(*, monkeypatch, cache, options, expected):
    if cache is None:
        monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
    else:
        monkeypatch.setenv("XDG_CACHE_HOME", cache)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run.py",
            "--harness",
            "claude",
            "--skill",
            "play",
            *options,
            "evals/routine-main",
        ],
    )
    assert run.parse_args().out == expected


def test_report_takes_no_revision(*, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["run.py", "--report", "HEAD~"])

    with pytest.raises(SystemExit) as stopped:
        run.parse_args()

    assert stopped.value.code == 2
    assert "--report takes no revision" in capsys.readouterr().err
