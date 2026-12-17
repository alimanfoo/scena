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
def read_filesystem_messages():
    with pytest.raises(FileNotFoundError) as missing:
        (CASES / "includes/missing.scena.xml").stat()
    with pytest.raises((IsADirectoryError, PermissionError)) as directory:
        (CASES / "includes").read_bytes()
    return {
        "missing_file": missing.value.strerror,
        "read_directory": directory.value.strerror,
    }


def read_expected_diagnostics(*, name):
    path = CASES / f"{name.removesuffix(SUFFIX)}.stdout"
    return path.read_text(encoding="utf-8").format(
        sep=os.sep, **read_filesystem_messages()
    )


@pytest.mark.parametrize(
    "path", sorted(CASES.glob(f"*{SUFFIX}")), ids=attrgetter("name")
)
def test_check_reports_the_errors_in_a_prompt(*, path, monkeypatch, capsys):
    monkeypatch.chdir(CASES)
    status = cli.main(argv=["check", path.name])
    output = read_expected_diagnostics(name=path.name)
    assert capsys.readouterr().out == output
    assert status == (1 if output else 0)


def test_check_reports_the_errors_in_each_file_in_turn(*, monkeypatch, capsys):
    monkeypatch.chdir(CASES)
    names = ["schema-invalid.scena.xml", "valid.scena.xml", "not-well-formed.scena.xml"]
    monkeypatch.setattr(sys, "argv", ["scena-lang", "check", *names])
    status = cli.main()
    assert capsys.readouterr().out == "".join(
        read_expected_diagnostics(name=name) for name in names
    )
    assert status == 1


