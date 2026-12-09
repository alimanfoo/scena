# /// script
# requires-python = ">=3.12"
# dependencies = ["lxml==6.2.1"]
# ///
"""Check each Scena prompt for errors.

Each error is reported as FILE:LINE: MESSAGE, or as FILE: MESSAGE for an
error with no known line, such as a file that cannot be read. The exit
status is 1 if any prompt has an error, and 0 if none has.

A prompt is checked with the prompts that it includes, and each error is
reported in the file where it is, named by the path that leads to it
from the prompt's, through the includes.
Each file is parsed as XML, then validated against the schema, scena.rng,
and its includes are followed. Only if every file passes are they checked
against the requirements of the specification that the schema cannot
express, since those requirements concern the files together. The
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

# A file's device and inode.
type FileId = tuple[int, int]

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


@dataclass(frozen=True)
class Prompt:
    """A prompt's file that the checker has read and validated.

    The name is the file's path as the checker reports it, and the includes
    are each include element of the prompt with the identity of the file
    that it names, for each file that is valid.
    """

    name: str
    root: etree._Element
    includes: list[tuple[etree._Element, FileId]]


def routine_errors(*, prompts: list[Prompt]) -> dict[str, list[Error]]:
    """Return an error for each name that more than one routine has.

    The routines are those of all the prompts. Routines in one file are
    reported by their lines, and routines in more than one by their files
    and lines.
    """
    found = defaultdict(list)
    for prompt in prompts:
        for routine in prompt.root.iterchildren("routine"):
            found[routine.get("name")].append((prompt.name, routine.sourceline))
    errors = defaultdict(list)
    for name, places in found.items():
        if len(places) < 2:
            continue
        if len({where for where, _ in places}) == 1:
            at = series(items=[str(line) for _, line in places])
            message = f'Routines at lines {at} have the same name, "{name}"'
        else:
            at = series(items=[f"{where}:{line}" for where, line in places])
            message = f'Routines at {at} have the same name, "{name}"'
        errors[places[0][0]].append(Error(line=places[0][1], message=message))
    return errors


def same_name_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each name that more than one element has, where it must not.

    No two parameters of a routine have the same name, nor do two
    with-params of a call.
    """
    errors = []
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

    The elements are those that hold text: context, rule, do, say, assert,
    test, items and with-param.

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
            "context", "rule", "do", "say", "assert", "test", "items", "with-param"
        )
        if not element.xpath("string()").strip()
    ]


# The elements that are instructions.
INSTRUCTIONS = (
    "do",
    "say",
    "call",
    "if",
    "choose",
    "for-each",
    "while",
    "try",
    "assert",
    "return",
    "exit",
)


# The article that comes before each element that ends a sequence early.
ARTICLES = {"return": "a", "exit": "an"}


def unreachable_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each instruction that follows a return or an exit.

    The error is at the first instruction after the return or the exit in
    the same sequence, since none of them is ever executed. A catch element
    is not an instruction of the sequence that it follows.
    """
    errors = []
    for stop in root.iter("return", "exit"):
        following = next(
            (each for each in stop.itersiblings() if each.tag in INSTRUCTIONS), None
        )
        if following is not None:
            errors.append(
                Error(
                    line=following.sourceline,
                    message=f"<{following.tag}> follows {ARTICLES[stop.tag]} "
                    f"<{stop.tag}> in the same sequence, so it is never executed",
                )
            )
    return errors


def main_parameter_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each parameter of a routine named main."""
    return [
        Error(
            line=param.sourceline,
            message=f'The routine named "main" has a parameter, "{param.get("name")}"',
        )
        for param in root.xpath("routine[@name='main']/param")
    ]


def included_main_errors(
    *, prompt: Prompt, prompts: dict[FileId, Prompt]
) -> list[Error]:
    """Return an error for each include of a prompt with a routine named main."""
    return [
        Error(
            line=element.sourceline,
            message='<include> names a prompt with a routine named "main", '
            f'"{element.get("from")}"',
        )
        for element, file in prompt.includes
        if prompts[file].root.xpath("routine[@name='main']")
    ]


def with_param_errors(
    *, root: etree._Element, routines: list[etree._Element]
) -> list[Error]:
    """Return an error for each with-param and parameter that do not match.

    A with-param that names no parameter of the routine that its call names
    is an error, as is a parameter of that routine that the call gives no
    value for. The routines are those that the prompt's calls can name. A
    call has no such error if it names no routine, or a name that more than
    one routine has, since another error reports that.
    """
    params = defaultdict(list)
    for routine in routines:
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


