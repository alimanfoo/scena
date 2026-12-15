"""Check that the checker and its tests use the same lxml pin."""

import re
import sys
import tomllib
from pathlib import Path

CHECKER = Path("plugins/scena/skills/author/scripts/check.py")
PROJECT = Path("pyproject.toml")


def lxml_pin(*, dependencies: list[str]) -> str:
    """Return the lxml dependency from a list of requirements."""
    return next(
        dependency for dependency in dependencies if dependency.startswith("lxml==")
    )


def main() -> int:
    """Report a disagreement between the pins."""
    script = CHECKER.read_text(encoding="utf-8")
    metadata = re.search(r"(?m)^# /// script\n(.*?)^# ///$", script, re.S)
    if metadata is None:
        print(f"{CHECKER} has no inline script metadata", file=sys.stderr)
        return 1
    inline = re.sub(r"(?m)^# ?", "", metadata.group(1))
    checker_pin = lxml_pin(dependencies=tomllib.loads(inline)["dependencies"])
    project = tomllib.loads(PROJECT.read_text(encoding="utf-8"))
    project_pin = lxml_pin(dependencies=project["dependency-groups"]["dev"])
    if checker_pin != project_pin:
        print(
            f"{CHECKER} pins {checker_pin}, but {PROJECT} pins {project_pin}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
