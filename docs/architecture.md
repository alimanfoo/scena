# Architecture

This document specifies Scena's components: the specification, the
schema, the checker and the plugin. For each one it states where it
lives in the repository, what it does and what it depends on.

## Specification

`plugins/scena/spec.md` defines the language: each element, where it can
appear, and what an agent does when it executes it, or while it is in
force. It is the only statement of the language: the schema and the
checker implement its syntax and its requirements, and `scena:author`
reads it rather than restating it.

[`docs/semantics.md`](semantics.md) defines the semantics in whose terms
the specification is written: the dynamic semantics of a prompt, its
executions, and when an execution conforms to it. It is minimally
sufficient for the language as it stands, so a change to the language
revises the specification and the semantics together.

The specification is a language reference for the author of a prompt.
The player gets any instructions it needs beyond the prompt from
`scena:play`. The specification uses the indicative for three kinds of
statement.

- Statements about what a prompt holds are enforced by the schema and
  the checker.
- Statements about what happens when a prompt is executed are tested by
  evals, as far as the files left by the execution and the order of its
  messages and tool calls show what happened.
- Conventions, such as the name of a prompt's file, are unenforced.

Four published specifications are its models:

- **XSLT**, for structure and vocabulary. XSLT is an XML language
  defined element by element. It calls its top-level elements
  declarations, and the elements that are evaluated in sequence
  instructions.
- **The Lua reference manual**, for brevity and voice: "A block is a
  list of statements, which are executed sequentially."
- **C**, for the entry point as a fact about startup: "The function
  called at program startup is named main."
- **HTML**, for keeping the conformance criteria for documents apart
  from those for the agents that process them.

## Schema

`plugins/scena/skills/author/scripts/scena.rng` is a RELAX NG schema, in
XML syntax, that defines the elements and attributes of a valid prompt.

## Checker

The checker is `plugins/scena/skills/author/scripts/check.py`, a Python
script that is run with `uv run`. It declares its dependency on lxml in
inline script metadata, so uv installs lxml in an environment of the
script's own.

The checker validates a prompt against the schema, and applies the
requirements that the schema cannot express. The checker is the only
component that reads the schema when it runs, so the schema is beside
it.

## Plugin

`plugins/scena/` is the `scena` plugin for Claude Code and Codex. It
provides two skills.

- `scena:author`, in `skills/author/SKILL.md`, reads the specification
  and runs the checker.
- `scena:play`, in `skills/play/SKILL.md`, holds only the instructions
  an agent needs beyond the prompt itself to execute it as the
  specification defines. The evals show where the agent needs those
  instructions.

Claude Code and Codex install a plugin as a copy of its folder, so
everything the skills read or run is inside `plugins/scena/`. The
checker that `scena:author` runs therefore implements the specification
that it reads.

`.claude-plugin/marketplace.json` lists the plugin, so that it can be
installed from this repository, and names the tag of its latest release,
as [releasing](releasing.md) describes.

## Tests and evals

The tests are deterministic, and CI runs them on every pull request and
every push to main. `tests/` holds the tests of what the plugin ships:
the checker and the schema. They must run every line and every branch of
the checker.

`tests/schema/` holds prompts that the schema should accept and prompts
that it should reject. In `tests/check/`, each prompt sits beside its
expected checker output. The tests compare the actual output with that
file. Prompts included by a test prompt are in `tests/check/includes/`.
Prompts that its subagents execute are in `tests/check/subagents/`.

`evals/tests/` holds the tests of the eval runner, which no user runs.
The runner decides whether each eval passes, so a bug in it would make
the evals' results wrong, and nothing else would show it. Its tests
cover the parts of that decision that are easy to get wrong: how it
reads each harness's trace to count active subagents, checks the work
fixture's records, and applies each eval's time limits. They need not
run every line of the runner, but the fix for a bug in it brings a test.

Each eval in `evals/` has an agent execute a prompt and checks what the
agent did. The eval's folder holds the prompt, any other prompt files it
needs, and `eval.toml`. This file states the eval's purpose and the
expected contents of each file after execution. It can set a harness's
per-turn timeout in seconds. It can also specify how many subagents the
agent launches, how many use background Agent calls under Claude Code,
the most direct children that may be active at once, and the order of
messages, tool calls, and submissions and completions of direct
children. For local commands, a fixture records each start and finish
and the join so an eval can check the join and the concurrency limit.

An eval of `scena:play` plays the eval's prompt. An eval of
`scena:author` starts with a user's description in `eval.toml`. The
author writes a prompt from that description, then the runner checks the
prompt and plays it. For a prompt that yields, `eval.toml` can supply
the user's replies. The runner resumes the session with each reply in
turn.

`evals/run.py` runs the evals of either skill several times under Claude
Code or Codex, using the plugin from the working tree. Each run takes an
agent session and its outcome can vary, so the evals run before each
minor or major release and stay out of CI.

The runner records each eval's result and a copy of each prompt the
author wrote on the `eval-results` branch. This keeps the records out of
main's history.
