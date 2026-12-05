"""The scena command."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from scena.checker import check

CHECK_DESCRIPTION = """\
Check each prompt, and report each error as FILE:LINE: MESSAGE, or as
FILE: MESSAGE when the file cannot be read. A prompt is parsed as XML,
then validated against the schema, then checked against the rules of the
specification that the schema cannot express. Exit with status 1 if any
prompt has an error, and 0 if none has.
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


def report(*, path: Path) -> list[str]:
    """Return the lines that report the errors in a prompt's file."""
    try:
        source = path.read_bytes()
    except OSError as error:
        return [f"{path}: {error.strerror}"]
    return [f"{path}:{error.line}: {error.message}" for error in check(source=source)]


def main(*, argv: Sequence[str] | None = None) -> int:
    """Run the command, and return its exit status."""
    args = parse_args(argv=argv)
    found = [line for path in args.files for line in report(path=path)]
    for line in found:
        print(line)
    return 1 if found else 0
