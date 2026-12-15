# /// script
# requires-python = ">=3.12"
# dependencies = ["lxml==6.2.1", "markdown-it-py==4.3.0", "mdformat==1.0.0"]
# ///
"""Format named Scena prompt files in place.

Indent XML by two spaces and separate routines and handlers with a blank
line. Keep prose that fits within 72 columns on one line. Otherwise put
the tags on separate lines and wrap Markdown paragraphs at 72 columns
including the prose indentation. Preserve Markdown blocks, inline code,
quoted text, literal values, attribute values, and XML comments.
Report errors on stderr and exit 1 if any file could not be formatted.
"""

from __future__ import annotations

import argparse
import re
import sys
from codecs import BOM_UTF8, BOM_UTF16_BE, BOM_UTF16_LE, BOM_UTF32_BE, BOM_UTF32_LE
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TYPE_CHECKING, Literal
from xml.sax.saxutils import escape

import mdformat
from lxml import etree
from markdown_it import MarkdownIt
from markdown_it.rules_inline import backtick

if TYPE_CHECKING:
    from collections.abc import Sequence

    from markdown_it.rules_inline import StateInline
    from markdown_it.token import Token

WIDTH = 72
PROSE = {"context", "rule", "do", "say", "assert", "test"}
SECTION = {"routine", "whenever"}
DECLARATION = re.compile(r"\A<\?xml\s.*?\?>", re.DOTALL)
EXACT_TEXT = re.compile(r'"[^"\n]*"|[<>&]')
HARD_BREAK = re.compile(r"((?<!\\)(?:\\\\)*\\\n| {2,}\n)")
XML_MARKUP = re.compile(r"<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>|<[^<>]+>", re.S)
QUOTED_SELECT = re.compile(r'\sselect="([^"]*&quot;[^"]*)"')
BOM_ENCODINGS = (
    (BOM_UTF32_BE, "utf-32-be"),
    (BOM_UTF32_LE, "utf-32-le"),
    (BOM_UTF16_BE, "utf-16-be"),
    (BOM_UTF16_LE, "utf-16-le"),
    (BOM_UTF8, "utf-8"),
)


def code_span(*, state: StateInline, silent: bool) -> bool:
    """Record the source range of an inline code span."""
    start = state.pos
    previous_count = len(state.tokens)
    consumed = backtick(state, silent)
    if len(state.tokens) > previous_count:
        state.tokens[-1].meta["source_range"] = (start, state.pos)
    return consumed


def markdown_parser() -> MarkdownIt:
    """Parse Markdown with source ranges for protected inline code."""
    parser = MarkdownIt()
    parser.inline.ruler.at(
        "backticks", lambda state, silent: code_span(state=state, silent=silent)
    )
    return parser


MARKDOWN = markdown_parser()


class ProtectedText:
    """Replace text with unbreakable markers of its serialized XML width."""

    def __init__(self, *, marker: str) -> None:
        """Start with no saved text."""
        self.marker = marker
        self.saved: list[str] = []

    def mask(self, *, text: str) -> str:
        """Save a string and give mdformat an opaque token in its place."""
        self.saved.append(text)
        # XML character data cannot contain these non-whitespace controls.
        return self.marker + "\x02" * (len(escape(text)) - 1)

    def restore(self, *, text: str) -> str:
        """Restore the strings in their source order."""
        saved = iter(self.saved)
        return re.sub(self.marker + "\x02*", lambda _: next(saved), text)


def unindent(*, prose: str) -> str:
    """Remove common XML indentation without stripping whitespace inside code."""
    prose = re.sub(r"\n[ \t]*\Z", "", prose).lstrip("\n")
    lines = prose.split("\n")
    indents = re.findall(r"(?m)^([ \t]*)(?=[^ \t\n])", prose)
    margin = min(indents, key=len, default="")
    while any(not indent.startswith(margin) for indent in indents):
        margin = margin[:-1]
    return "\n".join(line.removeprefix(margin) for line in lines)


