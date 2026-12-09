# /// script
# requires-python = ">=3.12"
# dependencies = ["lxml==6.2.1"]
# ///
"""Check each Scena prompt for errors.

Each error is reported as FILE:LINE: MESSAGE, or as FILE: MESSAGE for an
error with no known line, such as a file that cannot be read. The exit
status is 1 if any prompt has an error, and 0 if none has.

A prompt is parsed as XML, then validated against the schema, scena.rng,
then checked against the requirements of the specification that the
schema cannot express. Each stage assumes that the one before it passed,
so a prompt with errors at one stage is not taken to the next. The
requirement that a prompt has no document type declaration is applied
before the schema, since the entities that a declaration defines would
hide content from the schema.
"""

import argparse
import sys
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from operator import attrgetter
from pathlib import Path

from lxml import etree

SCHEMA = etree.RelaxNG(file=str(Path(__file__).with_name("scena.rng")))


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


def series(*, items: list[str]) -> str:
    """Return two or more items as a list in prose, such as "3, 7 and 11"."""
    return f"{', '.join(items[:-1])} and {items[-1]}"


def duplicate_errors(*, elements: list[etree._Element], what: str) -> list[Error]:
    """Return an error for each name that more than one of the elements has.

    What the elements are, such as "Routines", opens each error's message.
    """
    lines = defaultdict(list)
    for element in elements:
        lines[element.get("name")].append(element.sourceline)
    return [
        Error(
            line=found[0],
            message=f"{what} at lines {series(items=list(map(str, found)))} "
            f'have the same name, "{name}"',
        )
        for name, found in lines.items()
        if len(found) > 1
    ]


def same_name_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each name that more than one element has, where it must not.

    No two routines have the same name, nor do two parameters of a routine,
    nor two with-params of a call.
    """
    errors = duplicate_errors(
        elements=list(root.iterchildren("routine")), what="Routines"
    )
    for routine in root.iterchildren("routine"):
        errors += duplicate_errors(
            elements=list(routine.iterchildren("param")), what="Parameters"
        )
    for call in root.iter("call"):
        errors += duplicate_errors(
            elements=list(call.iterchildren("with-param")), what="<with-param> elements"
        )
    return errors


def text_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each element with no text other than white space.

    The elements are those that hold text: context, rule, do, say, test,
    items and with-param.

    An element's text is its XPath string value, so a comment in it is not
    text. White space is as `str.isspace` defines it, which takes in the
    Unicode spaces as well as XML's four characters.
    """
    return [
        Error(
            line=element.sourceline,
            message=f"<{element.tag}> holds no text other than white space",
        )
        for element in root.iter(
            "context", "rule", "do", "say", "test", "items", "with-param"
        )
        if not element.xpath("string()").strip()
    ]


def main_parameter_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each parameter of a routine named main."""
    return [
        Error(
            line=param.sourceline,
            message=f'The routine named "main" has a parameter, "{param.get("name")}"',
        )
        for param in root.xpath("routine[@name='main']/param")
    ]


def with_param_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each with-param and parameter that do not match.

    A with-param that names no parameter of the routine that its call names
    is an error, as is a parameter of that routine that the call gives no
    value for. A call has no such error if it names no routine, or a name
    that more than one routine has, since another error reports that.
    """
    params = defaultdict(list)
    for routine in root.iterchildren("routine"):
        params[routine.get("name")].append(
            [param.get("name") for param in routine.iterchildren("param")]
        )
    errors = []
    for call in root.iter("call"):
        name = call.get("routine")
        if len(params.get(name, [])) != 1:
            continue
        [declared] = params[name]
        given = [each.get("name") for each in call.iterchildren("with-param")]
        errors += [
            Error(
                line=each.sourceline,
                message=f'<with-param> names no parameter of the routine "{name}", '
                f'"{each.get("name")}"',
            )
            for each in call.iterchildren("with-param")
            if each.get("name") not in declared
        ]
        errors += [
            Error(
                line=call.sourceline,
                message=f'<call> gives no value for the parameter "{param}" '
                f'of the routine "{name}"',
            )
            for param in dict.fromkeys(declared)
            if param not in given
        ]
    return errors


def unknown_routine_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each call that names no routine of the prompt."""
    names = {routine.get("name") for routine in root.iterchildren("routine")}
    return [
        Error(
            line=call.sourceline,
            message=f'<call> names no routine of the prompt, "{call.get("routine")}"',
        )
        for call in root.iter("call")
        if call.get("routine") not in names
    ]


def cycle_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each cycle of routines that call one another.

    Routines are known by name, so routines with the same name are taken
    together. A cycle lists its routines in the order in which they call one
    another, from the first in the prompt, and its error is at that
    routine's line. A routine that calls itself is a cycle of one.
    """
    lines = {}
    calls = defaultdict(set)
    for routine in root.iterchildren("routine"):
        name = routine.get("name")
        lines.setdefault(name, routine.sourceline)
        calls[name] |= {call.get("routine") for call in routine.iter("call")}
    order = list(lines)
    cycles = []

    def search(*, path: list[str]) -> None:
        # Each cycle is found once, from its first routine, by following
        # calls only to routines after that one.
        for callee in sorted(calls[path[-1]] & lines.keys(), key=order.index):
            if callee == path[0]:
                cycles.append(path)
            elif order.index(callee) > order.index(path[0]) and callee not in path:
                search(path=[*path, callee])

    for name in order:
        search(path=[name])
    errors = []
    for cycle in cycles:
        names = [f'"{name}"' for name in cycle]
        message = (
            f"Routine {names[0]} calls itself"
            if len(cycle) == 1
            else f"Routines {series(items=names)} call one another in a cycle"
        )
        errors.append(Error(line=lines[cycle[0]], message=message))
    return errors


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
        [
            *same_name_errors(root=root),
            *text_errors(root=root),
            *main_parameter_errors(root=root),
            *unknown_routine_errors(root=root),
            *with_param_errors(root=root),
            *cycle_errors(root=root),
        ],
        key=attrgetter("line"),
    )


def reported(*, path: Path, error: Error) -> str:
    """Return the line that reports an error in a prompt's file."""
    if error.line is None:
        return f"{path}: {error.message}"
    return f"{path}:{error.line}: {error.message}"


def report(*, path: Path) -> list[str]:
    """Return the lines that report the errors in a prompt's file."""
    try:
        source = path.read_bytes()
    except OSError as failure:
        errors = [Error(line=None, message=failure.strerror)]
    else:
        errors = check(source=source)
    return [reported(path=path, error=error) for error in errors]


def main(*, argv: Sequence[str] | None = None) -> int:
    """Check the prompts named on the command line, and return the exit status."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("files", nargs="+", type=Path, metavar="FILE")
    found = [
        line for path in parser.parse_args(argv).files for line in report(path=path)
    ]
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
