"""Lay out Scena prompts.

Indent XML by two spaces and separate routines and handlers with a blank
line. Keep prose that fits within 72 columns on one line. Otherwise put
the tags on separate lines and wrap Markdown paragraphs at 72 columns
including the prose indentation. Preserve Markdown blocks, code spans,
quoted text, literal values, attribute values, and XML comments.
"""

from __future__ import annotations

import re
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING
from xml.sax.saxutils import escape

import mdformat
from lxml import etree
from markdown_it import MarkdownIt
from markdown_it.rules_inline import backtick

from scena_lang import prompt_xml

if TYPE_CHECKING:
    from markdown_it.rules_inline import StateInline
    from markdown_it.token import Token

WIDTH = 72
PROSE = {"context", "rule", "do", "say", "think", "assert", "test", "until"}
ROUTINE_AND_HANDLER_TAGS = {"routine", "whenever"}
DECLARATION = re.compile(r"\A<\?xml\s.*?\?>", re.DOTALL)
EXACT_TEXT = re.compile(r'"[^"\n]*"|[<>&]')
HARD_BREAK = re.compile(r"((?<!\\)(?:\\\\)*\\\n| {2,}\n)")
XML_MARKUP = re.compile(r"<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>|<[^<>]+>", re.S)
QUOTED_SELECT = re.compile(r'\sselect="([^"]*&quot;[^"]*)"')


def did_consume_backticks(*, state: StateInline, is_silent: bool) -> bool:
    """Consume backticks and record the source range of any code span produced."""
    start = state.pos
    previous_count = len(state.tokens)
    has_consumed_backticks = backtick(state, is_silent)
    if len(state.tokens) > previous_count:
        state.tokens[-1].meta["source_range"] = (start, state.pos)
    return has_consumed_backticks


MARKDOWN = MarkdownIt()
MARKDOWN.inline.ruler.at(
    "backticks",
    lambda state, is_silent: did_consume_backticks(state=state, is_silent=is_silent),
)


class ProtectedText:
    """Replace text with unbreakable markers of its serialized XML width."""

    def __init__(self, *, marker: str) -> None:
        """Start with no saved text."""
        self.marker = marker
        self.saved: list[str] = []

    def mask(self, *, text: str) -> str:
        """Save a string and give mdformat an opaque token in its place."""
        self.saved.append(text)
        # These control characters are forbidden in XML character data.
        return self.marker + "\x02" * (len(escape(text)) - 1)

    def restore(self, *, text: str) -> str:
        """Restore the strings in their source order."""
        saved = iter(self.saved)
        return re.sub(self.marker + "\x02*", lambda _: next(saved), text)


def unindent(*, prose: str) -> str:
    """Remove common XML indentation without stripping white space inside code."""
    prose = re.sub(r"\n[ \t]*\Z", "", prose).lstrip("\n")
    lines = prose.split("\n")
    indents = re.findall(r"(?m)^([ \t]*)(?=[^ \t\n])", prose)
    margin = min(indents, key=len, default="")
    while any(not indent.startswith(margin) for indent in indents):
        margin = margin[:-1]
    return "\n".join(line.removeprefix(margin) for line in lines)


def wrap_paragraph(*, inline: Token, width: int) -> str:
    """Wrap Markdown without letting code or quoted text change."""
    code = ProtectedText(marker="\x01")
    parts = []
    start = 0
    for child in inline.children or ():
        if child.type == "code_inline":
            begin, end = child.meta["source_range"]
            parts.extend(
                (inline.content[start:begin], code.mask(text=inline.content[begin:end]))
            )
            start = end
    parts.append(inline.content[start:])

    exact = ProtectedText(marker="\x03")
    source = EXACT_TEXT.sub(lambda match: exact.mask(text=match[0]), "".join(parts))
    segments = HARD_BREAK.split(source)
    segments[::2] = [
        mdformat.text(segment, options={"wrap": width}).rstrip("\n")
        for segment in segments[::2]
    ]
    return code.restore(text=exact.restore(text="".join(segments)))


