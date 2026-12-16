"""Run the checker or formatter on Scena prompts."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from difflib import diff_bytes, unified_diff
from enum import Enum, IntEnum, auto
from fnmatch import fnmatchcase
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
from shutil import which
from typing import TYPE_CHECKING

from lxml import etree

from scena_lang import check, format_prompt

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

PROMPT_GLOB = "*.scena.xml"
DIFF_PATH_ESCAPE = re.compile(rb'[\x00-\x1f\x7f"\\]')


class Status(IntEnum):
    """Command exit statuses."""

    SUCCESS = 0
    FINDINGS = 1
    FAILURE = 2


class FormatMode(Enum):
    """How the formatter reports a change in layout."""

    WRITE = auto()
    CHECK = auto()
    DIFF = auto()


def display_path(*, path: str | Path) -> str:
    """Show a normalised path relative to the working directory when possible."""
    try:
        return os.path.relpath(path)
    except ValueError:
        # On Windows a path on another drive cannot be made relative.
        return os.path.normpath(path)


def directory_prompts(*, directory: Path, failures: list[OSError]) -> list[Path]:
    """Find prompt files in a directory, honouring Git's ignore rules."""
    git = which("git")
    paths: Iterable[Path]
    if git is not None and in_worktree(git=git, directory=directory):
        # Git may list tracked paths even when it cannot read the directory.
        with os.scandir(directory):
            paths = git_paths(git=git, directory=directory)
    else:
        paths = (
            root / name
            for root, _, names in directory.walk(on_error=failures.append)
            for name in names
        )
    return sorted(
        path for path in paths if fnmatchcase(path.name, PROMPT_GLOB) and path.is_file()
    )


def in_worktree(*, git: str, directory: Path) -> bool:
    """Ask Git whether a directory is inside a worktree."""
    worktree = subprocess.run(
        [git, "rev-parse", "--is-inside-work-tree"],
        cwd=directory,
        env={**os.environ, "LC_ALL": "C"},
        capture_output=True,
        check=False,
    )
    if worktree.returncode:
        reason = os.fsdecode(worktree.stderr).strip()
        if not reason.startswith("fatal: not a git repository"):
            raise RuntimeError(reason or f"git rev-parse exited {worktree.returncode}")
    return worktree.stdout.strip() == b"true"


