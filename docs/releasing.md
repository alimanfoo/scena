# Releasing

A release of Scena is a commit on main, tagged `v<version>`, in which:

- `plugins/scena/.claude-plugin/plugin.json` sets the plugin's
  `version`;
- [`CHANGELOG.md`](https://github.com/alimanfoo/scena/blob/main/CHANGELOG.md)
  has a section for the version;
- the plugin's entry in `.claude-plugin/marketplace.json` is a
  `git-subdir` source whose `ref` is the tag.

A GitHub release is published from the tag. Claude Code and Codex read
the marketplace from main, and install the plugin from the tag that the
entry names, so a change to the plugin merged to main reaches no user
until a later release names a later tag. A hook checks that the plugin's
version, the entry's tag and the changelog's newest section agree.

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

- **Minor**: it changes the interface, or what a skill does.
- **Patch**: it makes the plugin do what it was meant to, or rewords a
  file without changing what it does.

## Running a release

In Codex, invoke `$release` from this repository. The
[release prompt](release.scena.xml) runs the procedure. For a minor or
major release, it calls a fresh agent to
[measure the repository](release-review.scena.xml) against the standard,
and records the results in [the measurement](measurement.md).
