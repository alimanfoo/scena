# Releasing

A release of Scena is a commit on main, tagged `v<version>`, in which:

- `.claude-plugin/plugin.json` sets the plugin's `version`;
- [`docs/changelog.md`](changelog.md) has a section for the version;
- the plugin's entry in `.claude-plugin/marketplace.json` is a `url`
  source whose `ref` is the tag, with the plugin at the root of that
  revision.

A GitHub release is published from the tag. Claude Code and Codex read
the marketplace from main, and install the plugin from the tag that the
entry names, so a change to the plugin merged to main reaches no user
until a later release names a later tag. A hook checks that the plugin's
version, the entry's tag and the changelog's newest section agree.

The marketplace entry on main requires the plugin at the repository
root. Installs through it will fail until the first release with that
layout, because its current tag, `v0.13.0`, still has the plugin in a
subdirectory.

A coding agent runs each release with the maintainer, when the
maintainer asks for one.

## Versions

A version has three parts, `major.minor.patch`. Scena's interface is
what a user relies on from one release to the next: the language, as the
specification defines it, the names of the skills, the plugin's install
ID, `scena@scena`, and the harnesses that the plugin runs on.

The major part stays 0 while the language is built, until the maintainer
judges it stable and releases 1.0.0. Until then, a release takes the
highest of these increments that any of its changes calls for:

- **Minor**: it changes the interface, the specification or a skill's
  `SKILL.md`.
- **Patch**: it changes none of them. The evals measure what those files
  make an agent do, so a patch release does not run them. The tests
  cover a fix to the checker, the schema or the formatter.

## Running a release

In Claude Code or Codex, invoke the `release` skill from this
repository, which plays the [release prompt](release.scena.xml).