def git_paths(*, git: str, directory: Path) -> list[Path]:
    """List tracked and unignored paths relative to a Git directory."""
    files = subprocess.run(
        [git, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=directory,
        stdout=subprocess.PIPE,
        check=True,
    )
    return [directory / os.fsdecode(name) for name in files.stdout.split(b"\0")[:-1]]


def prompts(*, paths: list[Path]) -> tuple[list[Path], list[str]]:
    """Expand directories and collect path diagnostics without stopping the scan."""
    found: dict[Path, Path] = {}
    errors: dict[str, None] = {}
    for path in paths:
        failures: list[OSError] = []
        try:
            files = (
                directory_prompts(directory=path, failures=failures)
                if path.is_dir()
                else [path]
            )
            for file in files:
                found.setdefault(file.absolute(), file)
        except OSError as error:
            failures.append(error)
        for failure in failures:
            name = display_path(path=failure.filename or path)
            errors[f"{name}: {failure.strerror or failure}"] = None
    return list(found.values()), list(errors)


def diagnostic(*, name: str, error: check.Error) -> str:
    """Render a checker error with its file and, when known, its line."""
    name = display_path(path=name)
    if error.line is None:
        return f"{name}: {error.message}"
    return f"{name}:{error.line}: {error.message}"


def check_prompts(*, files: list[Path]) -> Status:
    """Report each checker diagnostic once and return the exit status."""
    found = dict.fromkeys(
        diagnostic(name=name, error=error)
        for path in files
        for name, errors in check.check(path=path).items()
        for error in errors
    )
    for line in found:
        print(line)
    return Status.FINDINGS if found else Status.SUCCESS


def show_diff(*, name: str, original: bytes, formatted: bytes) -> None:
    """Print a unified diff with the input's line endings intact."""
    label = os.fsencode(name)
    if DIFF_PATH_ESCAPE.search(label):
        escaped = DIFF_PATH_ESCAPE.sub(lambda char: b"\\%03o" % char[0][0], label)
        label = b'"' + escaped + b'"'
    for line in diff_bytes(
        unified_diff,
        BytesIO(original).readlines(),
        BytesIO(formatted).readlines(),
        fromfile=label,
        tofile=label,
    ):
        sys.stdout.buffer.write(line)
        if not line.endswith(b"\n"):
            sys.stdout.buffer.write(b"\n\\ No newline at end of file\n")


def format_file(*, path: Path, mode: FormatMode) -> Status:
    """Compute a file's layout and write or report a change."""
    original = path.read_bytes()
    formatted = format_prompt.format_prompt(source=original)
    if formatted == original:
        return Status.SUCCESS
    if mode is FormatMode.WRITE:
        format_prompt.replace_prompt(path=path, content=formatted)
        return Status.SUCCESS
    name = display_path(path=path)
    if mode is FormatMode.CHECK:
        print(f"Would reformat: {name}")
    else:
        show_diff(name=name, original=original, formatted=formatted)
    return Status.FINDINGS


def format_prompts(*, files: list[Path], mode: FormatMode) -> Status:
    """Process every named file and report formatting errors with their paths."""
    status = Status.SUCCESS
    for path in files:
        try:
            status = max(status, format_file(path=path, mode=mode))
        except (OSError, ValueError, etree.XMLSyntaxError) as error:
            reason = error.strerror if isinstance(error, OSError) else str(error)
            print(f"{display_path(path=path)}: {reason or error}", file=sys.stderr)
            status = Status.FAILURE
    return status


def run_command(
    *, args: argparse.Namespace, files: list[Path], errors: list[str]
) -> Status:
    """Run the selected tool and include any path diagnostics from discovery."""
    if args.command == "check":
        for message in errors:
            print(message)
        status = check_prompts(files=files)
        return max(status, Status.FINDINGS) if errors else status
    for message in errors:
        print(message, file=sys.stderr)
    status = format_prompts(files=files, mode=args.mode)
    return Status.FAILURE if errors else status


def main(*, argv: Sequence[str] | None = None) -> Status:
    """Parse arguments and run the requested subcommand."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", action="version", version=version("scena-lang"))
    subcommands = parser.add_subparsers(dest="command", required=True)
    checker = subcommands.add_parser("check", help="Check Scena prompts for errors.")
    formatter = subcommands.add_parser(
        "format", help="Format Scena prompts.", allow_abbrev=False
    )
    modes = formatter.add_mutually_exclusive_group()
    modes.add_argument(
        "--check",
        action="store_const",
        dest="mode",
        const=FormatMode.CHECK,
        help="Report files that would be reformatted.",
    )
    modes.add_argument(
        "--diff",
        action="store_const",
        dest="mode",
        const=FormatMode.DIFF,
        help="Show a unified diff of formatting changes.",
    )
    formatter.set_defaults(mode=FormatMode.WRITE)
    for subcommand in (checker, formatter):
        subcommand.add_argument("paths", type=Path, nargs="*", metavar="PATH")
    args = parser.parse_args(argv)
    paths = args.paths or [Path()]
    try:
        files, errors = prompts(paths=paths)
        if not files and not errors:
            under = ", ".join(display_path(path=path) for path in paths)
            print(f"No prompts found under {under}", file=sys.stderr)
            return Status.SUCCESS
        return run_command(args=args, files=files, errors=errors)
    except Exception as error:
        print(f"{parser.prog}: {error}", file=sys.stderr)
        return Status.FAILURE
