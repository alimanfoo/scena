"""Run the checker or formatter on Scena prompts."""

from __future__ import annotations

import argparse
import os
import re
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
from scena_lang.paths import format_display_path

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

DIFF_PATH_ESCAPE = re.compile(rb'[\x00-\x1f\x7f"\\]')


class ExitStatus(IntEnum):
    """Command exit statuses."""

    SUCCESS = 0
    FINDINGS = 1
    FAILURE = 2


class FormatMode(Enum):
    """How the formatter reports a change in layout."""

    WRITE = auto()
    CHECK = auto()
    DIFF = auto()


def search_directory_for_prompts(
    *, directory: Path, failures: list[OSError]
) -> list[Path]:
    """Find prompt files in a directory, honouring Git's ignore rules."""
    git = which("git")
    git_listed_paths = (
        list_git_paths(git=git, directory=directory) if git is not None else None
    )
    paths: Iterable[Path]
    if git_listed_paths is None:
        paths = (
            root / name
            for root, _, names in directory.walk(on_error=failures.append)
            for name in names
        )
    else:
        paths = git_listed_paths
    return sorted(
        path for path in paths if path.name.endswith(".scena.xml") and path.is_file()
    )


def list_git_paths(*, git: str, directory: Path) -> list[Path] | None:
    """List tracked and unignored paths, or return None outside a worktree."""
    # Git may list tracked paths even when it cannot read the directory.
    with os.scandir(directory):
        files = subprocess.run(
            [git, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=directory,
            env={**os.environ, "LC_ALL": "C"},
            capture_output=True,
            check=False,
        )
    if files.returncode:
        reason = os.fsdecode(files.stderr).strip()
        if reason.startswith(
            (
                "fatal: not a git repository (or any",
                "fatal: this operation must be run in a work tree",
            )
        ):
            return None
        raise RuntimeError(f"git ls-files failed ({files.returncode}): {reason}")
    return [directory / os.fsdecode(name) for name in files.stdout.split(b"\0")[:-1]]


def collect_prompt_files(*, paths: list[Path]) -> tuple[list[Path], list[str]]:
    """Collect explicit files and search directories, retaining any path errors."""
    found: dict[Path, Path] = {}
    errors: dict[str, None] = {}
    for path in paths:
        failures: list[OSError] = []
        try:
            files = (
                search_directory_for_prompts(directory=path, failures=failures)
                if path.is_dir()
                else [path]
            )
            for file in files:
                found.setdefault(file.absolute(), file)
        except OSError as error:
            failures.append(error)
        for failure in failures:
            name = format_display_path(path=failure.filename or path)
            errors[f"{name}: {failure.strerror or failure}"] = None
    return list(found.values()), list(errors)


def render_check_diagnostic(*, name: str, error: check.CheckError) -> str:
    """Format a diagnostic with the file, known line and checker message."""
    name = format_display_path(path=name)
    if error.line is None:
        return f"{name}: {error.message}"
    return f"{name}:{error.line}: {error.message}"


def check_prompts(*, files: list[Path], errors: list[str]) -> ExitStatus:
    """Report each checker diagnostic once and return the exit status."""
    found: dict[str | check.ElementId, str] = {error: error for error in errors}
    for path in files:
        for name, file_errors in check.check_prompt(path=path).items():
            for error in file_errors:
                line = render_check_diagnostic(name=name, error=error)
                found.setdefault(error.subject or line, line)
    for line in found.values():
        print(line)
    return ExitStatus.FINDINGS if found else ExitStatus.SUCCESS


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


def format_file(*, path: Path, mode: FormatMode) -> ExitStatus:
    """Compute a file's layout and write or report a change."""
    original = path.read_bytes()
    formatted = format_prompt.format_prompt(source=original)
    if formatted == original:
        return ExitStatus.SUCCESS
    if mode is FormatMode.WRITE:
        format_prompt.replace_prompt(path=path, content=formatted)
        return ExitStatus.SUCCESS
    name = format_display_path(path=path)
    if mode is FormatMode.CHECK:
        print(f"Would reformat: {name}")
    else:
        show_diff(name=name, original=original, formatted=formatted)
    return ExitStatus.FINDINGS


def format_prompts(
    *, files: list[Path], errors: list[str], mode: FormatMode
) -> ExitStatus:
    """Format each resolved file once, including files found by directory search."""
    for message in errors:
        print(message, file=sys.stderr)
    status = ExitStatus.FAILURE if errors else ExitStatus.SUCCESS
    visited: set[Path] = set()
    for path in files:
        try:
            target = path.resolve(strict=True)
            if target in visited:
                continue
            visited.add(target)
            status = max(status, format_file(path=path, mode=mode))
        except (OSError, RuntimeError, ValueError, etree.XMLSyntaxError) as error:
            reason = error.strerror if isinstance(error, OSError) else str(error)
            print(
                f"{format_display_path(path=path)}: {reason or error}", file=sys.stderr
            )
            status = ExitStatus.FAILURE
    return status


def main(*, argv: Sequence[str] | None = None) -> ExitStatus:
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
        files, errors = collect_prompt_files(paths=paths)
        if not files and not errors:
            under = ", ".join(format_display_path(path=path) for path in paths)
            print(f"No prompts found under {under}", file=sys.stderr)
            return ExitStatus.SUCCESS
        if args.command == "check":
            return check_prompts(files=files, errors=errors)
        return format_prompts(files=files, errors=errors, mode=args.mode)
    except Exception as error:
        print(f"{parser.prog}: {error}", file=sys.stderr)
        return ExitStatus.FAILURE