def unknown_routine_errors(
    *, root: etree._Element, routines: list[etree._Element]
) -> list[Error]:
    """Return an error for each call that names none of the routines.

    The routines are those that the prompt's calls can name.
    """
    names = {routine.get("name") for routine in routines}
    return [
        Error(
            line=call.sourceline,
            message="<call> names no routine of its file or of the files that it "
            f'includes, "{call.get("routine")}"',
        )
        for call in root.iter("call")
        if call.get("routine") not in names
    ]


def call_graph(
    *, prompts: list[Prompt], visible: dict[str, set[str]]
) -> tuple[dict[str, tuple[str, int]], dict[str, set[str]]]:
    """Return where each routine is, and the routines that each calls, by name.

    A routine is where the first routine with its name is: its file's name
    and its line. Routines with the same name are taken together. A call
    counts only if it names a routine that its file can call: one of the
    names that are visible to the file, by the file's name.
    """
    lines = {}
    calls = defaultdict(set)
    for prompt in prompts:
        for routine in prompt.root.iterchildren("routine"):
            name = routine.get("name")
            lines.setdefault(name, (prompt.name, routine.sourceline))
            calls[name] |= {
                call.get("routine")
                for call in routine.iter("call")
                if call.get("routine") in visible[prompt.name]
            }
    return lines, calls


def cycle_errors(
    *, prompts: list[Prompt], visible: dict[str, set[str]]
) -> dict[str, list[Error]]:
    """Return an error for each cycle of routines that call one another.

    The routines are those of all the prompts. Routines are known by name,
    so routines with the same name are taken together. A cycle lists its
    routines in the order in which they call one another, from the first in
    the prompts, and its error is at that routine's line in its file. A
    routine that calls itself is a cycle of one.
    """
    lines, calls = call_graph(prompts=prompts, visible=visible)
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
    errors = defaultdict(list)
    for cycle in cycles:
        names = [f'"{name}"' for name in cycle]
        message = (
            f"Routine {names[0]} calls itself"
            if len(cycle) == 1
            else f"Routines {series(items=names)} call one another in a cycle"
        )
        where, line = lines[cycle[0]]
        errors[where].append(Error(line=line, message=message))
    return errors


def parse(*, source: bytes) -> tuple[etree._Element | None, list[Error]]:
    """Return a prompt's root element, given the contents of its file, and its errors.

    The root is None if the file is not well-formed XML, has a document type
    declaration or does not match the schema.
    """
    # The checker reads files that it did not write, so it expands no entity
    # and reads nothing from the network.
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    try:
        root = etree.fromstring(source, parser)
    except etree.XMLSyntaxError as error:
        # lxml can raise the error with nothing in the parser's log, and even
        # with no message, and with the line 0 when it knows no line.
        return None, logged(log=parser.error_log.filter_from_errors()) or [
            Error(
                line=error.lineno or None,
                message=error.msg or "Prompt is not well-formed XML",
            )
        ]
    # lxml does not give the line of a document type declaration.
    if root.getroottree().docinfo.doctype:
        return None, [
            Error(line=None, message="Prompt has a document type declaration")
        ]
    if not SCHEMA.validate(root):
        # As with the parser, nothing in lxml ensures that the log holds an
        # error.
        return None, logged(log=SCHEMA.error_log) or [
            Error(line=root.sourceline, message="Prompt does not match the schema")
        ]
    return root, []


def identity(*, path: Path) -> FileId:
    """Return a file's device and inode, which identify it however it is named."""
    status = path.stat()
    return status.st_dev, status.st_ino


