"""Test that `scena check` reports the errors in the prompts in `tests/check/`.

Beside each prompt in `tests/check/` is a file with the same stem and the
suffix `.stdout`, which holds what `scena check` prints for the prompt. It
is empty for a prompt that has no errors.
"""

from operator import attrgetter
from pathlib import Path

import pytest

from scena.cli import main

CASES = Path(__file__).resolve().parent / "check"
SUFFIX = ".scena.xml"


def expected(*, name):
    path = CASES / f"{name.removesuffix(SUFFIX)}.stdout"
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "path", sorted(CASES.glob(f"*{SUFFIX}")), ids=attrgetter("name")
)
def test_check_reports_the_errors_in_a_prompt(*, path, monkeypatch, capsys):
    monkeypatch.chdir(CASES)
    status = main(argv=["check", path.name])
    output = expected(name=path.name)
    assert capsys.readouterr().out == output
    assert status == (1 if output else 0)


def test_check_reports_the_errors_in_each_file_in_turn(*, monkeypatch, capsys):
    monkeypatch.chdir(CASES)
    names = ["schema-invalid.scena.xml", "valid.scena.xml", "not-well-formed.scena.xml"]
    status = main(argv=["check", *names])
    assert capsys.readouterr().out == "".join(expected(name=name) for name in names)
    assert status == 1


def test_check_reports_a_file_that_it_cannot_read(*, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    status = main(argv=["check", "missing.scena.xml"])
    assert capsys.readouterr().out == "missing.scena.xml: No such file or directory\n"
    assert status == 1
