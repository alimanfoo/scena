# Roadmap: format and check prompts from the command line

Every session that implements a stage should correct the specifications
as details change and say on its pull request what it corrected. It may
change how it delivers the stage when earlier work or implementation
discoveries justify that change. It should raise any change to the
roadmap's stages, boundaries, order or dependencies with the user
instead of restructuring the roadmap itself.

## Stage 1: Remove `poc/` and the white space exclusions

**Delivers.** `poc/` is deleted, with the six exceptions kept only for
it: the global `exclude` in `.pre-commit-config.yaml`, the ignores in
`.markdownlint-cli2.yaml` and `.prettierignore`, ruff's `extend-exclude`
in `pyproject.toml`, the `':!poc'` pathspecs in `docs/measurement.md`,
and the first of the exceptions in `docs/standard.md`.
`trailing-whitespace` and `end-of-file-fixer` lose their `.scena.xml`
exclusions. The `&scena-xml` anchor, defined on one of those exclusions
and reused by the `format-prompts` and `check-prompts` hooks, moves onto
the prompt hooks. See "What changes, and what's removed" in the design.

**Proof.** Every hook passes on every file without changing any prompt,
and the tests pass.

**Defers.** Nothing.

**Needs.** Nothing. It shares files with stage 2, so whichever merges
second resolves small conflicts.

## Stage 2: Move the plugin to the repository root

**Delivers.**

- The plugin moves to the root:
  - `plugins/scena/.claude-plugin/plugin.json` goes to
    `.claude-plugin/`, beside `marketplace.json`.
  - `plugins/scena/skills/` goes to `skills/`, with the scripts still in
    `skills/*/scripts/` and still run as they are today.
  - The specification moves to `docs/spec.md`. `scena:author` links to
    it there, and the `docs/reference.md` symlink is removed. Links to
    `reference.md` in the docs become links to `spec.md`, and the site's
    page moves from `/reference/` to `/spec/`.
- The marketplace entry's source becomes the `url` kind, as in the
  design's component model, and `docs/releasing.md` describes it as one.
  Its `ref` stays at `v0.13.0`, which has no plugin at its root, so
  installs from main's marketplace fail until the next release. That is
  accepted: there are no users.
- `scripts/check_release.py` reads the new manifest path and the entry's
  new shape.
- In `evals/run.py`, `PLUGIN` becomes the repository root, and
  `codex_home` copies a named list of files: the manifests, `skills/`
  and `docs/spec.md`. The temporary marketplace uses the local source
  `./` to install the plugin from its root.
- Every other reference to `plugins/` follows (`git grep plugins/`).
  These include:
  - the hook entries and the arguments shared by the ty and complexipy
    hooks;
  - pytest's `pythonpath`, ty's `extra-paths`, coverage's `source`, and
    uncoded's source and doc roots;
  - `check_script_pins.py`'s glob;
  - `AGENTS.md`'s list of enduring documents;
  - `mkdocs.yml`;
  - the release skill;
  - the measure for Small skills in `docs/standard.md`;
  - the commands in `docs/measurement.md`;
  - `docs/architecture.md`.
- The `validate-plugin` and `validate-marketplace` hooks become one
  hook, `claude plugin validate .`.
- `docs/release.scena.xml` draws its boundary around `skills/`,
  `docs/spec.md` and `.claude-plugin/plugin.json`, apart from the
  version, in its rule, its test for fixing a review finding, and its
  check before merging.

**Proof.**

- The tests and hooks pass, and `uv run mkdocs build` succeeds.
- With a temporary home for each harness, Claude Code and Codex each
  install the plugin over HTTPS from a `url` entry whose `ref` is the
  pull request's branch.
- One eval each of `play`, `author` and `check` passes on both
  harnesses. That shows the eval runner loads the plugin from the root,
  and the skills reach their scripts.

**Defers.** The package, the command line and publishing.

**Needs.** Nothing.

## Stage 3: Package the checker and formatter, with today's behaviour

**Delivers.**

- The root `pyproject.toml` becomes the package `scena-lang`, as in the
  design's component model ("The package" and "The plugin's copy"):
  - hatchling, pinned exactly in `[build-system]`;
  - a static version equal to `plugin.json`'s;
  - lxml, markdown-it-py and mdformat, pinned exactly in
    `[project].dependencies`;
  - the entry point `scena-lang`;
  - an sdist limited to `src/scena_lang` and the files that hatchling
    reads itself;
  - `[tool.uv] cache-keys` covering `pyproject.toml` and `src/**/*`.
- `check.py`, `format_prompt.py` and `scena.rng` move into
  `src/scena_lang/`, with `scena.rng` as package data. A `cli` module
  dispatches `scena-lang check` and `scena-lang format` to today's code,
  with today's arguments, output and exit status unchanged.
- `scena:check`, `scena:format` and `scena:author` run
  `uvx --isolated --from` the plugin's folder (`../..` from each
  `SKILL.md`), followed by `scena-lang …`, and `skills/*/scripts/` is
  removed. Isolation lets the skills run in a sandbox with access to
  uv's cache.
- The tests import `scena_lang`, and coverage is measured over
  `src/scena_lang`.
- These are removed: the inline `# /// script` metadata,
  `scripts/check_script_pins.py` and its hook, and the `pythonpath` and
  `extra-paths` entries for the scripts.
