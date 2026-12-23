# Release

A release of Scena is a commit on main, tagged `v<version>`, in which:

- `.claude-plugin/plugin.json` sets the plugin's `version`;
- [`docs/changelog.md`](../changelog.md) has a section for the version,
  which was its "Unreleased" section, completed with any change that a
  user would notice and that it lacked, and given the version and date;
- `pyproject.toml` sets the package's `version`. Run `uv lock` after
  setting it to update the package version in `uv.lock`.

A GitHub release and the PyPI distributions are published from the tag.
Claude Code and Codex install the plugin from the `alimanfoo`
marketplace in
[alimanfoo/marketplace](https://github.com/alimanfoo/marketplace), which
pins it to the commit of a release, so a change to the plugin merged to
main reaches no user until a later release is pinned there. A hook
checks that these three version declarations agree.

A coding agent runs each release with the maintainer, when the
maintainer asks for one.

## Versions

A version has three parts, `major.minor.patch`. Scena's interface is
what a user relies on from one release to the next: the language, as the
specification defines it, the names of the skills, and the harnesses
that the plugin runs on. It also includes the distribution and command
name `scena-lang`, its subcommands, options, output formats and exit
statuses, and the pre-commit hook IDs `scena-format` and `scena-check`.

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

Before the first release that publishes to PyPI, create the `pypi`
environment in GitHub and register a
[pending trusted publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
on PyPI. Set the project name to `scena-lang`, the owner to `alimanfoo`,
the repository to `scena`, the workflow filename to `ci.yml`, and the
environment to `pypi`. In the environment's deployment policy, allow
only tags matching `v*`.

Pushing the release tag starts the publishing jobs in CI. The workflow
checks that the tagged commit is on main and the built distributions
match the tag, then publishes them using trusted publishing. The release
prompt waits for the workflow and confirms the version is on PyPI before
publishing the GitHub release. If publishing fails, resolve the cause
and rerun the failed jobs for the same tag. Pre-commit installations use
the release tag directly.

The release ends with a pull request on alimanfoo/marketplace that pins
the plugin at the release's commit, as that repository's README
describes under "Pinning a release". The release prompt merges it once
its checks pass.
