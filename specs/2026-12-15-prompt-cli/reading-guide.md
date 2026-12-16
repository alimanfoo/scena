# Reading guide: formatting and checking prompts from the command line

For the requirements in `specs/2026-12-15-prompt-cli/requirements.md`
(#174, #198).

This guide describes the repository before the roadmap's first stage.

## The big picture

The checker and the formatter are two standalone Python scripts inside
the plugin. The checker is
`plugins/scena/skills/check/scripts/check.py`, with its schema
`scena.rng` beside it. The formatter is
`plugins/scena/skills/format/scripts/format_prompt.py`. Neither is an
installed package: `pyproject.toml` says "the project is not a package".
Each script opens with a `# /// script` block that pins its own
dependencies, so that `uv run <path to the script>` can run it with no
other set-up. The skills, this repository's hooks and the eval runner
run them that way; the tests import them as modules instead.

They live inside the plugin because Claude Code and Codex install a
plugin as a copy of its folder, so everything a skill runs must be
inside `plugins/scena/` (`docs/architecture.md`, "Plugin"). That is also
what keeps the checker that `scena:author` runs in step with the
specification that it reads.

The scripts have five kinds of user, and all of them find the scripts by
where they sit in the plugin: the three skills `scena:check`,
`scena:format` and `scena:author`; this repository's `format-prompts`
and `check-prompts` hooks; the tests, which import the scripts as
modules; the eval runner; and the pin check that keeps the inline pins
in step with `pyproject.toml`. The skills use links relative to their
own `SKILL.md`, the pin check a glob, and the rest full paths in this
repository. Nothing gives another repository a name to call, which is
the gap the requirements are about.

Read in this order: the checker, the formatter, this repository's hooks,
then what depends on the scripts' place and invocation (pin check,
tests, eval runner), and last the documents that make promises about
them.

## The checker

Start with the module docstring and `main` in `check.py`, then `Reader`,
then `check`.

The command line takes one or more file paths, prints each error as
`FILE:LINE: MESSAGE` (or `FILE: MESSAGE` when no line is known), and
exits 1 if any prompt has an error, 0 if none has. This is already the
shape a commit hook wants.

`Reader` follows each `include` and `subagent` from the named file,
resolving each path relative to the file that names it. It reads each
file once, by its device and inode, and keeps its own stack, since a
chain of includes can be deeper than Python's recursion allows. `parse`
refuses a document type declaration and parses without expanding
entities or reading from the network, then validates against the schema.
Only when every file reached is valid does `check` apply the
requirements across files: duplicate routines, unknown routines,
parameter mismatches, cycles of calls and of subagents, and more. An
error is reported under the path that led to its file, and `main` drops
repeated lines, so a file that several named prompts share reports each
of its errors once.

The schema is found by `Path(__file__).with_name("scena.rng")` in the
constant `SCHEMA`, so the checker works only with `scena.rng` beside it.

## The formatter

Start with `main` in `format_prompt.py`, then `format_prompt`,
`lay_out`, and `lay_out_prose`.

The command line takes file paths and formats each in place. `main`
writes only if the result differs, through `replace_prompt`, which
writes to a temporary directory beside the file and then replaces it. A
file it cannot format is reported on stderr as `path: error`, and the
exit status is 1. A file it rewrites still leaves the exit status at 0.
There is no option that reports whether a file is formatted without
changing it.

`format_prompt` parses without expanding entities, refuses a document
type declaration, and keeps the file's encoding, byte order mark and XML
declaration. It does not validate against the schema. `lay_out` indents
the XML two spaces a level, and `lay_out_children` puts a blank line
between a routine or handler (the `SECTION` set) and the sibling before
it, so a first child gets none. An element that holds both text and
elements is left as written. `lay_out_prose` lays out the text of the
prose elements (the `PROSE` set) inline or as a block, and `wrap`
rewraps their Markdown paragraphs at 72 columns with mdformat, hiding
code spans and quoted text from it through `ProtectedText`.
`lay_out_prose` then compares the Markdown blocks and words before and
after with `prose_signature`, and raises if they differ. `quote_select`
writes a `select` that holds double quotes with single quotes around it.

