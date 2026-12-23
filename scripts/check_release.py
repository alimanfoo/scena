"""Check that the plugin, changelog and package versions agree.

The newest section for a release in `docs/changelog.md` must be headed by
the version that `.claude-plugin/plugin.json` sets, and the Python
package in `pyproject.toml` must set the same version. The section for
unreleased changes, headed "Unreleased", is passed over.
"""

import json
import re
import sys
import tomllib
from pathlib import Path

PLUGIN = Path(".claude-plugin/plugin.json")
CHANGELOG = Path("docs/changelog.md")
PROJECT = Path("pyproject.toml")


def find_version_disagreements() -> list[str]:
    """Return each disagreement with the plugin version."""
    version = json.loads(PLUGIN.read_text(encoding="utf-8"))["version"]
    heading = re.search(
        r"^## (?!Unreleased$)(\S+)", CHANGELOG.read_text(encoding="utf-8"), re.M
    )
    newest = heading.group(1) if heading else None
    package_version = tomllib.loads(PROJECT.read_text(encoding="utf-8"))["project"][
        "version"
    ]
    found = []
    if newest != version:
        found.append(f"the newest release in {CHANGELOG} is {newest}, not {version}")
    if package_version != version:
        found.append(f"{PROJECT} sets version {package_version}, not {version}")
    return [f"{PLUGIN} sets version {version}, but {error}" for error in found]


def main() -> int:
    """Report each disagreement, and fail if there is any."""
    found = find_version_disagreements()
    for error in found:
        print(error, file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
