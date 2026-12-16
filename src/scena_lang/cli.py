"""Run the checker or formatter on the named Scena prompts."""

from __future__ import annotations

import argparse
import sys
from importlib.metadata import version
from pathlib import Path
from typing import TYPE_CHECKING

from lxml import etree

from scena_lang import check, format_prompt

if TYPE_CHECKING:
    from collections.abc import Sequence


def check_prompts(*, files: list[Path]) -> int:
    """Report each checker diagnostic once and return the exit status."""
    found = dict.fromkeys(line for path in files for line in check.report(path=path))
    for line in found:
        print(line)
    return 1 if found else 0


def format_prompts(*, files: list[Path]) -> int:
    """Format each named file and report errors with its path."""
    status = 0
    for path in files:
        try:
            original = path.read_bytes()
            formatted = format_prompt.format_prompt(source=original)
            if formatted != original:
                format_prompt.replace_prompt(path=path, content=formatted)
        except (OSError, ValueError, LookupError, etree.XMLSyntaxError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            status = 1
    return status


def main(*, argv: Sequence[str] | None = None) -> int:
    """Parse arguments and run the requested subcommand."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", action="version", version=version("scena-lang"))
    subcommands = parser.add_subparsers(dest="command", required=True)
    checker = subcommands.add_parser("check", help="Check Scena prompts for errors.")
    formatter = subcommands.add_parser("format", help="Format Scena prompts in place.")
    for subcommand in (checker, formatter):
        subcommand.add_argument("files", type=Path, nargs="+", metavar="FILE")
    args = parser.parse_args(argv)
    commands = {"check": check_prompts, "format": format_prompts}
    return commands[args.command](files=args.files)
