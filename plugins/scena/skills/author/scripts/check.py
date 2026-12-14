# /// script
# requires-python = ">=3.12"
# dependencies = ["lxml==6.2.1"]
# ///
"""Check each Scena prompt for errors.

Each error is reported as FILE:LINE: MESSAGE, or as FILE: MESSAGE for an
error with no known line, such as a file that cannot be read. The exit
status is 1 if any prompt has an error, and 0 if none has.

A prompt is checked with the prompts that it includes and the prompts
that its subagents run, and theirs, and each error is reported in the
file where it is, named by the path that leads to it from the prompt's,
through the includes and subagents. Each file is parsed as XML, then
validated against the schema, scena.rng, and its includes and subagents
are followed. Only if every file passes are they checked against the
requirements of the specification that the schema cannot express, since
those requirements concern the files together. The
requirement that a prompt has no document type declaration is applied
before the schema, since the entities that a declaration defines would
hide content from the schema.
"""

import argparse
import sys
from collections import defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import chain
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

    The name is the file's path as the checker reports it. The includes are
    each include element of the prompt with the identity of the file that
    it names, and the subagents each subagent element, for each file that
    is valid.
    """

    name: str
    root: etree._Element
    includes: list[tuple[etree._Element, FileId]]
    subagents: list[tuple[etree._Element, FileId]]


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
    with-params of a call or of a subagent.
    """
    errors = []
    for routine in root.iterchildren("routine"):
        errors += duplicate_errors(
            elements=list(routine.iterchildren("param")), what="Parameters"
        )
    for call in root.iter("call", "subagent"):
        errors += duplicate_errors(
            elements=list(call.iterchildren("with-param")), what="<with-param> elements"
        )
    return errors


def no_text_message(*, tag: str) -> str:
    """Return the error for an element that holds no text, by its tag.

    A with-param could have a select in place of text, so its error says so.
    """
    lacks = "has no select and holds" if tag == "with-param" else "holds"
    return f"<{tag}> {lacks} no text other than white space"


def text_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each element or select that holds only white space.

    The elements are those that hold text: context, rule, do, say, assert,
    test, item, and with-param when it has no select attribute. A select
    attribute holds text too.

    An element's text is its XPath string value, so a comment in it is not
    text. White space is as `str.isspace` defines it, which takes in the
    Unicode spaces as well as XML's four characters.
    """
    elements = [
        Error(
            line=element.sourceline,
            message=no_text_message(tag=element.tag),
        )
        for element in root.iter(
            "context",
            "rule",
            "do",
            "say",
            "assert",
            "test",
            "item",
            "with-param",
        )
        if element.get("select") is None and not element.xpath("string()").strip()
    ]
    selects = [
        Error(
            line=element.sourceline,
            message=f"<{element.tag}> has a select with no text other than white space",
        )
        for element in root.iter("items", "with-param")
        if element.get("select") is not None and not element.get("select").strip()
    ]
    return [*elements, *selects]


# The article that comes before each element that ends a sequence early.
ARTICLES = {"return": "a", "exit": "an"}


def unreachable_errors(*, root: etree._Element) -> list[Error]:
    """Return an error for each return or exit that an instruction follows.

    The error is at the first instruction after the return or the exit in
    the same sequence, since none of them is ever executed. Every element
    after it is an instruction, by the schema, except a catch element,
    which is not an instruction of the sequence that it follows.
    """
    errors = []
    for stop in root.iter("return", "exit"):
        following = next(
            (each for each in stop.itersiblings(etree.Element) if each.tag != "catch"),
            None,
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


def parameter_names(*, routine: etree._Element) -> list[str]:
    """Return the names of a routine's parameters."""
    return [param.get("name") for param in routine.iterchildren("param")]


def mismatch_errors(
    *, element: etree._Element, declared: list[str], routine: str
) -> list[Error]:
    """Return an error for each with-param and parameter that do not match.

    The element is a call or a subagent, and the declared names are the
    parameters of the routine that it runs, which the routine's description,
    such as `the routine "tick"`, names in each error. A with-param that
    names none of them is an error, as is a parameter that the element
    gives no value for.
    """
    given = [each.get("name") for each in element.iterchildren("with-param")]
    return [
        *(
            Error(
                line=each.sourceline,
                message=f"<with-param> names no parameter of {routine}, "
                f'"{each.get("name")}"',
            )
            for each in element.iterchildren("with-param")
            if each.get("name") not in declared
        ),
        *(
            Error(
                line=element.sourceline,
                message=f'<{element.tag}> gives no value for the parameter "{param}" '
                f"of {routine}",
            )
            for param in dict.fromkeys(declared)
            if param not in given
        ),
    ]


