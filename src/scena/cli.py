"""The scena command."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from scena.checker import Error, check

CHECK_DESCRIPTION = """\
Check each prompt, and report each error as FILE:LINE: MESSAGE, or as
FILE: MESSAGE for an error with no known line, such as a file that cannot
be read. A prompt is parsed as XML, then validated against the schema,
then checked against the rules of the specification that the schema
cannot express. Exit with status 1 if any prompt has an error, and 0 if
none has.
"""


def parse_args(*, argv: Sequence[str] | None) -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(prog="scena")
    commands = parser.add_subparsers(dest="command", required=True)
    check_parser = commands.add_parser(
        "check",
        help="check prompts for errors",
        description=CHECK_DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    check_parser.add_argument("files", nargs="+", type=Path, metavar="FILE")
    return parser.parse_args(argv)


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
    """Run the command, and return its exit status."""
    args = parse_args(argv=argv)
    found = [line for path in args.files for line in report(path=path)]
    for line in found:
        print(line)
    return 1 if found else 0
