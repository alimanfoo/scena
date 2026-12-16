"""Test that the checker reports the errors in the prompts in `tests/check/`.

Beside each prompt in `tests/check/` is a file of the same name with
`.stdout` in place of `.scena.xml`, which holds the expected output.
Placeholders mark native path separators and filesystem error messages.
The file is empty for a prompt that has no errors. The other
prompts that they include are in `tests/check/includes/`, and those that
their subagents run in `tests/check/subagents/`, and these have no output
of their own.
"""

import os
import runpy
import sys
from functools import cache
from operator import attrgetter
from pathlib import Path
from types import SimpleNamespace

import pytest
from lxml import etree

from scena_lang import check, cli

CASES = Path(__file__).resolve().parent / "check"
SUFFIX = ".scena.xml"


@cache
def filesystem_messages():
    with pytest.raises(FileNotFoundError) as missing:
        (CASES / "includes/missing.scena.xml").stat()
    with pytest.raises((IsADirectoryError, PermissionError)) as directory:
        (CASES / "includes").read_bytes()
    return {
        "missing_file": missing.value.strerror,
        "read_directory": directory.value.strerror,
    }


def expected(*, name):
    path = CASES / f"{name.removesuffix(SUFFIX)}.stdout"
    return path.read_text(encoding="utf-8").format(sep=os.sep, **filesystem_messages())


@pytest.mark.parametrize(
    "path", sorted(CASES.glob(f"*{SUFFIX}")), ids=attrgetter("name")
)
def test_check_reports_the_errors_in_a_prompt(*, path, monkeypatch, capsys):
    monkeypatch.chdir(CASES)
    status = check.main(argv=[path.name])
    output = expected(name=path.name)
    assert capsys.readouterr().out == output
    assert status == (1 if output else 0)


def test_check_reports_the_errors_in_each_file_in_turn(*, monkeypatch, capsys):
    monkeypatch.chdir(CASES)
    names = ["schema-invalid.scena.xml", "valid.scena.xml", "not-well-formed.scena.xml"]
    monkeypatch.setattr(sys, "argv", ["scena-lang", "check", *names])
    status = cli.main()
    assert capsys.readouterr().out == "".join(expected(name=name) for name in names)
    assert status == 1


def test_check_reports_a_file_that_it_cannot_read(*, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    status = check.main(argv=["missing.scena.xml"])
    message = filesystem_messages()["missing_file"]
    assert capsys.readouterr().out == f"missing.scena.xml: {message}\n"
    assert status == 1


def test_check_reports_a_parse_error_that_lxml_does_not_log(*, monkeypatch, capsys):
    # lxml can raise a parse error with nothing in the parser's log, and even
    # with no message and no line.
    with pytest.raises(etree.XMLSyntaxError) as parse_error:
        etree.fromstring(b"<")
    parse_error.value.msg = ""
    parse_error.value.lineno = 0

    def fromstring(*_args, **_kwargs):
        raise parse_error.value

    monkeypatch.setattr(etree, "fromstring", fromstring)
    monkeypatch.chdir(CASES)
    status = check.main(argv=["valid.scena.xml"])
    assert capsys.readouterr().out == "valid.scena.xml: Prompt is not well-formed XML\n"
    assert status == 1


def test_check_reports_a_schema_error_that_lxml_does_not_log(*, monkeypatch, capsys):
    schema = SimpleNamespace(validate=lambda _root: False, error_log=[])
    monkeypatch.setattr(check, "SCHEMA", schema)
    monkeypatch.chdir(CASES)
    status = check.main(argv=["valid.scena.xml"])
    assert capsys.readouterr().out == (
        "valid.scena.xml:2: Prompt does not match the schema\n"
    )
    assert status == 1


def test_check_runs_as_a_script(*, monkeypatch, capsys):
    monkeypatch.chdir(CASES)
    monkeypatch.setattr(sys, "argv", [check.__file__, "errors-in-line-order.scena.xml"])
    with pytest.raises(SystemExit) as exit_:
        runpy.run_path(check.__file__, run_name="__main__")
    assert capsys.readouterr().out == expected(name="errors-in-line-order.scena.xml")
    assert exit_.value.code == 1


def prompt(*, body):
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<prompt>\n{body}\n</prompt>\n'


def test_check_follows_an_absolute_include(*, tmp_path, monkeypatch, capsys):
    library = tmp_path / "library.scena.xml"
    library.write_text(prompt(body='  <routine name="tick"><do>Tick.</do></routine>'))
    (tmp_path / "main.scena.xml").write_text(
        prompt(
            body=f'  <include from="{library}"/>\n'
            '  <routine name="main"><call routine="tick"/></routine>'
        )
    )
    monkeypatch.chdir(tmp_path)
    assert check.main(argv=["main.scena.xml"]) == 0
    assert capsys.readouterr().out == ""


def test_check_counts_a_file_once_however_its_path_is_spelled(
    *, tmp_path, monkeypatch, capsys
):
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "tick.scena.xml").write_text(
        prompt(body='  <routine name="tick"><do>Tick.</do></routine>')
    )
    (tmp_path / "main.scena.xml").write_text(
        prompt(
            body='  <include from="lib/tick.scena.xml"/>\n'
            '  <include from="./lib/../lib/tick.scena.xml"/>\n'
            '  <routine name="main"><call routine="tick"/></routine>'
        )
    )
    monkeypatch.chdir(tmp_path)
    assert check.main(argv=["main.scena.xml"]) == 0
    assert capsys.readouterr().out == ""


def test_check_reports_an_error_in_a_file_that_two_prompts_include_once(
    *, monkeypatch, capsys
):
    monkeypatch.chdir(CASES)
    names = ["include-nested-errors.scena.xml", "include-shared-errors.scena.xml"]
    monkeypatch.setattr(sys, "argv", ["scena-lang", "check", *names])
    status = cli.main()
    assert capsys.readouterr().out == expected(name=names[0])
    assert status == 1


def chain(*, kind, depth):
    """Return the files of a valid chain of calls, includes or subagents, by name.

    The chain starts in `0.scena.xml`, and each link leads to the next, to
    the given depth.
    """
    if kind == "call":
        routines = [
            f'  <routine name="r{i}"><call routine="r{i + 1}"/></routine>'
            for i in range(depth)
        ]
        last = f'  <routine name="r{depth}"><do>Stop.</do></routine>'
        return {"0.scena.xml": prompt(body="\n".join([*routines, last]))}
    links = {
        "include": '  <include from="{next}.scena.xml"/>\n'
        '  <routine name="r{this}"><do>Work.</do></routine>',
        "subagent": '  <routine name="main">'
        '<subagent from="{next}.scena.xml"/></routine>',
    }
    files = {
        f"{i}.scena.xml": prompt(body=links[kind].format(this=i, next=i + 1))
        for i in range(depth)
    }
    # An included prompt has no routine named main.
    last = f"r{depth}" if kind == "include" else "main"
    files[f"{depth}.scena.xml"] = prompt(
        body=f'  <routine name="{last}"><do>Stop.</do></routine>'
    )
    return files


@pytest.mark.parametrize("kind", ["call", "include", "subagent"])
def test_check_follows_a_chain_deeper_than_the_recursion_limit(
    *, kind, tmp_path, monkeypatch, capsys
):
    # The specification sets no limit on the depth of a chain of calls,
    # includes or subagents.
    for name, text in chain(kind=kind, depth=sys.getrecursionlimit()).items():
        (tmp_path / name).write_text(text)
    monkeypatch.chdir(tmp_path)
    assert check.main(argv=["0.scena.xml"]) == 0
    assert capsys.readouterr().out == ""