- This repository's prompt hooks run `uv run scena-lang format` and
  `uv run scena-lang check`.
- In `evals/run.py`:
  - `CHECKER` becomes `uv run --project <repository> scena-lang check`;
  - `codex_home` adds `pyproject.toml`, `src/`, and the README and
    licence that the package metadata names, to its copy list;
  - `reported_diagnostic` recognises a call of `scena-lang check`, and
    the test data in `evals/tests/test_diagnostics.py` changes with it.
- `check_release.py` also checks the version in `pyproject.toml`, the
  fourth of the places that must agree, and its hook's `files` pattern
  adds `pyproject.toml` and `uv.lock`. `docs/releasing.md` lists the
  four places, and `docs/release.scena.xml` sets the version in
  `pyproject.toml` along with the other three and runs `uv lock` to
  update the lockfile.
- The `&scena-python` arguments shared by the ty and complexipy hooks,
  and uncoded's source roots, take in `src/` in place of `skills/`.
- The release prompt's boundary adds `src/scena_lang/` and the
  dependencies and build settings in `pyproject.toml`.
- `docs/architecture.md`'s Schema, Checker, Formatter and Plugin
  sections are rewritten.
- `docs/use-cases.md`'s "Check a prompt" no longer says "with `uv run`".

**Proof.**

- The tests pass at full coverage on the existing fixtures, so every
  diagnostic and layout is unchanged.
- The hooks pass.
- `uv build` produces a wheel that holds `scena.rng`.
- After an edit under `src/`, `uvx --from` the checkout runs the edited
  code.
- With a temporary home for each harness, the plugin installed over
  HTTPS from the pull request's branch runs `scena-lang check` through
  `uvx --from` its installed copy.
- `check-invalid-prompt` and a sample of `author` evals pass on both
  harnesses.

**Defers.** The new command-line behaviour, the hooks file, PyPI, and
the command line's entry in the interface.

**Needs.** Stage 2: `pyproject.toml` and `src/` must be inside the
plugin's folder for the skills' `uvx --from ../..` to reach them.

## Stage 4: The command line's new behaviour

**Delivers.** These implement the design's command-line interface:

- One module, used by both subcommands, holds the rules they share.
  Those are the directory search for `*.scena.xml` with a default path
  of `.`, skipping what git ignores, with named files always taken; path
  normalisation; the exit status; and the "No prompts found under …"
  message. The parser settings and the check for a document type
  declaration join it if that reads more clearly.
- `cli` holds one argument parser, with a subcommand for each tool.
  `check` and `format` expose plain functions, and their own `main`
  functions, `__main__` blocks and the `runpy` tests that ran them go.
- Prompts are UTF-8. `docs/spec.md` gains the sentence that a prompt's
  file is encoded in UTF-8, without a byte order mark, which is a change
  to the language. Both subcommands report any other encoding, or an XML
  declaration that names one, as an error. The formatter's support for
  other encodings goes, with its test across four encodings.
- `scena-lang check` prints each path normalised and relative to the
  working directory, so an error in a shared file prints once.
- `scena-lang format` gains `--check` and `--diff`. A file the formatter
  cannot read, parse or format without changing its words makes the exit
  status 2.
- Usage errors exit 2, and `scena-lang --version` prints the version.

**Proof.**

- New tests cover each behaviour, at full coverage.
- The existing fixtures pass, with only the expected change in how paths
  are printed.
- `check-invalid-prompt` passes on both harnesses, since it matches the
  reported path.

**Defers.** Publishing, and the user-facing documents.

**Needs.** Stage 3: the package and its `cli` module, which this stage
extends.

**Open, for this stage to settle.** Whether skipping what git ignores
uses a library or asks git.

## Stage 5: Distribution

**Delivers.**

- `.pre-commit-hooks.yaml` at the root declares `scena-format` (entry
  `scena-lang format`) and `scena-check` (entry `scena-lang check`,
  `require_serial: true`), both `language: python` with
  `files: \.scena\.xml$`. This repository's own check hook also sets
  `require_serial`.
- A publish workflow builds the sdist and wheel with `uv build` on every
  pull request, as a job that the "Required checks pass" job needs. On a
  `v*` tag, it also checks that the built version equals the tag, then
  publishes to PyPI with trusted publishing.
- `docs/release.scena.xml` waits for that workflow after pushing the
  tag, and confirms that the version is on PyPI, before it publishes the
  GitHub release.
- `docs/releasing.md` gains the PyPI step, and adds the command line to
  the interface: the distribution name, the command, its subcommands,
  options, output format and exit status, and the hook IDs.
- `docs/use-cases.md` gains the use case of formatting and checking
  prompts in a repository without an agent.
- The README says how to use the hooks and `uvx scena-lang`, and that
  Python 3.12 or later is required.

**Proof.**

- In a scratch repository, `pre-commit try-repo` against this checkout
  runs `scena-format` and `scena-check`. They stop a commit of a badly
  laid-out prompt that calls an unknown routine, and pass once the
  prompt is fixed.
- The workflow's build job passes on the pull request.
- Publishing itself is proven by the first release, after the maintainer
  registers `scena-lang` as a pending trusted publisher on PyPI.

**Defers.** Nothing in the design.

**Needs.**

- Stage 3, for the package and command that the hooks and the build use.
- Stage 4, because the README and the interface entry describe its final
  command line.
