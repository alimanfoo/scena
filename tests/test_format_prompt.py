"""Test the formatting of Scena prompts."""

import runpy
import sys
from textwrap import dedent

import pytest
from lxml import etree

from scena_lang import cli, format_prompt
from scena_lang.check import report


def formatted(*, text):
    source = text.encode()
    result = format_prompt.format_prompt(source=source)
    assert format_prompt.format_prompt(source=result) == result
    return result.decode()


def test_nesting_short_instructions_and_prompt_sections(*, tmp_path):
    result = formatted(
        text='<prompt><routine name="main"><if><test>The file exists.</test>'
        "<do>Delete the file.</do></if></routine>"
        '<whenever><test>The user agrees.</test><call routine="retry"/></whenever>'
        '<routine name="retry"><yield/></routine></prompt>'
    )
    assert result == dedent("""\
        <prompt>
          <routine name="main">
            <if>
              <test>The file exists.</test>
              <do>Delete the file.</do>
            </if>
          </routine>

          <whenever>
            <test>The user agrees.</test>
            <call routine="retry"/>
          </whenever>

          <routine name="retry">
            <yield/>
          </routine>
        </prompt>
        """)
    path = tmp_path / "prompt.scena.xml"
    path.write_text(result, encoding="utf-8")
    assert report(path=path) == []


def test_paragraphs_wrap_to_the_width_available_inside_the_element():
    original = (
        "Run `uv run pytest -q --tb=short`, then record any failures that it reports."
    )
    result = formatted(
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
    result = formatted(
        text=f"<prompt><context>Run {command}, then say {quote}.</context></prompt>"
    )
    assert f"\n    {command},\n" in result
    assert f"then say {quote}." in result


def test_quote_in_code_does_not_match_a_quote_in_prose():
    text = '<prompt><say>Run ``echo "one``,\nthen say "hello  world".</say></prompt>'
    result = formatted(text=text)
    assert '<say>Run ``echo "one``, then say "hello  world".</say>' in result


def test_hard_breaks_keep_their_source_spelling():
    text = (
        "<prompt><say>Send a message  \nThen check.\\\nAfter that, stop.</say></prompt>"
    )
    result = formatted(text=text)
    assert "Send a message  \n    Then check.\\\n    After that, stop." in result


def test_width_counts_escaped_xml_characters():
    text = "<prompt><context>" + "one &amp; two " * 10 + "finished.</context></prompt>"
    result = formatted(text=text)
    assert max(map(len, result.splitlines())) <= 72


def test_nested_markdown_paragraphs_wrap_with_their_prefixes():
    sentence = "Perform the action and check the result. " * 4 + "Stop."
    result = formatted(
        text=f"<prompt><say>- {sentence}\n\n&gt; {sentence}</say></prompt>"
    )
    assert "    - Perform the action" in result
    assert "      the action and" in result
    assert "    &gt; Perform the action" in result
    assert sum(line.startswith("    &gt; ") for line in result.splitlines()) > 1
    assert max(map(len, result.splitlines())) <= 72


def test_fenced_code_keeps_indentation_tabs_and_blank_lines():
    result = formatted(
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
        b"<param name='literal'/><param name='selected'/>"
        b"<do>Read both files.</do></routine></prompt>"
    )
    result = formatted(text=source.decode())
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


def test_reflows_prose_with_inconsistent_indentation():
    result = formatted(
        text="<prompt><context>\n  The file\n\tstill exists.\n</context></prompt>"
    )
    assert "  <context>The file still exists.</context>" in result


@pytest.mark.parametrize("encoding", ["iso-8859-1", "utf-16", "utf-32", "utf-8-sig"])
def test_declaration_and_document_comments_survive(*, encoding):
    declared = encoding.removesuffix("-sig")
    declaration = f"<?xml version='1.0' encoding='{declared}' standalone='no'?>"
    source = (declaration + "<!-- før --><prompt/><!-- efter -->").encode(encoding)
    result = format_prompt.format_prompt(source=source)
    assert (
        result.decode(encoding)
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

    monkeypatch.setattr(
        sys,
        "argv",
        ["scena-lang", "format", *map(str, (malformed, unsupported, missing, valid))],
    )
    assert cli.main() == 1
    errors = capsys.readouterr().err
    assert str(malformed) in errors
    assert f"{unsupported}: prompts cannot have a document type declaration" in errors
    assert str(missing) in errors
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
    assert format_prompt.main(argv=[str(path)]) == 1
    assert path.read_bytes() == original
    assert "line 1: formatting <context> changed its words" in capsys.readouterr().err


def test_keeps_original_if_replacement_fails(*, tmp_path, monkeypatch, capsys):
    path = tmp_path / "prompt.scena.xml"
    original = b"<prompt/>"
    path.write_bytes(original)

    def failed_replace(*args, **kwargs):
        raise OSError("replacement failed")

    monkeypatch.setattr(type(path), "replace", failed_replace)
    assert format_prompt.main(argv=[str(path)]) == 1
    assert "replacement failed" in capsys.readouterr().err
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]


def test_runs_as_a_script(*, tmp_path, monkeypatch):
    path = tmp_path / "prompt.scena.xml"
    original = b"<prompt/>\n"
    path.write_bytes(original)
    timestamp = path.stat().st_mtime_ns
    monkeypatch.setattr(sys, "argv", [format_prompt.__file__, str(path)])
    with pytest.raises(SystemExit) as exit_:
        runpy.run_path(format_prompt.__file__, run_name="__main__")
    assert exit_.value.code == 0
    assert path.read_bytes() == original
    assert path.stat().st_mtime_ns == timestamp
