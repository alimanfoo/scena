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


def read_skill_front_matter(*, path: Path) -> dict:
    """Return the front matter of a SKILL.md, or raise ValueError."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        message = "no front matter"
        raise ValueError(message)
    try:
        fields = yaml.safe_load(match.group(1))
    except yaml.YAMLError as error:
        message = f"front matter is not valid YAML: {error}"
        raise ValueError(message) from error
    if not isinstance(fields, dict):
        message = "front matter is not a mapping"
        raise ValueError(message)
    return fields


def check_skill_name(*, name: object, directory: str) -> list[str]:
    """Return the errors in a skill's name."""
    if name is None:
        return ["name is missing"]
    if not isinstance(name, str) or not NAME.fullmatch(name) or len(name) > 64:
        return ["name must be up to 64 lowercase letters, digits and single hyphens"]
    if name != directory:
        return [f"name {name!r} does not match its directory"]
    return []


def check_skill_description(*, description: object) -> list[str]:
    """Return the errors in a skill's description."""
    if description is None:
        return ["description is missing"]
    if not isinstance(description, str) or not description.strip():
        return ["description must be a non-empty string"]
    if len(description) > 1024:
        return ["description is longer than 1024 characters"]
    return []


def check_skill_front_matter(*, path: Path) -> list[str]:
    """Return the errors in the front matter of a SKILL.md."""
    try:
        fields = read_skill_front_matter(path=path)
    except ValueError as error:
        return [str(error)]
    found = []
    unknown = set(fields) - SPECIFICATION_FIELDS - CLAUDE_CODE_FIELDS
    if unknown:
        found.append(f"unknown fields: {', '.join(sorted(unknown))}")
    found += check_skill_name(name=fields.get("name"), directory=path.parent.name)
    found += check_skill_description(description=fields.get("description"))
    return found


def main() -> int:
    """Report the errors in each SKILL.md, and fail if there are any."""
    found = [
        f"{path}: {error}"
        for path in sys.argv[1:]
        for error in check_skill_front_matter(path=Path(path))
    ]
    for line in found:
        print(line, file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
