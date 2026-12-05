"""Find the errors in a prompt.

A prompt is parsed as XML, then validated against the schema, then checked
against the rules of the specification that the schema cannot express.
Each stage assumes that the one before it passed, so a prompt with errors
at one stage is not taken to the next. The rule that a prompt has no
document type declaration is applied before the schema, since the entities
that a declaration defines would hide content from the schema.
"""

from collections import defaultdict
from dataclasses import dataclass
from importlib.resources import files
from operator import attrgetter

from lxml import etree

SCHEMA = etree.RelaxNG(
    etree.fromstring(files("scena").joinpath("scena.rng").read_bytes())
)


@dataclass(frozen=True)
class Error:
    """An error in a prompt, and the line of its file where it is.

    The line is None for an error with no known line.
    """

    line: int | None
    message: str


def logged(*, log: etree._ListErrorLog) -> list[Error]:
    """Return the errors in an lxml error log."""
    return [Error(line=entry.line, message=entry.message) for entry in log]


def series(*, numbers: list[int]) -> str:
    """Return two or more numbers as a list in prose, such as "3, 7 and 11"."""
    return f"{', '.join(map(str, numbers[:-1]))} and {numbers[-1]}"


def same_name_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each name that more than one routine has."""
    lines = defaultdict(list)
    for routine in root.iterchildren("routine"):
        lines[routine.get("name")].append(routine.sourceline)
    return [
        Error(
            line=found[0],
            message=f"Routines at lines {series(numbers=found)} "
            f'have the same name, "{name}"',
        )
        for name, found in lines.items()
        if len(found) > 1
    ]


def action_text_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each action that holds no text other than white space.

    An action's text is its XPath string value, so a comment in it is not
    text. White space is as `str.isspace` defines it, which takes in the
    Unicode spaces as well as XML's four characters.
    """
    return [
        Error(
            line=action.sourceline,
            message="Action holds no text other than white space",
        )
        for action in root.iter("action")
        if not action.xpath("string()").strip()
    ]


def check(*, source: bytes) -> list[Error]:
    """Return the errors in a prompt, given the contents of its file."""
    # The checker reads files that it did not write, so it expands no entity
    # and reads nothing from the network.
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    try:
        root = etree.fromstring(source, parser)
    except etree.XMLSyntaxError as error:
        # lxml can raise the error with nothing in the parser's log, and even
        # with no message, and with the line 0 when it knows no line.
        return logged(log=parser.error_log.filter_from_errors()) or [
            Error(
                line=error.lineno or None,
                message=error.msg or "Prompt is not well-formed XML",
            )
        ]
    # lxml does not give the line of a document type declaration.
    if root.getroottree().docinfo.doctype:
        return [Error(line=None, message="Prompt has a document type declaration")]
    if not SCHEMA.validate(root):
        # As with the parser, nothing in lxml ensures that the log holds an
        # error.
        return logged(log=SCHEMA.error_log) or [
            Error(line=root.sourceline, message="Prompt does not match the schema")
        ]
    return sorted(
        [*same_name_errors(root=root), *action_text_errors(root=root)],
        key=attrgetter("line"),
    )
