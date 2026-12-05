"""Test that `scena check` reports the errors in the prompts in `tests/check/`.

Beside each prompt in `tests/check/` is a file with the same stem and the
suffix `.stdout`, which holds what `scena check` prints for the prompt. It
is empty for a prompt that has no errors.
"""

from operator import attrgetter
from pathlib import Path
from types import SimpleNamespace

import pytest
from lxml import etree

from scena import checker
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


def test_check_reports_a_parse_error_that_lxml_does_not_log(*, monkeypatch, capsys):
    # lxml can raise a parse error with nothing in the parser's log, and even
    # with no message and no line.
    def fromstring(*_args, **_kwargs):
        raise etree.XMLSyntaxError(None, etree.ErrorTypes.ERR_INTERNAL_ERROR, 0, 0)

    monkeypatch.setattr(etree, "fromstring", fromstring)
    monkeypatch.chdir(CASES)
    status = main(argv=["check", "valid.scena.xml"])
    assert capsys.readouterr().out == "valid.scena.xml: Prompt is not well-formed XML\n"
    assert status == 1


def test_check_reports_a_schema_error_that_lxml_does_not_log(*, monkeypatch, capsys):
    schema = SimpleNamespace(validate=lambda _root: False, error_log=[])
    monkeypatch.setattr(checker, "SCHEMA", schema)
    monkeypatch.chdir(CASES)
    status = main(argv=["check", "valid.scena.xml"])
    assert capsys.readouterr().out == (
        "valid.scena.xml:2: Prompt does not match the schema\n"
    )
    assert status == 1
