"""Check that the plugin's version, its marketplace entry and the changelog agree.

The plugin's entry in `.claude-plugin/marketplace.json` must name the tag
`v<version>`, where the version is the one that
`plugins/scena/.claude-plugin/plugin.json` sets, and the newest section of
`docs/changelog.md` must be headed by the version.
"""

import json
import re
import sys
from pathlib import Path

PLUGIN = Path("plugins/scena/.claude-plugin/plugin.json")
MARKETPLACE = Path(".claude-plugin/marketplace.json")
CHANGELOG = Path("docs/changelog.md")


def errors() -> list[str]:
    """Return how the marketplace entry and the changelog differ from the version."""
    version = json.loads(PLUGIN.read_text(encoding="utf-8"))["version"]
    plugins = json.loads(MARKETPLACE.read_text(encoding="utf-8"))["plugins"]
    ref = next(plugin for plugin in plugins if plugin["name"] == "scena")["source"].get(
        "ref"
    )
    heading = re.search(r"^## (\S+)", CHANGELOG.read_text(encoding="utf-8"), re.M)
    newest = heading.group(1) if heading else None
    found = []
    if ref != f"v{version}":
        found.append(f"the scena entry in {MARKETPLACE} names {ref}, not v{version}")
    if newest != version:
        found.append(f"the newest section of {CHANGELOG} is {newest}, not {version}")
    return [f"{PLUGIN} sets version {version}, but {error}" for error in found]


def main() -> int:
    """Report each disagreement, and fail if there is any."""
    found = errors()
    for error in found:
        print(error, file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
