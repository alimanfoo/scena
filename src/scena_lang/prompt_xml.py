"""Parse the XML shared by the prompt checker and formatter."""

from lxml import etree

UTF8_REQUIRED = "Prompt must be encoded in UTF-8 without a byte order mark"


def create_prompt_xml_parser() -> etree.XMLParser:
    """Keep literal XML and prevent entity expansion and network reads."""
    return etree.XMLParser(resolve_entities=False, no_network=True, strip_cdata=False)


def parse_prompt_xml(
    *, source: bytes, xml_parser: etree.XMLParser
) -> tuple[etree._Element, str]:
    """Return the root and original text of a Scena XML document."""
    try:
        text = source.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(UTF8_REQUIRED) from error
    if text.startswith("\ufeff") or "\0" in text:
        raise ValueError(UTF8_REQUIRED)

    root = etree.fromstring(source, xml_parser)
    info = root.getroottree().docinfo
    if info.encoding.lower() not in {"utf-8", "utf8"}:
        raise ValueError(UTF8_REQUIRED)
    if info.doctype:
        raise ValueError("Prompt has a document type declaration")
    return root, text