def wrap_markdown_paragraphs(*, prose: str, width: int) -> str:
    """Wrap Markdown paragraphs and keep other blocks as written."""
    lines = prose.split("\n")
    tokens = MARKDOWN.parse(prose)
    for index in reversed(range(len(tokens))):
        token = tokens[index]
        if token.type != "paragraph_open" or token.map is None:
            continue
        start, end = token.map
        inline = tokens[index + 1]
        first_line = inline.content.split("\n", 1)[0]
        prefix = lines[start].rpartition(first_line)[0] if token.level else ""
        available = max(1, width - len(escape(prefix.expandtabs(4))))
        wrapped = wrap_paragraph(inline=inline, width=available).split("\n")
        continuation = re.sub(r"[^ \t>]", " ", prefix)
        lines[start:end] = [
            "\n".join(
                [prefix + wrapped[0], *(continuation + line for line in wrapped[1:])]
            )
        ]
    return "\n".join(lines)


def describe_prose_structure(*, prose: str) -> list[tuple]:
    """Identify Markdown blocks and their words independently of wrapping."""
    return [
        (
            token.type,
            token.tag,
            token.attrs,
            token.markup,
            token.info,
            token.content.split(),
        )
        for token in MARKDOWN.parse(prose)
    ]


def lay_out_prose(*, element: etree._Element, indent: str, original: str) -> None:
    """Choose inline or block layout and verify the words before writing."""
    prose = unindent(prose=original)
    margin = indent + "  "
    formatted = wrap_markdown_paragraphs(prose=prose, width=max(1, WIDTH - len(margin)))
    element.text = formatted
    inline = etree.tostring(element, encoding="unicode", with_tail=False)
    if "\n" in formatted or len(indent) + len(inline) > WIDTH:
        lines = [margin + line if line else line for line in formatted.split("\n")]
        element.text = "\n" + "\n".join(lines) + "\n" + indent
    if describe_prose_structure(prose=prose) != describe_prose_structure(
        prose=formatted
    ):
        raise ValueError(
            f"line {element.sourceline}: formatting <{element.tag}> changed its words"
        )


def lay_out_element(*, element: etree._Element, depth: int) -> None:
    """Lay out XML while keeping literal and mixed character content."""
    indent = "  " * depth
    if not len(element):
        if element.tag in PROSE and element.text and "from" not in element.attrib:
            lay_out_prose(element=element, indent=indent, original=element.text)
        return
    if (element.text or "").strip() or any(
        (child.tail or "").strip() for child in element
    ):
        return
    lay_out_children(element=element, depth=depth, indent=indent)


def lay_out_children(*, element: etree._Element, depth: int, indent: str) -> None:
    """Indent children and separate routines and handlers with a blank line."""
    child_indent = "\n" + indent + "  "
    element.text = child_indent
    for child in element:
        if isinstance(child.tag, str):
            lay_out_element(element=child, depth=depth + 1)
        following = child.getnext()
        if following is None:
            child.tail = "\n" + indent
        else:
            child.tail = (
                "\n" if following.tag in ROUTINE_AND_HANDLER_TAGS else ""
            ) + child_indent


def format_prompt(*, source: bytes) -> bytes:
    """Return a UTF-8 prompt in canonical layout."""
    root, text = prompt_xml.parse_prompt_xml(
        source=source, xml_parser=prompt_xml.create_prompt_xml_parser()
    )
    document = root.getroottree()
    lay_out_element(element=root, depth=0)
    declaration = DECLARATION.match(text)
    xml = XML_MARKUP.sub(
        lambda match: quote_select(match=match),
        etree.tostring(document, encoding="unicode", pretty_print=True),
    )
    if declaration is not None:
        xml = declaration[0] + "\n" + xml
    return xml.encode("utf-8")


def quote_select(*, match: re.Match[str]) -> str:
    """Use single delimiters for select attributes containing double quotes."""
    tag = match[0]
    if tag.startswith(("<!", "<?")):
        return tag
    return QUOTED_SELECT.sub(
        lambda attribute: (
            attribute[0].split('"', 1)[0]
            + "'"
            + attribute[1].replace("'", "&apos;").replace("&quot;", '"')
            + "'"
        ),
        tag,
    )


def replace_prompt(*, path: Path, content: bytes) -> None:
    """Write beside the original and replace it only after the write succeeds."""
    target = path.resolve()
    with TemporaryDirectory(dir=target.parent) as directory:
        staged = Path(directory) / target.name
        staged.write_bytes(content)
        staged.chmod(target.stat().st_mode)
        staged.replace(target)
