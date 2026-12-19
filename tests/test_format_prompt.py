"""Test the formatting of Scena prompts."""

import os
from textwrap import dedent

import pytest
from lxml import etree

from scena_lang import check, cli, format_prompt


def format_prompt_text(*, text):
    source = text.encode()
    result = format_prompt.format_prompt(source=source)
    assert format_prompt.format_prompt(source=result) == result
    return result.decode()


def test_file_backed_context_keeps_its_empty_element():
    assert (
        format_prompt_text(text='<prompt><context from="project.md"/></prompt>\n')
        == '<prompt>\n  <context from="project.md"/>\n</prompt>\n'
    )


def test_file_backed_rule_keeps_its_xml_white_space():
    assert (
        format_prompt_text(text='<prompt><rule from="rules.md"> </rule></prompt>\n')
        == '<prompt>\n  <rule from="rules.md"> </rule>\n</prompt>\n'
    )


def test_lays_out_nested_instructions_routines_and_handlers(*, tmp_path):
    result = format_prompt_text(
        text='<prompt><routine name="main"><if><test>The file exists.</test>'
        "<think>Consider   whether the file is still needed.</think>"
        "<do>Delete the file.</do></if></routine>"
        '<whenever><test>The user agrees.</test><call routine="retry"/></whenever>'
        '<routine name="retry"><converse>'
        "<until>The user   chooses a name.</until></converse></routine></prompt>"
    )
    assert result == dedent("""\
        <prompt>
          <routine name="main">
            <if>
              <test>The file exists.</test>
              <think>Consider whether the file is still needed.</think>
              <do>Delete the file.</do>
            </if>
          </routine>

          <whenever>
            <test>The user agrees.</test>
            <call routine="retry"/>
          </whenever>

          <routine name="retry">
            <converse>
              <until>The user chooses a name.</until>
            </converse>
          </routine>
        </prompt>
        """)
    path = tmp_path / "prompt.scena.xml"
    path.write_text(result, encoding="utf-8")
    assert not any(check.check_prompt(path=path).values())


def test_paragraphs_wrap_to_the_width_available_inside_the_element():
    original = (
        "Run `uv run pytest -q --tb=short`, then record any failures that it reports."
    )
    result = format_prompt_text(
        text=f"<prompt><routine name='main'><do>{original}\n\n"
        "Repeat only the failed tests if a maintainer requests it."
        "</do></routine></prompt>"
    )
    assert (
        "      Run `uv run pytest -q --tb=short`, then record any failures that\n"
        in result
    )
    assert "\n      it reports.\n\n      Repeat only the failed tests" in result
    assert max(map(len, result.splitlines())) <= 72
    instruction = etree.fromstring(result.encode()).findtext("routine/do")
    assert instruction is not None
    assert (
        instruction.split()
        == (
            original + " Repeat only the failed tests if a maintainer requests it."
        ).split()
    )


def test_long_code_span_and_exact_quote_stay_on_one_line():
    command = "`tool " + " ".join(f"--option-{index}" for index in range(12)) + "`"
    quote = '"ready  to\tcontinue"'
    result = format_prompt_text(
        text=f"<prompt><context>Run {command}, then say {quote}.</context></prompt>"
    )
    assert f"\n    {command},\n" in result
    assert f"then say {quote}." in result


def test_quote_in_code_does_not_match_a_quote_in_prose():
    text = '<prompt><say>Run ``echo "one``,\nthen say "hello  world".</say></prompt>'
    result = format_prompt_text(text=text)
    assert '<say>Run ``echo "one``, then say "hello  world".</say>' in result


def test_hard_breaks_keep_their_source_spelling():
    text = (
        "<prompt><say>Send a message  \nThen check.\\\nAfter that, stop.</say></prompt>"
    )
    result = format_prompt_text(text=text)
    assert "Send a message  \n    Then check.\\\n    After that, stop." in result


def test_width_counts_escaped_xml_characters():
    text = "<prompt><context>" + "one &amp; two " * 10 + "finished.</context></prompt>"
    result = format_prompt_text(text=text)
    assert max(map(len, result.splitlines())) <= 72


def test_nested_markdown_paragraphs_wrap_with_their_prefixes():
    sentence = "Perform the action and check the result. " * 4 + "Stop."
    result = format_prompt_text(
        text=f"<prompt><say>- {sentence}\n\n&gt; {sentence}</say></prompt>"
    )
    assert "    - Perform the action" in result
    assert "      the action and" in result
    assert "    &gt; Perform the action" in result
    assert sum(line.startswith("    &gt; ") for line in result.splitlines()) > 1
    assert max(map(len, result.splitlines())) <= 72