def with_param_errors(
    *, root: etree._Element, routines: list[etree._Element]
) -> list[Error]:
    """Return an error for each with-param of a call and parameter that do not match.

    The routines are those that the prompt's calls can name. A call has no
    such error if it names no routine, or a name that more than one routine
    has, since another error reports that.
    """
    params = defaultdict(list)
    for routine in routines:
        params[routine.get("name")].append(parameter_names(routine=routine))
    errors = []
    for call in root.iter("call"):
        name = call.get("routine")
        if len(params.get(name, [])) != 1:
            continue
        [declared] = params[name]
        errors += mismatch_errors(
            element=call, declared=declared, routine=f'the routine "{name}"'
        )
    return errors


def subagent_errors(*, prompt: Prompt, prompts: dict[FileId, Prompt]) -> list[Error]:
    """Return an error for each subagent that does not match the prompt it runs.

    A subagent that names a prompt with no routine named main is an error,
    as is each with-param and parameter of that routine that do not match.
    A subagent has no error of the second kind if the prompt has more than
    one routine named main, since another error reports that.
    """
    errors = []
    for element, file in prompt.subagents:
        given = element.get("from")
        mains = prompts[file].root.xpath("routine[@name='main']")
        if not mains:
            errors.append(
                Error(
                    line=element.sourceline,
                    message="<subagent> names a prompt with no routine named "
                    f'"main", "{given}"',
                )
            )
        elif len(mains) == 1:
            errors += mismatch_errors(
                element=element,
                declared=parameter_names(routine=mains[0]),
                routine=f'the routine "main" of "{given}"',
            )
    return errors


def subagent_cycle_errors(*, prompts: dict[FileId, Prompt]) -> dict[str, list[Error]]:
    """Return an error for each subagent that runs a prompt that leads back to it.

    A file leads to the files that it includes and to the prompts that its
    subagents run, and to those that they lead to. A subagent makes a cycle
    when the prompt that it runs leads to the file that holds it, so that
    the prompt reaches the subagent again, through its includes and
    subagents.
    """
    leads = {
        file: {target for _, target in [*prompt.includes, *prompt.subagents]}
        for file, prompt in prompts.items()
    }

    def reached(*, start: FileId) -> set[FileId]:
        found = {start}
        pending = [start]
        while pending:
            for target in leads[pending.pop()] - found:
                found.add(target)
                pending.append(target)
        return found

    errors = defaultdict(list)
    for file, prompt in prompts.items():
        for element, target in prompt.subagents:
            if file in reached(start=target):
                message = (
                    f'<subagent> makes a cycle of subagents, "{element.get("from")}"'
                )
                errors[prompt.name].append(
                    Error(line=element.sourceline, message=message)
                )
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
    rank = {name: index for index, name in enumerate(lines)}

    def callees(*, name: str) -> Iterator[str]:
        return iter(sorted(calls[name] & lines.keys(), key=rank.__getitem__))

    cycles = []
    # Each cycle is found once, from its first routine, by following calls
    # only to routines after that one. The search keeps its own stack, since
    # a valid prompt's chain of calls can be deeper than Python's, and holds
    # its path in a dict, which keeps the routines in order.
    for first in lines:
        path = dict.fromkeys([first])
        pending = [callees(name=first)]
        while pending:
            callee = next(pending[-1], None)
            if callee is None:
                pending.pop()
                path.popitem()
            elif callee == first:
                cycles.append(list(path))
            elif rank[callee] > rank[first] and callee not in path:
                path[callee] = None
                pending.append(callees(name=callee))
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
    """Reads a prompt's file, the files that it includes and those its subagents run.

    It reads each file by the path that leads to it, as an agent would, and
    names the file by that path. It keeps each file that is valid, by its
    identity, in the order in which an include or a subagent first reaches
    it, and the errors in each file that it reads, by its name. A file that
    more than one include or subagent names is read once. It keeps its own
    stack of the files that it is reading, since a valid prompt's chain of
    includes or subagents can be deeper than Python's.
    """

    def __init__(self) -> None:
        """Start with no file read."""
        self.prompts: dict[FileId, Prompt] = {}
        self.errors: dict[str, list[Error]] = {}
        self.seen: set[FileId] = set()
        # Each file being read: its prompt, its path, the file and the files
        # whose includes lead to it, and the includes and subagents that it
        # has still to follow.
        self.reading: list[
            tuple[Prompt, Path, list[FileId], Iterator[etree._Element]]
        ] = []

    def read(self, *, path: Path) -> None:
        """Read a prompt's file, as named on the command line."""
        try:
            file = identity(path=path)
            source = path.read_bytes()
        except OSError as failure:
            self.errors[str(path)] = [Error(line=None, message=failure.strerror)]
            return
        self.visit(file=file, path=path, source=source, stack=[])
        while self.reading:
            prompt, where, stack, elements = self.reading[-1]
            element = next(elements, None)
            if element is None:
                self.reading.pop()
                continue
            include = element.tag == "include"
            target = self.follow(
                element=element, path=where, stack=stack if include else None
            )
            if target in self.prompts:
                found = prompt.includes if include else prompt.subagents
                found.append((element, target))

    def visit(
        self, *, file: FileId, path: Path, source: bytes, stack: list[FileId]
    ) -> None:
        """Parse and validate a file, and start reading the files that it names.

        The stack holds the files whose includes lead to this one. The file's
        includes come first, then its subagents.
        """
        self.seen.add(file)
        name = str(path)
        root, self.errors[name] = parse(source=source)
        if root is None:
            return
        prompt = Prompt(name=name, root=root, includes=[], subagents=[])
        self.prompts[file] = prompt
        elements = chain(root.iterchildren("include"), root.iter("subagent"))
        self.reading.append((prompt, path, [*stack, file], elements))

    def follow(
        self, *, element: etree._Element, path: Path, stack: list[FileId] | None
    ) -> FileId | None:
        """Read the file that an include or a subagent names, if it is not read already.

        For an include, the stack holds its own file and the files whose
        includes lead to it. A subagent's prompt starts a stack of its own,
        so its stack is None. Return the file's identity, or None if the
        file cannot be read or the include makes a cycle, which is an error
        in the file that holds the element.
        """
        given = element.get("from")
        target_path = path.parent / given
        try:
            target = identity(path=target_path)
            if stack is not None and target in stack:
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
                f"<{element.tag}> names a file that cannot be read, "
                f'"{given}": {failure.strerror}'
            )
            self.errors[str(path)].append(
                Error(line=element.sourceline, message=message)
            )
            return None
        self.visit(file=target, path=target_path, source=source, stack=stack or [])
        return target