## This repository's hooks

Read `.pre-commit-config.yaml`: the `format-prompts` and `check-prompts`
hooks, and the top two hooks.

Both Scena hooks are `repo: local` with `language: system`, and their
entries are `uv run` with the script's path in this repository. They
need uv already installed and the scripts at those paths. They select
files by the `.scena.xml` suffix, which is the specification's naming
convention, and exclude the test prompts that are invalid on purpose
(and, for the checker, the eval prompt that must have a diagnostic).

`trailing-whitespace` and `end-of-file-fixer` exclude `.scena.xml`,
because trailing white space can belong to a literal or a code block,
and the formatter writes the final newline in the prompt's encoding.
Another repository with those common hooks would need the same
exclusions.

There is no `.pre-commit-hooks.yaml` at the repository root, which is
what pre-commit reads when another repository refers to this one.

## What depends on where the scripts are and how they run

Read `scripts/check_script_pins.py`, then `[tool.pytest.ini_options]`,
`[tool.coverage.run]` and `[tool.ty.environment]` in `pyproject.toml`,
then `CHECKER` in `evals/run.py`.

`check_script_pins.py` globs `plugins/scena/skills/*/scripts/*.py`,
reads each script's inline pins, and requires each to be exact and to
appear identically in `pyproject.toml`'s dev group. The hook's comment
says why: Dependabot updates the dev group but not the inline pins.

The tests put both script folders on the import path (`pythonpath`,
repeated in `ty`'s `extra-paths`), so `tests/test_check.py` and
`tests/test_format_prompt.py` can `import check` and
`import format_prompt`. Coverage is measured over those two folders,
with branches, and fails below 100%. Each test file also runs its script
as `__main__` through `runpy.run_path`. The formatter's tests call
`check.report` on formatted output. `tests/test_schema.py` imports
`SCHEMA` from `check`.

The eval runner holds the checker's path once, as `CHECKER`, and runs
`uv run --quiet` on it for each prompt an author writes. The
`check-invalid-prompt` eval counts a reported diagnostic only if a tool
call contained both "uv run" and "check.py", so the way `scena:check`
invokes the script is part of an eval.

## The documents that make promises

Read `docs/use-cases.md` (Actors, "Check a prompt", "Format a prompt",
"Play a prompt"), `docs/architecture.md` ("Checker", "Formatter",
"Plugin") and the "Versions" section of `docs/releasing.md`.

The actors are the User, the Author and the Player. "Check a prompt" and
"Format a prompt" start with the plugin installed and the user running a
skill. Both say the tool needs uv, a writable cache, and possibly the
network. A hook or a terminal with no agent is a use these documents
don't yet cover.

"Play a prompt" has the precondition that the checker finds no error in
the prompt. Today that checker always ships with the player. Once
another repository pins its own version, it may not, which is the
requirements' first open question.

The interface in `releasing.md` is the language, the skill names, the
install ID and the harnesses. A command-line tool's commands are not on
that list, which is the second open question. Release tags are already
`v<version>`.

## The sharp edges

- The dependencies are listed twice, inline in each script and in
  `pyproject.toml`'s dev group, and a hook keeps the two in step.
- The scripts' paths are repeated in the hooks, `pythonpath`, `ty`'s
  `extra-paths`, coverage's `source`, the pin check's glob, the eval
  runner, the three skills and `docs/architecture.md`. Moving them
  touches all of these.
- The formatter exits 0 after rewriting a file, and has no way to report
  without changing anything.
- An eval matches the strings "uv run" and "check.py" in the agent's
  tool call, so changing how `scena:check` runs the checker changes what
  that eval accepts.
- A commit hook sees only the files it is given. A change to an included
  file that breaks a prompt including it is caught only if that prompt
  is checked too. This repository catches it because CI runs every hook
  on every file.
