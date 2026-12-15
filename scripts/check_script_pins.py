"""Check plugin scripts' inline dependency pins against the dev group."""

import re
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path

PLUGIN = Path("plugins/scena")
PROJECT = Path("pyproject.toml")
METADATA = re.compile(r"(?ms)^# /// script\n(.*?)^# ///$")


def errors(*, dev: list[str]) -> Iterator[str]:
    """Report inline requirements without matching dev dependency pins."""
    for script in sorted(PLUGIN.glob("skills/*/scripts/*.py")):
        metadata = METADATA.search(script.read_text(encoding="utf-8"))
        if metadata is None:
            yield f"{script}: missing inline script metadata"
            continue
        inline = re.sub(r"(?m)^# ?", "", metadata[1])
        dependencies = tomllib.loads(inline).get("dependencies", [])
        if not dependencies:
            yield f"{script}: missing inline dependency pins"
        for pin in dependencies:
            if "==" not in pin or pin not in dev:
                yield f"{script}: {pin} needs an identical pin in {PROJECT}'s dev group"


def main() -> int:
    """Print pin disagreements and return a failing status if any exist."""
    project = tomllib.loads(PROJECT.read_text(encoding="utf-8"))
    disagreements = list(errors(dev=project["dependency-groups"]["dev"]))
    for disagreement in disagreements:
        print(disagreement, file=sys.stderr)
    return int(bool(disagreements))


if __name__ == "__main__":
    sys.exit(main())