class Reader:
    """Reads a prompt's file and the files that it includes.

    It reads each file by the path that leads to it, as an agent would, and
    names the file by that path. It keeps each file that is valid, by its
    identity, in the order in which an include first reaches it, and the
    errors in each file that it reads, by its name. A file that more than
    one include names is read once.
    """

    def __init__(self) -> None:
        """Start with no file read."""
        self.prompts: dict[FileId, Prompt] = {}
        self.errors: dict[str, list[Error]] = {}
        self.seen: set[FileId] = set()

    def read(self, *, path: Path) -> None:
        """Read a prompt's file, as named on the command line."""
        try:
            file = identity(path=path)
            source = path.read_bytes()
        except OSError as failure:
            self.errors[str(path)] = [Error(line=None, message=failure.strerror)]
            return
        self.visit(file=file, path=path, source=source, stack=[])

    def visit(
        self, *, file: FileId, path: Path, source: bytes, stack: list[FileId]
    ) -> None:
        """Parse and validate a file, then read the files that it includes.

        The stack holds the files whose includes lead to this one.
        """
        self.seen.add(file)
        name = str(path)
        root, self.errors[name] = parse(source=source)
        if root is None:
            return
        prompt = Prompt(name=name, root=root, includes=[])
        self.prompts[file] = prompt
        for element in root.iterchildren("include"):
            target = self.include(element=element, file=file, path=path, stack=stack)
            if target in self.prompts:
                prompt.includes.append((element, target))

    def include(
        self, *, element: etree._Element, file: FileId, path: Path, stack: list[FileId]
    ) -> FileId | None:
        """Read the file that an include names, if it is not read already.

        Return the file's identity, or None if the file cannot be read or
        the include makes a cycle, which is an error in the file that holds
        the include.
        """
        given = element.get("from")
        target_path = path.parent / given
        try:
            target = identity(path=target_path)
            if target in [*stack, file]:
                message = f'<include> makes a cycle of includes, "{given}"'
                self.errors[str(path)].append(
                    Error(line=element.sourceline, message=message)
                )
                return None
            if target in self.seen:
                return target
            source = target_path.read_bytes()
        except OSError as failure:
            message = (
                "<include> names a file that cannot be read, "
                f'"{given}": {failure.strerror}'
            )
            self.errors[str(path)].append(
                Error(line=element.sourceline, message=message)
            )
            return None
        self.visit(file=target, path=target_path, source=source, stack=[*stack, file])
        return target


def closure(*, prompt: Prompt, prompts: dict[FileId, Prompt]) -> list[Prompt]:
    """Return a prompt and the prompts that it includes, directly or not."""
    reached = [prompt]
    pending = [prompt]
    while pending:
        for _, target in pending.pop().includes:
            if prompts[target] not in reached:
                reached.append(prompts[target])
                pending.append(prompts[target])
    return reached


def check(*, path: Path) -> dict[str, list[Error]]:
    """Return the errors in a prompt and the prompts that it includes, by file."""
    reader = Reader()
    reader.read(path=path)
    prompts = reader.prompts
    if any(reader.errors.values()):
        return reader.errors
    ordered = list(prompts.values())
    routines = {
        prompt.name: [
            routine
            for each in closure(prompt=prompt, prompts=prompts)
            for routine in each.root.iterchildren("routine")
        ]
        for prompt in ordered
    }
    visible = {
        name: {routine.get("name") for routine in found}
        for name, found in routines.items()
    }
    found = defaultdict(list)
    joints = (
        routine_errors(prompts=ordered),
        cycle_errors(prompts=ordered, visible=visible),
    )
    for joint in joints:
        for name, more in joint.items():
            found[name] += more
    for prompt in ordered:
        found[prompt.name] += [
            *same_name_errors(root=prompt.root),
            *text_errors(root=prompt.root),
            *main_parameter_errors(root=prompt.root),
            *unreachable_errors(root=prompt.root),
            *included_main_errors(prompt=prompt, prompts=prompts),
            *unknown_routine_errors(root=prompt.root, routines=routines[prompt.name]),
            *with_param_errors(root=prompt.root, routines=routines[prompt.name]),
        ]
    return {
        prompt.name: sorted(found[prompt.name], key=attrgetter("line"))
        for prompt in ordered
    }


def reported(*, name: str, error: Error) -> str:
    """Return the line that reports an error in a prompt's file."""
    if error.line is None:
        return f"{name}: {error.message}"
    return f"{name}:{error.line}: {error.message}"


def report(*, path: Path) -> list[str]:
    """Return the lines that report the errors in a prompt and its includes."""
    return [
        reported(name=name, error=error)
        for name, errors in check(path=path).items()
        for error in errors
    ]


def main(*, argv: Sequence[str] | None = None) -> int:
    """Check the prompts named on the command line, and return the exit status."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("files", nargs="+", type=Path, metavar="FILE")
    # Prompts that include one file report its errors once.
    found = list(
        dict.fromkeys(
            line for path in parser.parse_args(argv).files for line in report(path=path)
        )
    )
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
