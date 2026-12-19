"""Check each Scena prompt for errors.

A prompt is checked with the prompts that it includes and the prompts
that its subagents run, and theirs. Each file is parsed as XML, then
validated against the schema, scena.rng, and its includes and subagents
are followed. Only if every file passes are they checked against the
requirements of the specification that the schema cannot express, since
those requirements concern the files together. The
requirement that a prompt has no document type declaration is applied
before the schema, since the entities that a declaration defines would
hide content from the schema.
"""

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import chain
from operator import attrgetter
from pathlib import Path
from stat import S_ISREG

from lxml import etree

from scena_lang import prompt_xml
from scena_lang.paths import format_display_path

# A file's device and inode.
type FileId = tuple[int, int]
type ElementId = tuple[FileId, int]

SCHEMA = etree.RelaxNG(file=str(Path(__file__).with_name("scena.rng")))


@dataclass(frozen=True)
class CheckError:
    """An error in a prompt, and the line of its file where it is.

    The line is None for an error with no known line. A subject identifies
    an offending element that can be reported at more than one launch site.
    """

    line: int | None
    message: str
    subject: ElementId | None = None


def read_logged_errors(*, log: etree._ListErrorLog) -> list[CheckError]:
    """Return the errors in an lxml error log."""
    return [CheckError(line=entry.line, message=entry.message) for entry in log]


def format_prose_list(*, items: list[str]) -> str:
    """Return two or more items as a list in prose, such as "3, 7 and 11"."""
    return f"{', '.join(items[:-1])} and {items[-1]}"


