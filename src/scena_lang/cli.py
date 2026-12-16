"""Run the checker or formatter on the named Scena prompts."""

import argparse
import sys

from scena_lang import check, format_prompt


def main() -> int:
    """Dispatch the subcommand with its original arguments."""
    commands = {"check": check.main, "format": format_prompt.main}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=commands)
    command = parser.parse_args(sys.argv[1:2]).command
    return commands[command](argv=sys.argv[2:], prog=f"{parser.prog} {command}")