def test_check_reports_a_file_that_it_cannot_read(*, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    status = cli.main(argv=["check", "missing.scena.xml"])
    message = read_filesystem_messages()["missing_file"]
    assert capsys.readouterr().out == f"missing.scena.xml: {message}\n"
    assert status == 1


def test_check_reports_a_parse_error_that_lxml_does_not_log(*, monkeypatch, capsys):
    # lxml can raise a parse error with nothing in the parser's log, and even
    # with no message and no line.
    with pytest.raises(etree.XMLSyntaxError) as parse_error:
        etree.fromstring(b"<")
    parse_error.value.msg = ""
    parse_error.value.lineno = 0

    def raise_xml_syntax_error(*_args, **_kwargs):
        raise parse_error.value

    monkeypatch.setattr(etree, "fromstring", raise_xml_syntax_error)
    monkeypatch.chdir(CASES)
    status = cli.main(argv=["check", "valid.scena.xml"])
    assert capsys.readouterr().out == "valid.scena.xml: Prompt is not well-formed XML\n"
    assert status == 1


def test_check_reports_a_schema_error_that_lxml_does_not_log(*, monkeypatch, capsys):
    schema = SimpleNamespace(validate=lambda _root: False, error_log=[])
    monkeypatch.setattr(check, "SCHEMA", schema)
    monkeypatch.chdir(CASES)
    status = cli.main(argv=["check", "valid.scena.xml"])
    assert capsys.readouterr().out == (
        "valid.scena.xml:2: Prompt does not match the schema\n"
    )
    assert status == 1


def compose_prompt_text(*, body):
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<prompt>\n{body}\n</prompt>\n'


def test_check_follows_an_absolute_include(*, tmp_path, monkeypatch, capsys):
    library = tmp_path / "library.scena.xml"
    library.write_text(
        compose_prompt_text(body='  <routine name="tick"><do>Tick.</do></routine>')
    )
    (tmp_path / "main.scena.xml").write_text(
        compose_prompt_text(
            body=f'  <include from="{library}"/>\n'
            '  <routine name="main"><call routine="tick"/></routine>'
        )
    )
    monkeypatch.chdir(tmp_path)
    assert cli.main(argv=["check", "main.scena.xml"]) == 0
    assert capsys.readouterr().out == ""


def test_check_reads_scoped_text_from_the_declaring_file(*, tmp_path, monkeypatch):
    library = tmp_path / "library"
    library.mkdir()
    (tmp_path / "project.txt").write_text(" \n", encoding="utf-8")
    context = library / "project.txt"
    context.write_text("Use café for <project> & its files.\n", encoding="utf-8")
    (library / "library.scena.xml").write_text(
        compose_prompt_text(
            body='  <context from="project.txt"/>\n'
            f'  <rule from="{context.as_posix()}"/>'
        ),
        encoding="utf-8",
    )
    main = tmp_path / "main.scena.xml"
    main.write_text(
        compose_prompt_text(body='  <include from="library/library.scena.xml"/>'),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    assert cli.main(argv=["check", main.name]) == 0


def test_check_reports_scoped_file_errors_in_reached_prompts(
    *, tmp_path, monkeypatch, capsys
):
    (tmp_path / "library.scena.xml").write_text(
        compose_prompt_text(body='  <context from="undecodable.txt"/>'),
        encoding="utf-8",
    )
    (tmp_path / "undecodable.txt").write_bytes(b"\xff")
    (tmp_path / "child.scena.xml").write_text(
        compose_prompt_text(
            body='  <routine name="main">\n'
            '    <rule from="blank.txt"/>\n'
            "    <do>Run the tests.</do>\n"
            "  </routine>"
        ),
        encoding="utf-8",
    )
    (tmp_path / "blank.txt").write_text("\u2003\n\t", encoding="utf-8")
    (tmp_path / "text-directory").mkdir()
    (tmp_path / "main.scena.xml").write_text(
        compose_prompt_text(
            body='  <include from="library.scena.xml"/>\n'
            '  <context from="missing.txt"/>\n'
            '  <context from="text-directory"/>\n'
            '  <routine name="main">\n'
            '    <subagent from="child.scena.xml"/>\n'
            '    <call routine="undefined"/>\n'
            "  </routine>"
        ),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    assert cli.main(argv=["check", "main.scena.xml"]) == 1
    with pytest.raises(FileNotFoundError) as missing:
        Path("missing.txt").read_text(encoding="utf-8")
    assert capsys.readouterr().out.splitlines() == [
        "main.scena.xml:4: <context> names a file that cannot be read, "
        f'"missing.txt": {missing.value.strerror}',
        "main.scena.xml:5: <context> names a file that cannot be read, "
        '"text-directory": Not a regular file',
        "main.scena.xml:8: <call> names no routine of its file or of the files "
        'that it includes, "undefined"',
        "library.scena.xml:3: <context> names a file that is not UTF-8, "
        '"undecodable.txt"',
        "child.scena.xml:4: <rule> names a file that holds no text other than "
        'white space, "blank.txt"',
    ]


def test_check_counts_a_file_once_however_its_path_is_spelled(
    *, tmp_path, monkeypatch, capsys
):
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "tick.scena.xml").write_text(
        compose_prompt_text(body='  <routine name="tick"><do>Tick.</do></routine>')
    )
    (tmp_path / "main.scena.xml").write_text(
        compose_prompt_text(
            body='  <include from="lib/tick.scena.xml"/>\n'
            '  <include from="./lib/../lib/tick.scena.xml"/>\n'
            '  <routine name="main"><call routine="tick"/></routine>'
        )
    )
    monkeypatch.chdir(tmp_path)
    assert cli.main(argv=["check", "main.scena.xml"]) == 0
    assert capsys.readouterr().out == ""


def test_check_reports_an_error_in_a_file_that_two_prompts_include_once(
    *, monkeypatch, capsys
):
    monkeypatch.chdir(CASES)
    names = ["include-nested-errors.scena.xml", "include-shared-errors.scena.xml"]
    monkeypatch.setattr(sys, "argv", ["scena-lang", "check", *names])
    status = cli.main()
    assert capsys.readouterr().out == read_expected_diagnostics(name=names[0])
    assert status == 1


@pytest.mark.parametrize("route", ["direct", "include", "nested"])
def test_subagent_prompts_are_non_interactive(*, route, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    routine = "work" if route == "include" else "main"
    bodies = {
        "interactive.scena.xml": (
            f'  <routine name="{routine}">\n'
            "    <yield/>\n"
            "    <converse><goal>The user chooses a name.</goal></converse>\n"
            '    <subagent from="finish.scena.xml">\n'
            "      <callback><say>Report the result.</say></callback>\n"
            "    </subagent>\n"
            "  </routine>\n"
            "  <whenever><test>The user says hello.</test>"
            "<say>Greet them.</say></whenever>"
        ),
        "finish.scena.xml": '  <routine name="main"><say>Say hello.</say></routine>',
    }
    target = "interactive.scena.xml"
    if route == "include":
        target = "includes-library.scena.xml"
        bodies["library.scena.xml"] = '  <include from="interactive.scena.xml"/>'
        bodies[target] = (
            '  <include from="library.scena.xml"/>\n'
            '  <routine name="main"><call routine="work"/></routine>'
        )
    elif route == "nested":
        target = "launches-interactive.scena.xml"
        bodies[target] = (
            '  <routine name="main"><subagent from="interactive.scena.xml"/></routine>'
        )
    bodies["caller.scena.xml"] = (
        f'  <routine name="main"><subagent from="{target}"/></routine>'
    )
    for name, body in bodies.items():
        Path(name).write_text(compose_prompt_text(body=body), encoding="utf-8")

    assert cli.main(argv=["check", "interactive.scena.xml"]) == 0
    assert capsys.readouterr().out == ""
    assert cli.main(argv=["check", str(tmp_path / "caller.scena.xml")]) == 1
    caller = target if route == "nested" else "caller.scena.xml"
    diagnostic = f"{caller}:3: <subagent> runs a prompt that waits for later input: "
    assert capsys.readouterr().out == (
        f"{diagnostic}<yield> at interactive.scena.xml:4\n"
        f"{diagnostic}<converse> at interactive.scena.xml:5\n"
        f"{diagnostic}<callback> at interactive.scena.xml:7\n"
        f"{diagnostic}<whenever> at interactive.scena.xml:10\n"
    )


def test_shared_interactive_elements_are_each_reported_once(
    *, tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    Path("library.scena.xml").write_text(
        compose_prompt_text(body='  <routine name="ask"><yield/><yield/></routine>'),
        encoding="utf-8",
    )
    for target in ("first", "second"):
        Path(f"{target}.scena.xml").write_text(
            compose_prompt_text(
                body='  <include from="library.scena.xml"/>\n'
                '  <routine name="main"><call routine="ask"/></routine>'
            ),
            encoding="utf-8",
        )
    Path("caller.scena.xml").write_text(
        compose_prompt_text(
            body='  <routine name="main">\n'
            '    <subagent from="first.scena.xml"/>\n'
            '    <subagent from="first.scena.xml"/>\n'
            '    <subagent from="second.scena.xml"/>\n'
            "  </routine>"
        ),
        encoding="utf-8",
    )
    Path("other-caller.scena.xml").write_text(
        compose_prompt_text(
            body='  <routine name="main"><subagent from="second.scena.xml"/></routine>'
        ),
        encoding="utf-8",
    )

    assert cli.main(argv=["check", "caller.scena.xml", "other-caller.scena.xml"]) == 1
    assert (
        capsys.readouterr().out
        == (
            "caller.scena.xml:4: <subagent> runs a prompt that waits for later input: "
            "<yield> at library.scena.xml:3\n"
        )
        * 2
    )


def compose_prompt_chain(*, kind, depth):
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
        return {"0.scena.xml": compose_prompt_text(body="\n".join([*routines, last]))}
    links = {
        "include": '  <include from="{next}.scena.xml"/>\n'
        '  <routine name="r{this}"><do>Work.</do></routine>',
        "subagent": '  <routine name="main">'
        '<subagent from="{next}.scena.xml"/></routine>',
    }
    files = {
        f"{i}.scena.xml": compose_prompt_text(
            body=links[kind].format(this=i, next=i + 1)
        )
        for i in range(depth)
    }
    # An included prompt has no routine named main.
    last = f"r{depth}" if kind == "include" else "main"
    files[f"{depth}.scena.xml"] = compose_prompt_text(
        body=f'  <routine name="{last}"><do>Stop.</do></routine>'
    )
    return files


@pytest.mark.parametrize("kind", ["call", "include", "subagent"])
def test_check_follows_a_chain_deeper_than_the_recursion_limit(
    *, kind, tmp_path, monkeypatch, capsys
):
    # The specification sets no limit on the depth of a chain of calls,
    # includes or subagents.
    for name, text in compose_prompt_chain(
        kind=kind, depth=sys.getrecursionlimit()
    ).items():
        (tmp_path / name).write_text(text)
    monkeypatch.chdir(tmp_path)
    assert cli.main(argv=["check", "0.scena.xml"]) == 0
    assert capsys.readouterr().out == ""