def find_duplicate_names(
    *, elements: list[etree._Element], what: str
) -> list[CheckError]:
    """Return an error for each name that more than one of the elements has.

    What the elements are, such as "Routines", opens each error's message.
    """
    lines = defaultdict(list)
    for element in elements:
        lines[element.attrib["name"]].append(element.sourceline)
    return [
        CheckError(
            line=found[0],
            message=f"{what} at lines {format_prose_list(items=list(map(str, found)))} "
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


def find_duplicate_routines(*, prompts: list[Prompt]) -> dict[str, list[CheckError]]:
    """Return an error for each name that more than one routine has.

    The routines are those of all the prompts. Routines in one file are
    reported by their lines, and routines in more than one by their files
    and lines.
    """
    found = defaultdict(list)
    for prompt in prompts:
        for routine in prompt.root.iterchildren("routine"):
            found[routine.attrib["name"]].append((prompt.name, routine.sourceline))
    errors = defaultdict(list)
    for name, places in found.items():
        if len(places) < 2:
            continue
        if len({where for where, _ in places}) == 1:
            at = format_prose_list(items=[str(line) for _, line in places])
            message = f'Routines at lines {at} have the same name, "{name}"'
        else:
            at = format_prose_list(items=[f"{where}:{line}" for where, line in places])
            message = f'Routines at {at} have the same name, "{name}"'
        errors[places[0][0]].append(CheckError(line=places[0][1], message=message))
    return errors


def find_duplicate_parameter_names(*, root: etree._Element) -> list[CheckError]:
    """Return an error for each name that more than one element has, where it must not.

    No two parameters of a routine have the same name, nor do two
    with-params of a call or of a subagent.
    """
    errors = []
    for routine in root.iterchildren("routine"):
        errors += find_duplicate_names(
            elements=list(routine.iterchildren("param")), what="Parameters"
        )
    for call in root.iter("call", "subagent"):
        errors += find_duplicate_names(
            elements=list(call.iterchildren("with-param")), what="<with-param> elements"
        )
    return errors


def find_missing_text(*, root: etree._Element) -> list[CheckError]:
    """Report elements and select attributes that lack required text.

    An element's text is its XPath string value, so a comment in it is not
    text. White space is as `str.isspace` defines it, which takes in the
    Unicode spaces as well as XML's four characters.
    """
    elements = [
        CheckError(
            line=element.sourceline,
            message=f"<{element.tag}> holds no text other than white space",
        )
        for element in root.iter(
            "context",
            "rule",
            "do",
            "say",
            "think",
            "assert",
            "test",
            "until",
            "item",
            "with-param",
        )
        if "select" not in element.attrib
        and "from" not in element.attrib
        and not str(element.xpath("string()")).strip()
    ]
    selects = [
        CheckError(
            line=element.sourceline,
            message=f"<{element.tag}> has a select with no text other than white space",
        )
        for element in root.iterfind(".//*[@select]")
        if not element.attrib["select"].strip()
    ]
    return [*elements, *selects]


# The article that comes before each element that ends a sequence early.
ARTICLES = {"return": "a", "exit": "an"}


def find_unreachable_instructions(*, root: etree._Element) -> list[CheckError]:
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
                CheckError(
                    line=following.sourceline,
                    message=f"<{following.tag}> follows {ARTICLES[stop.tag]} "
                    f"<{stop.tag}> in the same sequence, so it is never executed",
                )
            )
    return errors


def find_included_main_routines(
    *, prompt: Prompt, prompts: dict[FileId, Prompt]
) -> list[CheckError]:
    """Return an error for each include of a prompt with a routine named main."""
    return [
        CheckError(
            line=element.sourceline,
            message='<include> names a prompt with a routine named "main", '
            f'"{element.attrib["from"]}"',
        )
        for element, file in prompt.includes
        if prompts[file].root.find("routine[@name='main']") is not None
    ]


def find_argument_mismatches(
    *, element: etree._Element, routine: etree._Element
) -> list[CheckError]:
    """Report unknown arguments and omitted parameters without defaults."""
    description = f'the routine "{routine.attrib["name"]}"'
    if element.tag == "subagent":
        description += f' of "{element.attrib["from"]}"'
    declared = {param.attrib["name"]: param for param in routine.iterchildren("param")}
    given = {each.attrib["name"] for each in element.iterchildren("with-param")}
    return [
        *(
            CheckError(
                line=each.sourceline,
                message=f"<with-param> names no parameter of {description}, "
                f'"{each.attrib["name"]}"',
            )
            for each in element.iterchildren("with-param")
            if each.attrib["name"] not in declared
        ),
        *(
            CheckError(
                line=element.sourceline,
                message=f'<{element.tag}> gives no value for the parameter "{name}" '
                f"of {description}",
            )
            for name, param in declared.items()
            if name not in given
            and "select" not in param.attrib
            and not str(param.xpath("string()")).strip()
        ),
    ]


def check_call_arguments(
    *, root: etree._Element, routines: list[etree._Element]
) -> list[CheckError]:
    """Return an error for each with-param of a call and parameter that do not match.

    The routines are those that the prompt's calls can name. A call has no
    such error if it names no routine, or a name that more than one routine
    has, since another error reports that.
    """
    routines_by_name = defaultdict(list)
    for routine in routines:
        routines_by_name[routine.attrib["name"]].append(routine)
    errors = []
    for call in root.iter("call"):
        name = call.attrib["routine"]
        if len(routines_by_name.get(name, [])) != 1:
            continue
        [routine] = routines_by_name[name]
        errors += find_argument_mismatches(element=call, routine=routine)
    return errors


def check_subagent_entry_points(
    *, prompt: Prompt, prompts: dict[FileId, Prompt]
) -> list[CheckError]:
    """Return an error for each subagent that does not match the prompt it runs.

    A subagent that names a prompt with no routine named main is an error,
    as is each with-param and parameter of that routine that do not match.
    A subagent has no error of the second kind if the prompt has more than
    one routine named main, since another error reports that.
    """
    errors = []
    for element, file in prompt.subagents:
        mains = prompts[file].root.findall("routine[@name='main']")
        if not mains:
            given = element.attrib["from"]
            errors.append(
                CheckError(
                    line=element.sourceline,
                    message="<subagent> names a prompt with no routine named "
                    f'"main", "{given}"',
                )
            )
        elif len(mains) == 1:
            errors += find_argument_mismatches(element=element, routine=mains[0])
    return errors


def find_subagent_cycles(
    *, prompts: dict[FileId, Prompt]
) -> dict[str, list[CheckError]]:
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

    def find_reachable_files(*, start: FileId) -> set[FileId]:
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
            if file in find_reachable_files(start=target):
                message = (
                    f'<subagent> makes a cycle of subagents, "{element.attrib["from"]}"'
                )
                errors[prompt.name].append(
                    CheckError(line=element.sourceline, message=message)
                )
    return errors


def find_interactive_subagent_elements(
    *, prompts: dict[FileId, Prompt]
) -> dict[str, list[CheckError]]:
    """Report each interactive element at a launch whose prompt includes it.

    Every launch is considered, including those within a subagent's prompt.
    A shared file is reported at the first launch that reaches it through
    includes, or names it directly.
    """
    launches: dict[FileId, tuple[str, int | None]] = {}
    for caller in prompts.values():
        for launch, target in caller.subagents:
            if target not in launches:
                for file in collect_prompt_with_includes(file=target, prompts=prompts):
                    launches.setdefault(file, (caller.name, launch.sourceline))

    errors = defaultdict(list)
    for file, (caller_name, line) in launches.items():
        prompt = prompts[file]
        elements = prompt.root.iter("yield", "converse", "whenever", "callback")
        for index, element in enumerate(elements):
            location = f"{format_display_path(path=prompt.name)}:{element.sourceline}"
            errors[caller_name].append(
                CheckError(
                    line=line,
                    message="<subagent> runs a prompt that waits for later input: "
                    f"<{element.tag}> at {location}",
                    subject=(file, index),
                )
            )
    return errors


def find_unknown_routine_calls(
    *, root: etree._Element, routines: list[etree._Element]
) -> list[CheckError]:
    """Return an error for each call that names none of the routines.

    The routines are those that the prompt's calls can name.
    """
    names = {routine.attrib["name"] for routine in routines}
    return [
        CheckError(
            line=call.sourceline,
            message="<call> names no routine of its file or of the files that it "
            f'includes, "{call.attrib["routine"]}"',
        )
        for call in root.iter("call")
        if call.attrib["routine"] not in names
    ]


def build_call_graph(
    *, prompts: list[Prompt], visible: dict[str, set[str]]
) -> tuple[dict[str, tuple[str, int | None]], dict[str, set[str]]]:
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
            name = routine.attrib["name"]
            lines.setdefault(name, (prompt.name, routine.sourceline))
            calls[name] |= {
                call.attrib["routine"]
                for call in routine.iter("call")
                if call.attrib["routine"] in visible[prompt.name]
            }
    return lines, calls


def find_routine_cycles(
    *, prompts: list[Prompt], visible: dict[str, set[str]]
) -> dict[str, list[CheckError]]:
    """Return an error for each cycle of routines that call one another.

    The routines are those of all the prompts. Routines are known by name,
    so routines with the same name are taken together. A cycle lists its
    routines in the order in which they call one another, from the first in
    the prompts, and its error is at that routine's line in its file. A
    routine that calls itself is a cycle of one.
    """
    lines, calls = build_call_graph(prompts=prompts, visible=visible)
    rank = {name: index for index, name in enumerate(lines)}

    def iter_callees(*, name: str) -> Iterator[str]:
        return iter(sorted(calls[name] & lines.keys(), key=rank.__getitem__))

    cycles = []
    # Each cycle is found once, from its first routine, by following calls
    # only to routines after that one. The search keeps its own stack, since
    # a valid prompt's chain of calls can be deeper than Python's, and holds
    # its path in a dict, which keeps the routines in order.
    for first in lines:
        path = dict.fromkeys([first])
        pending = [iter_callees(name=first)]
        while pending:
            callee = next(pending[-1], None)
            if callee is None:
                pending.pop()
                path.popitem()
            elif callee == first:
                cycles.append(list(path))
            elif rank[callee] > rank[first] and callee not in path:
                path[callee] = None
                pending.append(iter_callees(name=callee))
    errors = defaultdict(list)
    for cycle in cycles:
        names = [f'"{name}"' for name in cycle]
        message = (
            f"Routine {names[0]} calls itself"
            if len(cycle) == 1
            else f"Routines {format_prose_list(items=names)} "
            "call one another in a cycle"
        )
        where, line = lines[cycle[0]]
        errors[where].append(CheckError(line=line, message=message))
    return errors


def parse_and_validate_prompt(
    *, source: bytes
) -> tuple[etree._Element | None, list[CheckError]]:
    """Return a prompt's root element, given the contents of its file, and its errors.

    The root is None if the file cannot be parsed as Scena XML or does not
    match the schema.
    """
    parser = prompt_xml.create_prompt_xml_parser()
    try:
        root, _ = prompt_xml.parse_prompt_xml(source=source, xml_parser=parser)
    except etree.XMLSyntaxError as error:
        # lxml can raise the error with nothing in the parser's log, and even
        # with no message, and with the line 0 when it knows no line.
        return None, read_logged_errors(log=parser.error_log.filter_from_errors()) or [
            CheckError(
                line=error.lineno or None,
                message=error.msg or "Prompt is not well-formed XML",
            )
        ]
    except ValueError as error:
        return None, [CheckError(line=None, message=str(error))]
    if not SCHEMA.validate(root):
        # As with the parser, nothing in lxml ensures that the log holds an
        # error.
        return None, read_logged_errors(log=SCHEMA.error_log) or [
            CheckError(line=root.sourceline, message="Prompt does not match the schema")
        ]
    return root, []


def get_file_id(*, path: Path) -> FileId:
    """Return a file's device and inode, which identify it however it is named."""
    status = path.stat()
    return status.st_dev, status.st_ino


def describe_unreadable_reference(
    *, element: etree._Element, reason: str | None
) -> CheckError:
    """Report a read failure where the file is named."""
    given = element.attrib["from"]
    return CheckError(
        line=element.sourceline,
        message=(
            f'<{element.tag}> names a file that cannot be read, "{given}": {reason}'
        ),
    )


def iter_scoped_text_files(
    *, root: etree._Element, path: Path
) -> Iterator[tuple[etree._Element, Path]]:
    """Yield the scoped elements with file-backed text and the paths they name."""
    for element in root.iter("context", "rule"):
        if "from" in element.attrib:
            yield element, path.parent / element.attrib["from"]


def check_scoped_text_file(
    *, element: etree._Element, target: Path
) -> list[CheckError]:
    """Check the text file that a context or a rule names."""
    given = element.attrib["from"]
    try:
        if not S_ISREG(target.stat().st_mode):
            return [
                describe_unreadable_reference(
                    element=element, reason="Not a regular file"
                )
            ]
        text = target.read_text(encoding="utf-8")
    except OSError as failure:
        return [describe_unreadable_reference(element=element, reason=failure.strerror)]
    except UnicodeDecodeError:
        message = f'<{element.tag}> names a file that is not UTF-8, "{given}"'
    else:
        if text.strip():
            return []
        message = (
            f"<{element.tag}> names a file that holds no text other than "
            f'white space, "{given}"'
        )
    return [CheckError(line=element.sourceline, message=message)]


class PromptReader:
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
        self.errors: dict[str, list[CheckError]] = {}
        self.seen: set[FileId] = set()
        # Each file being read: its prompt, its path, the file and the files
        # whose includes lead to it, and the includes and subagents that it
        # has still to follow.
        self.reading: list[
            tuple[Prompt, Path, list[FileId], Iterator[etree._Element]]
        ] = []

    def read(self, *, path: Path) -> None:
        """Read the starting prompt file and follow its prompt references."""
        try:
            file = get_file_id(path=path)
            source = path.read_bytes()
        except OSError as failure:
            self.errors[str(path)] = [
                CheckError(line=None, message=str(failure.strerror))
            ]
            return
        self.visit(file=file, path=path, source=source, stack=[])
        while self.reading:
            prompt, where, stack, elements = self.reading[-1]
            element = next(elements, None)
            if element is None:
                self.reading.pop()
                continue
            is_include = element.tag == "include"
            target = self.follow(
                element=element, path=where, stack=stack if is_include else None
            )
            if target in self.prompts:
                found = prompt.includes if is_include else prompt.subagents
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
        root, self.errors[name] = parse_and_validate_prompt(source=source)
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
        given = element.attrib["from"]
        target_path = path.parent / given
        try:
            target = get_file_id(path=target_path)
            if stack is not None and target in stack:
                message = f'<include> makes a cycle of includes, "{given}"'
                self.errors[str(path)].append(
                    CheckError(line=element.sourceline, message=message)
                )
                return None
            if target in self.seen:
                return target
            source = target_path.read_bytes()
        except OSError as failure:
            self.errors[str(path)].append(
                describe_unreadable_reference(element=element, reason=failure.strerror)
            )
            return None
        self.visit(file=target, path=target_path, source=source, stack=stack or [])
        return target


def collect_prompt_with_includes(
    *, file: FileId, prompts: dict[FileId, Prompt]
) -> dict[FileId, Prompt]:
    """Return a prompt and the prompts that it includes, directly or not."""
    reached = {file: prompts[file]}
    pending = [prompts[file]]
    while pending:
        for _, target in pending.pop().includes:
            if target not in reached:
                reached[target] = prompts[target]
                pending.append(prompts[target])
    return reached


def check_prompt(*, path: Path) -> dict[str, list[CheckError]]:
    """Return the errors in a prompt and the prompts that it reaches, by file.

    The prompts that it reaches are those that it includes and those that
    its subagents run, and theirs. The routines of a prompt and of the
    prompts that it includes are checked together, for each prompt that is
    run: the prompt itself and each that a subagent runs.
    """
    reader = PromptReader()
    reader.read(path=path)
    prompts = reader.prompts
    found = reader.errors
    has_prompt_read_errors = any(found.values())
    for prompt in prompts.values():
        errors = found[prompt.name]
        errors.extend(
            error
            for element, target in iter_scoped_text_files(
                root=prompt.root, path=Path(prompt.name)
            )
            for error in check_scoped_text_file(element=element, target=target)
        )
        if has_prompt_read_errors:
            errors.sort(key=attrgetter("line"))
    if has_prompt_read_errors:
        return found
    ordered = list(prompts.values())
    run = {target for prompt in ordered for _, target in prompt.subagents}
    # Each unit's files are in the order in which they were read, so that an
    # error in files that two units share is reported alike in each.
    units = [
        sorted(
            collect_prompt_with_includes(file=file, prompts=prompts).values(),
            key=ordered.index,
        )
        for file, prompt in prompts.items()
        if prompt is ordered[0] or file in run
    ]
    routines = {
        prompt.name: [
            routine
            for each in collect_prompt_with_includes(
                file=file, prompts=prompts
            ).values()
            for routine in each.root.iterchildren("routine")
        ]
        for file, prompt in prompts.items()
    }
    visible = {
        name: {routine.attrib["name"] for routine in found}
        for name, found in routines.items()
    }
    joints = [
        *(find_duplicate_routines(prompts=unit) for unit in units),
        *(find_routine_cycles(prompts=unit, visible=visible) for unit in units),
        find_subagent_cycles(prompts=prompts),
        find_interactive_subagent_elements(prompts=prompts),
    ]
    for joint in joints:
        for name, more in joint.items():
            found[name] += more
    for prompt in ordered:
        found[prompt.name] += [
            *find_duplicate_parameter_names(root=prompt.root),
            *find_missing_text(root=prompt.root),
            *find_unreachable_instructions(root=prompt.root),
            *find_included_main_routines(prompt=prompt, prompts=prompts),
            *find_unknown_routine_calls(
                root=prompt.root, routines=routines[prompt.name]
            ),
            *check_call_arguments(root=prompt.root, routines=routines[prompt.name]),
            *check_subagent_entry_points(prompt=prompt, prompts=prompts),
        ]
    return {
        prompt.name: sorted(dict.fromkeys(found[prompt.name]), key=attrgetter("line"))
        for prompt in ordered
    }
