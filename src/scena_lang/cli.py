"""Run the checker or formatter on Scena prompts."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from difflib import diff_bytes, unified_diff
from enum import Enum, IntEnum, auto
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


def directory_prompts(*, directory: Path) -> list[Path]:
    """Find prompt files in a directory, honouring Git's ignore rules."""
    git = which("git")
    paths: Iterable[Path]
    if git is not None and in_worktree(git=git, directory=directory):
        paths = git_prompts(git=git, directory=directory)
    else:
        paths = directory.rglob(PROMPT_GLOB)
    return sorted(path for path in paths if path.is_file())


def in_worktree(*, git: str, directory: Path) -> bool:
    """Ask Git whether a directory is inside a worktree."""
    worktree = subprocess.run(
        [git, "rev-parse", "--is-inside-work-tree"],
        cwd=directory,
        capture_output=True,
        check=False,
    )
    return worktree.stdout.strip() == b"true"


def git_prompts(*, git: str, directory: Path) -> list[Path]:
    """List tracked and unignored prompt paths relative to a Git directory."""
    files = subprocess.run(
        [
            git,
            "ls-files",
            "-z",
            "--cached",
            "--others",
            "--exclude-standard",
            "--",
            PROMPT_GLOB,
        ],
        cwd=directory,
        stdout=subprocess.PIPE,
        check=True,
    )
    return [directory / os.fsdecode(name) for name in files.stdout.split(b"\0")[:-1]]


def prompts(*, paths: list[Path]) -> list[Path]:
    """Expand directories, preserving explicitly named paths and argument order."""
    return list(
        dict.fromkeys(
            file
            for path in paths
            for file in (directory_prompts(directory=path) if path.is_dir() else [path])
        )
    )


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
        files = prompts(paths=paths)
        if not files:
            under = ", ".join(display_path(path=path) for path in paths)
            print(f"No prompts found under {under}", file=sys.stderr)
            return Status.SUCCESS
        if args.command == "check":
            return check_prompts(files=files)
        return format_prompts(files=files, mode=args.mode)
    except Exception as error:
        print(f"{parser.prog}: {error}", file=sys.stderr)
        return Status.FAILURE