def test_fenced_code_keeps_indentation_tabs_and_blank_lines():
    result = format_prompt_text(
        text="<prompt><routine name='main'><do>Save the following as example.py:\n"
        "~~~~python\ndef greet(name):\n\n\treturn f'Hello, {name}!'\n\n~~~~\n"
        "Then run the file.</do></routine></prompt>"
    )
    assert (
        "      ~~~~python\n      def greet(name):\n\n"
        "      \treturn f'Hello, {name}!'\n\n      ~~~~\n"
    ) in result
    assert "\n      Then run the file.\n" in result


def test_literals_mixed_content_and_attributes_keep_their_xml_text():
    source = (
        b"<prompt><routine name='main'><!-- inside the routine -->"
        b"<for-each><items><item> first\n\tsecond\n "
        b"</item></items><do>Read<!-- a comment --> the item.</do></for-each>"
        b"<call routine='work'><with-param name='literal'><![CDATA[ <path>\n\tx ]]>"
        b"</with-param><with-param name='selected' "
        b"select='The path containing &quot;this&quot; "
        b"that the user named in their latest message.'/></call>"
        b"</routine><routine name='work'>"
        b"<param name='literal'><![CDATA[ default\n\tvalue ]]></param>"
        b"<param name='selected' select='the &quot;backup&quot; file'/>"
        b"<do>Read both files.</do></routine></prompt>"
    )
    result = format_prompt_text(text=source.decode())
    assert "\n    <!-- inside the routine -->\n" in result
    assert "<do>Read<!-- a comment --> the item.</do>" in result
    assert "<![CDATA[ <path>\n\tx ]]>" in result
    assert "<item> first\n\tsecond\n </item>" in result
    nodes = ".//with-param"
    assert [
        node.attrib for node in etree.fromstring(result.encode()).findall(nodes)
    ] == [node.attrib for node in etree.fromstring(source).findall(nodes)]
    assert """select='The path containing "this" """ in result
    assert "that the user named in their latest message.'/>" in result
    assert "<![CDATA[ default\n\tvalue ]]>" in result
    assert """select='the "backup" file'""" in result


def test_reflows_prose_with_inconsistent_indentation():
    result = format_prompt_text(
        text="<prompt><context>\n  The file\n\tstill exists.\n</context></prompt>"
    )
    assert "  <context>The file still exists.</context>" in result


def test_declaration_and_document_comments_survive():
    declaration = "<?xml version='1.0' encoding='utf-8' standalone='no'?>"
    source = (declaration + "<!-- før --><prompt/><!-- efter -->").encode("utf-8")
    result = format_prompt.format_prompt(source=source)
    assert (
        result.decode("utf-8")
        == f"{declaration}\n<!-- før -->\n<prompt/>\n<!-- efter -->\n"
    )
    assert format_prompt.format_prompt(source=result) == result


def test_cli_formats_each_file_and_leaves_failures_untouched(
    *, tmp_path, capsys, monkeypatch
):
    malformed = tmp_path / "malformed.scena.xml"
    malformed.write_bytes(b"<prompt>")
    unsupported = tmp_path / "doctype.scena.xml"
    unsupported.write_bytes(b"<!DOCTYPE prompt><prompt/>")
    missing = tmp_path / "missing.scena.xml"
    valid = tmp_path / "valid.scena.xml"
    valid.write_bytes(b"<prompt><context>The file exists.</context></prompt>")

    monkeypatch.chdir(tmp_path)
    assert (
        cli.main(argv=["format", *map(str, (malformed, unsupported, missing, valid))])
        == 2
    )
    errors = capsys.readouterr().err
    assert f"{malformed.name}:" in errors
    assert f"{unsupported.name}: Prompt has a document type declaration" in errors
    assert f"{missing.name}:" in errors
    assert malformed.read_bytes() == b"<prompt>"
    assert unsupported.read_bytes() == b"<!DOCTYPE prompt><prompt/>"
    assert (
        valid.read_bytes()
        == b"<prompt>\n  <context>The file exists.</context>\n</prompt>\n"
    )


def test_refuses_to_write_if_wrapping_changes_words(*, tmp_path, monkeypatch, capsys):
    path = tmp_path / "prompt.scena.xml"
    original = b"<prompt><context>Preserve these words.</context></prompt>"
    path.write_bytes(original)
    monkeypatch.setattr(
        format_prompt.mdformat, "text", lambda *args, **kwargs: "Changed words.\n"
    )
    assert cli.main(argv=["format", str(path)]) == 2
    assert path.read_bytes() == original
    assert "line 1: formatting <context> changed its words" in capsys.readouterr().err