def closure(*, prompt: Prompt, prompts: dict[FileId, Prompt]) -> list[Prompt]:
    """Return a prompt and the prompts that it includes, directly or not."""
    reached = {prompt.name: prompt}
    pending = [prompt]
    while pending:
        for _, target in pending.pop().includes:
            included = prompts[target]
            if included.name not in reached:
                reached[included.name] = included
                pending.append(included)
    return list(reached.values())


def check(*, path: Path) -> dict[str, list[Error]]:
    """Return the errors in a prompt and the prompts that it reaches, by file.

    The prompts that it reaches are those that it includes and those that
    its subagents run, and theirs. The routines of a prompt and of the
    prompts that it includes are checked together, for each prompt that is
    run: the prompt itself and each that a subagent runs. A file that more
    than one of those prompts includes reports each error once.
    """
    reader = Reader()
    reader.read(path=path)
    prompts = reader.prompts
    if any(reader.errors.values()):
        return reader.errors
    ordered = list(prompts.values())
    run = {target for prompt in ordered for _, target in prompt.subagents}
    # Each unit's files are in the order in which they were read, so that an
    # error in files that two units share is reported alike in each.
    units = [
        sorted(closure(prompt=prompt, prompts=prompts), key=ordered.index)
        for file, prompt in prompts.items()
        if prompt is ordered[0] or file in run
    ]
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
    joints = [
        *(routine_errors(prompts=unit) for unit in units),
        *(cycle_errors(prompts=unit, visible=visible) for unit in units),
        subagent_cycle_errors(prompts=prompts),
    ]
    for joint in joints:
        for name, more in joint.items():
            found[name] += more
    for prompt in ordered:
        found[prompt.name] += [
            *same_name_errors(root=prompt.root),
            *text_errors(root=prompt.root),
            *unreachable_errors(root=prompt.root),
            *included_main_errors(prompt=prompt, prompts=prompts),
            *unknown_routine_errors(root=prompt.root, routines=routines[prompt.name]),
            *with_param_errors(root=prompt.root, routines=routines[prompt.name]),
            *subagent_errors(prompt=prompt, prompts=prompts),
        ]
    return {
        prompt.name: sorted(dict.fromkeys(found[prompt.name]), key=attrgetter("line"))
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
