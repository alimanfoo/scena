# Releasing

A release of Scena is a commit on main, tagged `v<version>`, in which:

- `plugins/scena/.claude-plugin/plugin.json` sets the plugin's
  `version`;
- [`CHANGELOG.md`](../CHANGELOG.md) has a section for the version;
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

## Steps

The release pull request is opened as a draft at the start, from a
branch that starts from the current main, and each step that changes the
repository commits to it.

### 1. Choose the version

The changes in the release are the pull requests merged into main since
the last release's tag, or since the start for the first release. List
them, read each pull request's description and diff, and take the
version's increment from them:

```sh
git log --first-parent --oneline v<last>..HEAD
```

### 2. Run every eval

Run the evals of each skill under each harness, as
[the evals](../AGENTS.md#evals) describe, commit the records to the
branch `eval-results`, and link to that commit from the release pull
request. The maintainer reads the results and decides whether to
release: a failing eval does not by itself stop a release.

### 3. Review the repository

An agent reviews every file in the repository, apart from `poc/`,
`uv.lock` and the evals' records, against [the standard](standard.md).
Fix each finding whose fix is small enough to review in the release pull
request, and file an issue for each other.

### 4. Write the changelog, and set the version

Add a section to the top of the changelog, headed by the version and the
date of the release. It says what the release changed for a user, with a
link to each pull request that made the change, and names each change to
the language. Set the plugin's `version`, and set the entry's `ref` to
`v<version>`.

### 5. Merge, tag and publish

Mark the release pull request ready for review, and merge it with a
merge commit once its checks pass. Tag the merge commit `v<version>`,
push the tag, and publish a GitHub release from it, with the changelog
section, in a file, as its notes:

```sh
gh release create v<version> --title v<version> --notes-file <file>
```

Until the tag is pushed, the entry on main names a tag that does not
exist, and an install fails, so push it at once.