def test_keeps_original_if_replacement_fails(*, tmp_path, monkeypatch, capsys):
    path = tmp_path / "prompt.scena.xml"
    original = b"<prompt/>"
    path.write_bytes(original)

    def raise_replacement_error(*args, **kwargs):
        raise OSError("replacement failed")

    monkeypatch.setattr(type(path), "replace", raise_replacement_error)
    assert cli.main(argv=["format", str(path)]) == 2
    assert "replacement failed" in capsys.readouterr().err
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]


def test_keeps_an_already_formatted_file(*, tmp_path):
    path = tmp_path / "prompt.scena.xml"
    original = b"<prompt/>\n"
    path.write_bytes(original)
    timestamp = path.stat().st_mtime_ns
    assert cli.main(argv=["format", str(path)]) == 0
    assert path.read_bytes() == original
    assert path.stat().st_mtime_ns == timestamp


@pytest.mark.parametrize(
    "option",
    ["--check", "--diff"],
)
def test_read_only_modes_leave_already_formatted_files_alone(
    *, option, tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "prompt.scena.xml"
    canonical = b"<prompt/>\n"
    path.write_bytes(canonical)
    assert cli.main(argv=["format", option]) == 0
    assert capsys.readouterr() == ("", "")
    assert path.read_bytes() == canonical


def test_format_check_reports_changes_without_writing(*, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "prompt.scena.xml"
    original = b"<prompt><context>Keep me.</context></prompt>"
    path.write_bytes(original)
    assert cli.main(argv=["format", "--check", ".", str(path)]) == 1
    assert capsys.readouterr() == ("Would reformat: prompt.scena.xml\n", "")
    assert path.read_bytes() == original


@pytest.mark.parametrize(
    ("option", "header"),
    [
        ("--check", "Would reformat: prompt.scena.xml"),
        ("--diff", "--- prompt.scena.xml"),
    ],
)
def test_read_only_modes_report_one_change_for_paths_with_parent_segments(
    *, option, header, tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a").mkdir()
    path = tmp_path / "prompt.scena.xml"
    original = b"<prompt/>"
    path.write_bytes(original)

    alias = str(tmp_path / "a" / ".." / path.name)
    assert cli.main(argv=["format", option, path.name, alias]) == 1
    result = capsys.readouterr()
    assert result.out.splitlines().count(header) == 1
    assert result.err == ""
    assert path.read_bytes() == original


@pytest.mark.skipif(os.name == "nt", reason="POSIX resolves the symlink before '..'")
def test_format_follows_a_symlink_before_resolving_its_parent(
    *, tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "real" / "child"
    target.mkdir(parents=True)
    (tmp_path / "link").symlink_to(target, target_is_directory=True)
    (tmp_path / "prompt.scena.xml").write_bytes(b"<prompt/>\n")
    actual = target.parent / "prompt.scena.xml"
    original = b"<prompt><context>Reached through the link.</context></prompt>"
    actual.write_bytes(original)

    assert (
        cli.main(argv=["format", "--diff", "link/../prompt.scena.xml", str(actual)])
        == 1
    )
    result = capsys.readouterr()
    assert result.out.count("--- ") == 1
    assert "+  <context>Reached through the link.</context>\n" in result.out
    assert result.err == ""
    assert actual.read_bytes() == original


def test_format_diff_shows_line_endings_without_writing(
    *, tmp_path, monkeypatch, capsysbinary
):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "prompt.scena.xml"
    original = b"<prompt>\r\n<context>Keep me.</context></prompt>"
    path.write_bytes(original)
    assert cli.main(argv=["format", "--diff", path.name]) == 1
    assert capsysbinary.readouterr() == (
        b"--- prompt.scena.xml\n"
        b"+++ prompt.scena.xml\n"
        b"@@ -1,2 +1,3 @@\n"
        b"-<prompt>\r\n"
        b"-<context>Keep me.</context></prompt>\n"
        b"\\ No newline at end of file\n"
        b"+<prompt>\n"
        b"+  <context>Keep me.</context>\n"
        b"+</prompt>\n",
        b"",
    )
    assert path.read_bytes() == original


@pytest.mark.parametrize(
    "names",
    [("malformed.xml", "would-change.xml"), ("would-change.xml", "malformed.xml")],
)
def test_format_error_takes_precedence_over_changes(
    *, names, tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    malformed = tmp_path / "malformed.xml"
    malformed.write_bytes(b"<prompt>")
    unformatted = tmp_path / "would-change.xml"
    unformatted.write_bytes(b"<prompt/>")

    assert cli.main(argv=["format", "--check", *names]) == 2
    captured = capsys.readouterr()
    assert captured.out == f"Would reformat: {unformatted.name}\n"
    assert captured.err.startswith(f"{malformed.name}: ")
    assert malformed.read_bytes() == b"<prompt>"
    assert unformatted.read_bytes() == b"<prompt/>"