def wrap_paragraph(*, inline: Token, width: int | Literal["no"]) -> str:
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


def wrap(*, prose: str, width: int | Literal["no"]) -> str:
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
        available = (
            width
            if width == "no"
            else max(1, width - len(escape(prefix.expandtabs(4))))
        )
        wrapped = wrap_paragraph(inline=inline, width=available).split("\n")
        continuation = re.sub(r"[^ \t>]", " ", prefix)
        lines[start:end] = [
            "\n".join(
                [prefix + wrapped[0], *(continuation + line for line in wrapped[1:])]
            )
        ]
    return "\n".join(lines)


def prose_signature(*, prose: str) -> list[tuple]:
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
    element.text = wrap(prose=prose, width="no")
    inline = etree.tostring(element, encoding="unicode", with_tail=False)
    if "\n" not in element.text and len(indent) + len(inline) <= WIDTH:
        formatted = element.text
    else:
        margin = indent + "  "
        formatted = wrap(prose=prose, width=max(1, WIDTH - len(margin)))
        lines = [margin + line if line else line for line in formatted.split("\n")]
        element.text = "\n" + "\n".join(lines) + "\n" + indent
    if prose_signature(prose=prose) != prose_signature(prose=formatted):
        raise ValueError(
            f"line {element.sourceline}: formatting <{element.tag}> changed its words"
        )


def lay_out(*, element: etree._Element, depth: int) -> None:
    """Lay out XML while keeping literal and mixed character content."""
    indent = "  " * depth
    if not len(element):
        if element.tag in PROSE and element.text:
            lay_out_prose(element=element, indent=indent, original=element.text)
        return
    if (element.text or "").strip() or any(
        (child.tail or "").strip() for child in element
    ):
        return
    lay_out_children(element=element, depth=depth, indent=indent)


def lay_out_children(*, element: etree._Element, depth: int, indent: str) -> None:
    """Indent structural children and add space before a following section."""
    child_indent = "\n" + indent + "  "
    element.text = child_indent
    for child in element:
        if isinstance(child.tag, str):
            lay_out(element=child, depth=depth + 1)
        following = child.getnext()
        if following is None:
            child.tail = "\n" + indent
        else:
            child.tail = ("\n" if following.tag in SECTION else "") + child_indent


def format_prompt(*, source: bytes) -> bytes:
    """Return a prompt in canonical layout without changing its encoding."""
    parser = etree.XMLParser(resolve_entities=False, no_network=True, strip_cdata=False)
    document = etree.parse(BytesIO(source), parser)
    if document.docinfo.doctype:
        raise ValueError("prompts cannot have a document type declaration")
    lay_out(element=document.getroot(), depth=0)
    encoding = document.docinfo.encoding
    bom, encoding = next(
        ((mark, codec) for mark, codec in BOM_ENCODINGS if source.startswith(mark)),
        (b"", encoding),
    )
    declaration = DECLARATION.match(source[len(bom) :].decode(encoding))
    xml = XML_MARKUP.sub(
        lambda match: quote_select(match=match),
        etree.tostring(document, encoding="unicode", pretty_print=True),
    )
    if declaration is not None:
        xml = declaration[0] + "\n" + xml
    return bom + xml.encode(encoding, errors="xmlcharrefreplace")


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
    with NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
        staged = Path(temporary.name)
        try:
            temporary.write(content)
            temporary.close()
            staged.chmod(target.stat().st_mode)
            staged.replace(target)
        finally:
            temporary.close()
            staged.unlink(missing_ok=True)


def main(*, argv: Sequence[str] | None = None) -> int:
    """Format each named file and report errors with its path."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    files = parser.parse_args(argv).files
    status = 0
    for path in files:
        try:
            original = path.read_bytes()
            formatted = format_prompt(source=original)
            if formatted != original:
                replace_prompt(path=path, content=formatted)
        except (OSError, ValueError, LookupError, etree.XMLSyntaxError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
