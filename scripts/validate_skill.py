"""Validate the front matter of each SKILL.md named on the command line.

A skill follows the Agent Skills specification (https://agentskills.io),
which Claude Code and Codex share, and may also use the fields that Claude
Code documents (https://code.claude.com/docs/en/skills).
"""

import re
import sys
from pathlib import Path

import yaml

SPECIFICATION_FIELDS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
CLAUDE_CODE_FIELDS = {
    "when_to_use",
    "argument-hint",
    "arguments",
    "disable-model-invocation",
    "user-invocable",
    "disallowed-tools",
    "model",
    "effort",
    "context",
    "agent",
    "background",
    "hooks",
    "paths",
    "shell",
}
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def errors(path: Path) -> list[str]:
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(), re.DOTALL)
    if not match:
        return ["no front matter"]
    try:
        fields = yaml.safe_load(match.group(1))
    except yaml.YAMLError as error:
        return [f"front matter is not valid YAML: {error}"]
    if not isinstance(fields, dict):
        return ["front matter is not a mapping"]

    found = []
    unknown = set(fields) - SPECIFICATION_FIELDS - CLAUDE_CODE_FIELDS
    if unknown:
        found.append(f"unknown fields: {', '.join(sorted(unknown))}")
    name = fields.get("name")
    if name is None:
        found.append("name is missing")
    elif not isinstance(name, str) or not NAME.fullmatch(name) or len(name) > 64:
        found.append(
            "name must be up to 64 lowercase letters, digits and single hyphens"
        )
    elif name != path.parent.name:
        found.append(f"name {name!r} does not match its directory")
    description = fields.get("description")
    if description is None:
        found.append("description is missing")
    elif not isinstance(description, str) or not description.strip():
        found.append("description must be a non-empty string")
    elif len(description) > 1024:
        found.append("description is longer than 1024 characters")
    return found


def main() -> int:
    found = [
        f"{path}: {error}" for path in sys.argv[1:] for error in errors(Path(path))
    ]
    for line in found:
        print(line, file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
