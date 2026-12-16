"""Test the Scena command line."""

from importlib.metadata import version

import pytest

from scena_lang import cli


def test_version(*, capsys):
    with pytest.raises(SystemExit) as exit_:
        cli.main(argv=["--version"])
    assert exit_.value.code == 0
    assert capsys.readouterr().out == f"{version('scena-lang')}\n"


@pytest.mark.parametrize("argv", [[], ["unknown"], ["check", "--unknown"], ["format"]])
def test_usage_errors_exit_two(*, argv, capsys):
    with pytest.raises(SystemExit) as exit_:
        cli.main(argv=argv)
    assert exit_.value.code == 2
    assert "usage:" in capsys.readouterr().err
