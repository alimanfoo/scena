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

import argparse
import re
import sys
from codecs import BOM_UTF8, BOM_UTF16_BE, BOM_UTF16_LE, BOM_UTF32_BE, BOM_UTF32_LE
from collections.abc import Sequence
from io import BytesIO
from pathlib import Path
from typing import Literal

import mdformat
from lxml import etree
from markdown_it import MarkdownIt

WIDTH = 72
PROSE = {"context", "rule", "do", "say", "assert", "test"}
SECTION = {"routine", "whenever"}
MARKDOWN = MarkdownIt()
DECLARATION = re.compile(r"\A<\?xml\s.*?\?>", re.DOTALL)
QUOTED = re.compile(r'"[^"\n]*"')
# These markers cannot occur in parsed XML or be mistaken for Markdown whitespace.
QUOTE_SPACE = str.maketrans({" ": "\x01", "\t": "\x02"})
RESTORE_SPACE = str.maketrans({"\x01": " ", "\x02": "\t"})
BOM_ENCODINGS = (
    (BOM_UTF32_BE, "utf-32-be"),
    (BOM_UTF32_LE, "utf-32-le"),
    (BOM_UTF16_BE, "utf-16-be"),
    (BOM_UTF16_LE, "utf-16-le"),
    (BOM_UTF8, "utf-8"),
)


def unindent(*, prose: str) -> str:
    """Remove common XML indentation without stripping whitespace inside code."""
    prose = re.sub(r"\n[ \t]*\Z", "", prose).lstrip("\n")
    lines = prose.split("\n")
    indents = re.findall(r"(?m)^([ \t]*)(?=[^ \t\n])", prose)
    margin = min(indents, key=len, default="")
    while any(not indent.startswith(margin) for indent in indents):
        margin = margin[:-1]
    return "\n".join(line.removeprefix(margin) for line in lines)


def wrap(*, prose: str, width: int | Literal["no"]) -> str:
    """Wrap top-level Markdown paragraphs and keep other blocks as written."""
    lines = prose.split("\n")
    for token in reversed(MARKDOWN.parse(prose)):
        if token.type != "paragraph_open" or token.level != 0 or token.map is None:
            continue
        start, end = token.map
        paragraph = "\n".join(lines[start:end])
        protected = QUOTED.sub(lambda match: match[0].translate(QUOTE_SPACE), paragraph)
        wrapped = mdformat.text(protected, options={"wrap": width}).rstrip("\n")
        lines[start:end] = [wrapped.translate(RESTORE_SPACE)]
    return "\n".join(lines)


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
    if original.split() != formatted.split():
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
    xml = etree.tostring(document, encoding="unicode", pretty_print=True)
    if declaration is not None:
        xml = declaration[0] + "\n" + xml
    return bom + xml.encode(encoding, errors="xmlcharrefreplace")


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
                path.write_bytes(formatted)
        except (OSError, ValueError, LookupError, etree.XMLSyntaxError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
