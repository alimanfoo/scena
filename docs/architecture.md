# Architecture

This document specifies Scena's architecture: its components, where each
lives in the repository, what it is responsible for, what it depends on,
and the decisions that shape it, with their reasons. The components are
the specification, the schema, the checker, the formatter and the
plugin. The Python package `scena-lang` contains the schema, checker and
formatter under `src/scena_lang/`. The tests and the evals check them.

A decision is recorded here if it affects the components' structure,
non-functional characteristics, dependencies, interfaces or construction
techniques. Where another file defines a format, a command or a rule,
this document names that file rather than restating it, so that each
fact has one statement.

## Specification

`docs/spec.md` defines the language: each element, where it can appear,
and what an agent does when it executes it, or while it is in force. It
is the only definition of the language: the schema and the checker
implement its syntax and its requirements, and `scena:author` reads it
rather than restating it.

[`docs/semantics.md`](semantics.md) defines the semantics in whose terms
the specification is written: the dynamic semantics of a prompt, its
executions, and when an execution conforms to it. It is minimally
sufficient for the language as it stands, so a change to the language
revises the specification and the semantics together.

The specification is a language reference for the author of a prompt.
The player gets any instructions it needs beyond the prompt from
`scena:play`. Each statement in the specification is of one of three
kinds, and its kind determines what checks it.

- Statements about what a prompt holds are enforced by the schema and
  the checker.
- Statements about what happens when a prompt is executed are tested by
  evals, as far as the files left by the execution and the events that
  its harness records show what happened.
- Conventions, such as the name of a prompt's file, are unenforced.

## Schema

`src/scena_lang/scena.rng` is a RELAX NG schema, in XML syntax, that
defines the elements and attributes of a valid prompt. The package
installs it alongside the checker.

## Checker

`scena_lang.check` validates a prompt against the schema with lxml and
applies the requirements that the schema cannot express.
`scena_lang.cli` runs the checker as `scena-lang check` and reports its
diagnostics to skills, prompt hooks, and the eval runner.

## Formatter

`scena_lang.format_prompt` defines the prompt layout convention. It uses
lxml for XML and mdformat for prose. The skills and the repository's
prompt formatting hook call it through `scena-lang format`.

## Distribution

CI builds the `scena-lang` source distribution and wheel from
`pyproject.toml`. On a release tag, it verifies their versions and
publishes them to PyPI as described in [Releasing](releasing.md). Other
repositories use `.pre-commit-hooks.yaml` at the tag to install the
package from the same source. The hook entries call the same commands
that the skills and repository hooks use.

## Plugin

The repository root is the root of the `scena` plugin for Claude Code
and Codex. Its manifest is `.claude-plugin/plugin.json`.

- `scena:author`, in `skills/author/SKILL.md`, reads the specification
  and runs the checker and formatter.
- `scena:check`, in `skills/check/SKILL.md`, runs the checker on the
  prompt the user names and reports its diagnostics verbatim.
- `scena:format`, in `skills/format/SKILL.md`, runs the formatter on the
  files the user names.
- `scena:play`, in `skills/play/SKILL.md`, holds only the instructions
  an agent needs beyond the prompt itself to execute it as the
  specification defines. The evals show where the agent needs those
  instructions.

Claude Code and Codex install the repository as the plugin. The
specification in `docs/spec.md` and the Python package ship together.
The skills run `uvx --isolated --from` the installed plugin folder, so
the checker that `scena:author` runs implements the specification that
it reads. Isolation lets uv use a writable cache in a sandbox without
access to the persistent tool directory. Package metadata in
`pyproject.toml` pins the build and runtime dependencies.

`.claude-plugin/marketplace.json` lists the plugin, so that it can be
installed from this repository, and names the tag of its latest release,
as [releasing](releasing.md) describes.

## Tests and evals

The tests are deterministic, and CI runs them on every pull request and
every push to main. `tests/` holds the tests of what the plugin ships:
the checker, the schema, the formatter and the command line.

`evals/tests/` holds the tests of the eval runner, which no user runs.
The runner decides whether each eval passes, so a bug in it would make
the evals' results wrong, and nothing else would show it.

Each eval in `evals/` runs a skill and checks what the agent did. The
eval's folder holds the prompt, any other prompt files it needs, and
`eval.toml`, which states the eval's purpose and what the execution must
show. The docstring of `evals/run.py` defines the format of `eval.toml`.

An eval of `scena:play` plays the eval's prompt. An eval of
`scena:author` starts with a user's description in `eval.toml`. The
author writes a prompt from that description, then the runner checks the
prompt and plays it. An eval of `scena:check` checks the eval's prompt
and verifies the reported diagnostic and the prompt's bytes.

`evals/run.py` runs each skill's evals several times under Claude Code
or Codex, using the plugin from the working tree. Claude Code loads it
from the repository root. Codex installs it from a temporary marketplace
containing the manifests, skills, specification and package sources.
Each run takes an agent session and its outcome can vary, so the evals
run before each minor or major release and stay out of CI.

The runner writes each eval's record and a copy of each prompt the
author wrote to a worktree of the `eval-results` branch, where they are
committed. This keeps the records out of main's history.

## Sources

- ISO/IEC/IEEE 42010:2011: architecture as the "fundamental concepts or
  properties of a system in its environment embodied in its elements,
  relationships, and in the principles of its design and evolution".
- arc42, sections 5 and 9: the building block view, which shows "the
  static decomposition of the system into building blocks ... as well as
  their dependencies", and the architecture decisions, recorded
  "including rationales".
- Michael Nygard, "Documenting Architecture Decisions", 2011: an
  architecturally significant decision is one that affects "the
  structure, non-functional characteristics, dependencies, interfaces,
  or construction techniques".
