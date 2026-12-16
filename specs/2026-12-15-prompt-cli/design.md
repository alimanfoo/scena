# Design: format and check prompts from the command line

For the requirements in `specs/2026-12-15-prompt-cli/requirements.md`
(#174), using the reading guide beside them.

## The solution

Scena's aim is to give prompt engineering the experience that developers
already expect from software engineering. For this work, that means a
formatter and a linter that behave like ruff or black, packaged and laid
out the way any well-run Python project is. Nothing should be unusual,
so that every standard practice applies.

So the repository root becomes an ordinary Python project in the
standard `src/` layout, and the plugin moves to the root beside it. The
root `pyproject.toml` is both the dev project and the package
`scena-lang`. The package holds the checker, the formatter and the
schema, and installs one command, `scena-lang`, with the subcommands
`check` and `format`. It is published to PyPI from each release tag.

The plugin's skills run the package from the plugin's own installed copy
with `uvx --isolated --from <plugin folder> scena-lang …`. So the plugin
always runs the code it ships, the evals measure the working tree, and
the skills name no version. Other repositories run it from pre-commit,
through a `.pre-commit-hooks.yaml` at the root, or from PyPI with
`uvx scena-lang …`.

There is one copy of the code, and one version per release, shared by
the plugin, the package and the hooks.

## Design models

These models are a starting point. Planning and implementation may
revise them.

### Component model

```text
repository root (= plugin root = Python project root)
├── .claude-plugin/plugin.json        plugin manifest (version)
├── .claude-plugin/marketplace.json   entry: source kind "url", ref = release tag
├── .pre-commit-hooks.yaml            hooks scena-format, scena-check
├── pyproject.toml                    package scena-lang (static version) + dev groups
├── src/scena_lang/                   check, format_prompt, cli, scena.rng (package data)
├── skills/{author,check,format,play}/SKILL.md
├── docs/spec.md                      the specification, also the site's page
├── tests/, evals/, docs/, scripts/   development only
```

Who reaches the package, and how:

| User                                          | How it runs the package                                                                                                            |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `scena:check`, `scena:format`, `scena:author` | `uvx --isolated --from <plugin folder> scena-lang check/format …`, the folder given as a link relative to the `SKILL.md` (`../..`) |
| This repository's hooks                       | `uv run scena-lang format` and `uv run scena-lang check`, from the dev environment                                                 |
| The eval runner                               | `uv run --project <repository> scena-lang check` on each prompt an author writes                                                   |
| The tests                                     | `import scena_lang.check`, `import scena_lang.format_prompt`; coverage over `src/scena_lang`                                       |
| Another repository's pre-commit               | `repo: https://github.com/alimanfoo/scena`, `rev: v<version>`; pre-commit runs `pip install .` at the tag                          |
| Anyone else                                   | `uvx scena-lang …` or `pip install scena-lang`, from PyPI                                                                          |

**The package.** The distribution is `scena-lang`, the import package
`scena_lang`, and the command `scena-lang`. The name `scena` on PyPI
belongs to an unrelated project, which imports as `scena` and installs
the command `scena-editor`. The runtime dependencies, lxml,
markdown-it-py and mdformat, are pinned exactly in
`[project].dependencies`, as they are today. `uvx --from` and
`pip install .` ignore `uv.lock`, and the formatter's output depends on
mdformat's version. The build backend is hatchling, pinned exactly in
`[build-system]`. The version is static. The sdist carries only
`src/scena_lang` and the files that hatchling reads itself, the README
and the licence, as uncoded's does. The wheel carries the package with
`scena.rng` as package data.

**The plugin's copy.** `uvx --isolated --from <folder>` builds the
package from the folder, then reuses that build until a cache key
changes. Isolation avoids writes to uv's persistent tool directory. By
default the only key is `pyproject.toml`, so an edit to `src/` would not
reach the skills, the evals or a `--plugin-dir` session. The root
`pyproject.toml` therefore sets
`[tool.uv] cache-keys = [{file = "pyproject.toml"}, {file = "src/**/*"}]`,
and with it uvx rebuilds after each edit (both behaviours checked on a
throwaway package). The first run needs the network, to fetch hatchling
and the dependencies, as `uv run` needs it for lxml today. So the use
cases' preconditions, uv, a writable cache and possibly the network, are
unchanged. A prototype built and ran the package with `uvx --from` from
a read-only copy of the plugin, and `claude plugin validate` passed with
`pyproject.toml` and `src/` in the plugin.

**The marketplace entry.** Its source changes kind, from `git-subdir`
with `path: plugins/scena` to `url`:

```json
"source": {
  "source": "url",
  "url": "https://github.com/alimanfoo/scena.git",
  "ref": "v0.14.0"
}
```

Codex lists this kind for a plugin at the repository root, and ignored
the two other kinds tried: `git-subdir` with `path: "."`, and `github`.
Codex and Claude Code each installed a root plugin from a `url` entry
pointing at a local `file://` repository and its tag. Codex also listed
the HTTPS form above against `v0.13.0`, which has no plugin at its root,
so it could not install it. Both installed copies kept `pyproject.toml`
and `src/`. Codex kept `.git` and Claude Code did not.
`claude plugin validate .` validates both manifests when both are in
`.claude-plugin/`.

**The plugin root's reserved names.** Claude Code treats `agents/`,
`commands/`, `hooks/`, `.mcp.json` and `settings.json` at a plugin's
root as plugin components. None exists here. From now on, adding one for
development would ship it to users. The repository's own skills in
`.agents/skills` (with `.claude/skills` linking to it) are not loaded as
the plugin's: with a probe skill there and another in `skills/`, Codex's
prompt for an installed copy and Claude Code's session with the folder
as `--plugin-dir` each listed only the one in `skills/`.

**Install size.** Each install carries the whole repository: about 0.8
MB of tracked files once `poc/` is gone, against about 73 KB for
`plugins/scena/` today. The largest parts are `uv.lock` (232 KB),
`evals/` (219 KB) and `docs/` (195 KB).

**The hooks file.** `.pre-commit-hooks.yaml` declares two hooks, both
`language: python` with `files: \.scena\.xml$`:

- `scena-format`: entry `scena-lang format`.
- `scena-check`: entry `scena-lang check`, with `require_serial: true`.
  Without it, pre-commit can run several processes on parts of the file
  list at once, and the checker removes a repeated error only within one
  process. With it, a repeat can still appear when the list is longer
  than the platform's argument limit, since pre-commit then splits it
  across processes run one after another. This repository's own check
  hook sets it too.

### Command-line interface

`scena-lang check [PATH…]`

- `PATH` defaults to `.`. A directory is searched for `*.scena.xml`,
  skipping files that git ignores. With no git, or outside a repository,
  nothing is skipped. A file named directly is checked whatever its
  name, even if git ignores it.
- Each prompt is checked with the files it includes and the prompts its
  subagents run, as today. An include is followed whether or not git
  ignores its file.
- A directory search checks each included file as a prompt too. That
  adds no new kind of error: a file that calls a routine of the prompt
  that includes it fails today, since the routines a file can call are
  its own and those of the files it includes.
- Each error is printed on stdout as `FILE:LINE: MESSAGE`, or
  `FILE: MESSAGE` with no known line. `FILE` is the path normalised and
  relative to where the command was run, so `a/../lib/x.scena.xml` is
  printed as `lib/x.scena.xml`. An error is then printed once, however
  many prompts reach its file. (Today the checker prints the path that
  led to the file, unnormalised, and the same error can print under two
  names.) Through a symlinked folder, the normalised name may not be the
  file's real place, a rare case that is accepted.
- A named path that cannot be read is an error like any other:
  `FILE: No such file or directory`.
- Exit status: 0 if no errors, 1 if any error, 2 for a usage error or an
  internal failure.

`scena-lang format [--check | --diff] [PATH…]`

- The same path rules as `check`.
- With neither option, rewrite each file that needs it, in place, and
  exit 0. A rewritten file is not a failure: pre-commit fails the hook
  itself when a file changes.
- `--check`: write nothing, print `Would reformat: FILE` for each file
  that would change, and exit 1 if any would.
- `--diff`: write nothing, print a unified diff of the changes, and exit
  1 if there are any (ruff's rule).
- A file that cannot be read or parsed, or whose words formatting would
  change, is reported on stderr as `FILE: <reason>`, left untouched, and
  makes the exit status 2. Today it is 1. No skill depends on the code:
  `scena:format` and `scena:author` only say to report any error.
- The layout is today's, unchanged.

Both subcommands:

- Print "No prompts found under …" on stderr and exit 0 when the paths
  hold no prompt.
- `scena-lang --version` prints the package's version.

Directory discovery asks Git for tracked and unignored paths with
`git ls-files --cached --others --exclude-standard`. This uses the
repository and user's Git ignore settings without adding a package
dependency. Outside a Git worktree or without Git, discovery walks the
directory tree.

The rules that both subcommands share, the directory search, git
ignores, path normalisation, the exit status and the "No prompts found"
message, live in one module that both use. There is one argument parser,
in `cli`, with a subcommand for each; `check` and `format` expose plain
functions, with no `main` of their own.

Prompts are UTF-8. The specification gains a sentence saying that a
prompt's file is encoded in UTF-8, without a byte order mark. A file in
any other encoding, or whose XML declaration names one, is an error:
`check` reports it like any other error, and `format` reports it and
exits 2. The formatter's support for other encodings goes.

Left out, until a user needs them: a configuration file,
machine-readable output formats, and reading a prompt from stdin.

### Release lifecycle

1. The release pull request sets the version in four places that must
   agree: `.claude-plugin/plugin.json`, the marketplace entry's `ref`,
   the changelog's newest heading, and `version` in `pyproject.toml`,
   with the line of `uv.lock` that follows it.
   `scripts/check_release.py` checks all four, reading the marketplace
   entry in its new `url` shape. Its hook's `files` pattern adds
   `pyproject.toml` and `uv.lock`.
2. The release evals and review run as today.
3. The `Build package` job in CI builds the sdist and wheel with
   `uv build` on every pull request and is part of the required checks.
   After the merge, pushing `v<version>` checks that the tagged commit
   is on main, runs the same build, and checks both distributions
   against the tag. The `Publish to PyPI` job receives the distributions
   and uses trusted publishing with no stored token.
4. The release prompt waits for the tagged CI run, confirms that the
   version is on PyPI, then publishes the GitHub release.

If the publish fails after the tag is pushed, the plugin and pre-commit
users are unaffected, since both install from the tag. Only PyPI users
go without the release until the failed jobs are rerun for the same tag.

**The release's boundary.** `docs/release.scena.xml` keeps a release
from changing what the evals measured. Today it draws that line around
`plugins/scena/`, in its rule, in its test for fixing a review finding,
and in the check before merging. The line becomes what shapes an agent's
behaviour or the tool's output: `skills/`, `docs/spec.md`,
`src/scena_lang/`, `.claude-plugin/plugin.json`, and the dependencies
and build settings in `pyproject.toml`, apart from the four version
fields. A release may change anything else, such as docs, tests, evals
and scripts, as it does today.

**Versions.** The command line joins Scena's interface in
`docs/releasing.md`. That covers the distribution name `scena-lang`, the
command and its subcommands, options, output format and exit status, and
the hook IDs. A change to any of them calls for at least a minor
release. A fix that changes none of them is a patch, published like any
other release.

## The motivating use case, walked through

dream adopts Scena at `v0.14.0`.

1. **Set-up.** dream's `.pre-commit-config.yaml` gains:

   ```yaml
   - repo: https://github.com/alimanfoo/scena
     rev: v0.14.0
     hooks:
       - id: scena-format
       - id: scena-check
   ```

   dream's own `trailing-whitespace` and `end-of-file-fixer` hooks can
   stay as they are.

2. **First run.** pre-commit clones scena at `v0.14.0` and runs
   `pip install .` in a fresh environment, using the default Python,
   which must be 3.12 or later. Hatchling builds `scena-lang 0.14.0`
   from `src/scena_lang`, with lxml, markdown-it-py and mdformat.
   `scena-lang` is now on the hooks' path.
3. **A broken commit.** An agent edits `skills/sift/prompt.scena.xml`,
   adds `<call routine="tirage"/>`, and leaves a line too long.
   pre-commit passes the staged file to `scena-lang format`, which
   rewraps the line and exits 0. pre-commit sees the file changed and
   fails `scena-format`. `scena-check` runs anyway, prints
   `skills/sift/prompt.scena.xml:14: <call> names no routine of its file or of the files that it includes, "tirage"`,
   and exits 1. The commit is stopped.
4. **The fix.** The agent corrects the routine's name, stages the
   reformatted file, and commits. Both hooks pass.
5. **CI.** dream's CI runs `pre-commit run --all-files`, which checks
   every prompt, including those that include a changed file. A job
   without pre-commit can run `uvx scena-lang format --check .` and
   `uvx scena-lang check .`.
6. **Upgrade.** `pre-commit autoupdate` moves `rev` to the next release
   tag, which is the same commit as the plugin release and the PyPI
   release of that version.

## What changes, and what's removed

Changes:

- **Plugin layout.** `plugins/scena/` moves to the root: its manifest,
  and `skills/`. The specification moves to `docs/spec.md`, and
  `scena:author` links to it there. The marketplace entry changes to the
  `url` kind. Every reference to `plugins/` follows; `git grep plugins/`
  finds them. They include `AGENTS.md`'s list of enduring documents,
  `mkdocs.yml`'s `watch`, the release skill, uncoded's source and doc
  roots, ty's `extra-paths`, the arguments shared by the ty and
  complexipy hooks, the standard's measure for Small skills, and
  `measurement.md`'s commands.
- **The site.** The specification's page moves from `/reference/` to
  `/spec/`, and links to `reference.md` in the docs become links to
  `spec.md`.
- **The scripts become the package.** `check.py`, `format_prompt.py` and
  `scena.rng` become modules and package data of `scena_lang`, behind
  the `scena-lang` command, which adds the subcommands, directory
  search, normalised paths and the new options.
- **The specification.** It says that a prompt's file is UTF-8, without
  a byte order mark: a change to the language.
- **The skills.** `scena:check`, `scena:format` and `scena:author` run
  `uvx --isolated --from <plugin folder> scena-lang …`.
- **This repository's hooks.** They run `uv run scena-lang …`, and the
  check hook sets `require_serial`. `trailing-whitespace` and
  `end-of-file-fixer` lose their `.scena.xml` exclusions; the
  `&scena-xml` anchor that the prompt hooks reuse is defined on one of
  them, so it moves. `validate-plugin` and `validate-marketplace` become
  one hook, `claude plugin validate .`.
- **The eval runner.** `PLUGIN` becomes the repository root. `CHECKER`
  becomes `uv run --project <repository> scena-lang check`, since the
  runner runs it in a temporary folder outside the repository.
  `codex_home`, which copies the plugin into a Codex home, copies a
  named list of files: the manifests, `skills/`, `docs/spec.md`,
  `pyproject.toml`, `src/`, and the README and licence that the package
  metadata names. It must not copy the whole root, which holds `.venv`,
  `.git`, `.eval-results` and `site/`. The `check-invalid-prompt` eval
  recognises a call of `scena-lang check` instead of "uv run" and
  "check.py", and the test data in `evals/tests/test_diagnostics.py`
  changes with it.
- **The tests.** They import `scena_lang`, and coverage is measured over
  `src/scena_lang`.
- **Releases.** `check_release.py` checks four things, a publish
  workflow is added, and the release prompt waits for it, with its new
  boundary.
- **Documents.** The architecture's Schema, Checker, Formatter and
  Plugin sections are rewritten. The use cases gain a case for
  formatting and checking prompts in a repository without an agent, and
  "Check a prompt" no longer says "with `uv run`". `releasing.md` gains
  the PyPI step and the command line in the interface. The README says
  how to install the hooks and run `uvx scena-lang`, with the Python
  3.12 requirement. The standard and `measurement.md` lose their `poc/`
  exception.

Removed, and what each removal gains:

- **Support for prompts in encodings other than UTF-8.** The formatter's
  table of byte order marks, its encoding-preserving output, and its
  test across four encodings go, and `--diff` needs no decoding rule. No
  tracked prompt uses another encoding, and the specification never
  promised one.
- **Each tool's own `main` and argument parser.** One parser in `cli`
  replaces them, with the `__main__` blocks and the `runpy` tests that
  ran them.

- **The second copy of the code.** The scripts no longer live in
  `skills/*/scripts/`, so there is one home for the checker and
  formatter.
- **Inline `# /// script` metadata, `scripts/check_script_pins.py` and
  its hook.** The dependencies are listed once, in `pyproject.toml`,
  which Dependabot updates directly.
- **The `pythonpath` and `extra-paths` entries for the script folders.**
  The tests and ty import an installed package like any project.
- **The `docs/reference.md` symlink.** The specification is a page of
  the docs in its own right.
- **The `.scena.xml` exclusions on `trailing-whitespace` and
  `end-of-file-fixer`.** Prompts are treated as text files like any
  other. No tracked prompt has trailing white space, lacks a final
  newline, or uses an encoding other than UTF-8. What this gives up:
  trailing white space that a prompt relied on is stripped, and a hard
  line break made with two trailing spaces is then rewrapped into the
  next line. That is not expected in practice.
- **`poc/`.** 198 files leave every install, along with six exceptions
  kept only for it: the global exclude in `.pre-commit-config.yaml`,
  markdownlint's and Prettier's ignores, ruff's `extend-exclude`, the
  pathspecs in `measurement.md`, and the standard's first exception. Git
  history keeps the record.

## Alternatives we rejected

- **Hooks that run the existing scripts by path, or a script run from a
  URL.** These were the cheapest options, with no package at all. But
  they are not what developers expect from a tool, they work only from
  pre-commit or fetch over the network on every run, and the schema
  would have to be folded into the script.
- **The package inside `plugins/scena/`, as a uv workspace member.** It
  works for the skills, but pre-commit runs `pip install .` at the hook
  repository's root, so other repositories would need a mirror hook
  repository, or six lines of local hook configuration each.
- **Skills that call `uvx scena-lang==<version>` from PyPI.** The plugin
  in the working tree would run the published package, not the code
  beside it, so the release evals would measure the previous release's
  checker. Overriding the package with the working tree through uv's
  overrides would fix the evals, but it would still put a version in
  every skill, and a bump in every release.
- **Dynamic versioning with `hatch-vcs`, as uncoded and dreamcatcher
  do.** Claude Code's installed copy has no `.git`, so building it needs
  a fallback version, and `scena-lang --version` would print that
  fallback in the plugin. A static version is simpler and always right,
  at the cost of one more file in the release's bump.
- **The command named `scena`.** A command name different from the
  distribution means `uvx --from scena-lang scena …`. One name
  everywhere is simpler.
- **A symlink from the plugin to a root `src/`, or a generated copy of
  the code in the plugin.** The first depends on both harnesses
  following a link out of the plugin folder when they install. The
  second keeps two homes in step with machinery.
- **Removing repeated errors by the file's identity instead of
  normalising paths.** It never prints a wrong name, but whether the
  clean or the indirect name is printed would depend on the search
  order.

## Open questions

- **Two versions of the language.** A repository pins one version for
  its hooks, while its users play its prompts with whatever plugin
  release they installed. Before 1.0 the two can disagree about what a
  valid prompt is. This stays open, as the requirements say.
- **One-time PyPI set-up.** The maintainer registers `scena-lang` as a
  pending trusted publisher on PyPI before the first release that
  publishes, using the settings in `docs/releasing.md`.
