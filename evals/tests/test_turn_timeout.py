"""Check eval-specific deadlines without running a harness."""

from unittest.mock import Mock

import pytest
import run


def test_limit_is_scoped_to_the_eval_and_harness(*, tmp_path):
    (tmp_path / run.PROMPT).write_text("<prompt/>", encoding="utf-8")
    (tmp_path / run.TOML).write_text(
        "turn_timeout.codex = 360\n[expect.files]\n", encoding="utf-8"
    )
    assert run.load(folder=tmp_path, harness="codex").turn_timeout == 360
    assert run.load(folder=tmp_path, harness="claude").turn_timeout == 180


@pytest.mark.parametrize("limits", [0, {"codex": 0}, {"claude": True}, {"typo": 360}])
def test_invalid_limit(*, tmp_path, limits):
    with pytest.raises(ValueError, match="turn_timeout"):
        run.turn_timeout(
            fields={"turn_timeout": limits}, harness="codex", path=tmp_path
        )


def test_turn_reports_its_actual_limit(*, tmp_path, monkeypatch):
    command = ["example"]
    launch = Mock(side_effect=run.subprocess.TimeoutExpired(cmd=command, timeout=360))
    monkeypatch.setattr(run.subprocess, "run", launch)
    assert run.turn(command=command, folder=tmp_path / "case", env={}, timeout=360) == [
        "the turn did not end within 360 seconds"
    ]
    assert launch.call_args.kwargs["timeout"] == 360
