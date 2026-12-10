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
Each statement is in the indicative, and is of one of three kinds: what
a prompt holds, which the schema and the checker enforce; what happens
when a prompt is executed, which the evals test, as far as the files
that an execution leaves and the order of its messages and tool calls
show it; or a convention, such as a prompt's file name, which nothing
enforces. What the player needs beyond the prompt is in `scena:play`,
not in the specification.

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
script's own. It validates a prompt against the schema, and applies the
requirements that the schema cannot express. The checker is the only
component that reads the schema when it runs, so the schema is beside
it.

## Plugin

`plugins/scena/` is the `scena` plugin for Claude Code and Codex. Its
skills are `scena:author`, in `skills/author/SKILL.md`, and
`scena:play`, in `skills/play/SKILL.md`. `scena:author` reads the
specification and runs the checker. `scena:play` holds only what an
agent needs, beyond the prompt itself, to execute a prompt as the
specification defines: the gap between the specification and what an
agent reads from the prompt alone. The evals show where that gap is.

Claude Code and Codex install a plugin as a copy of its folder, so
everything the skills read or run is inside `plugins/scena/`. The
checker that `scena:author` runs therefore implements the specification
that it reads. `.claude-plugin/marketplace.json` lists the plugin, so
that it can be installed from this repository, and names the tag of its
latest release, as [releasing](releasing.md) describes.

## Tests and evals

`tests/` holds the tests of the checker. They are deterministic and
cheap to run, so CI runs them on every pull request and every push to
main. They fail unless they run every line and every branch of the
checker. `tests/schema/` holds prompts that the schema accepts and
prompts that it rejects, and the tests check that it does.
`tests/check/` holds prompts, each beside the output that the checker
should give for it, and the tests check that it does; the other prompts
that they include are in `tests/check/includes/`, and those that their
subagents execute in `tests/check/subagents/`.

`evals/` holds the evals. Each eval has an agent execute a prompt and
checks what the agent did. An eval is a folder that holds the prompt,
any other prompt files, such as those that it includes, and `eval.toml`,
which states the eval's purpose and what each file holds once the agent
has executed it. `eval.toml` may also state an order in which some of
the agent's messages, tool calls and direct child submissions and
completions occur, describe the prompt, as a user would describe it to
`scena:author`, give the replies that a user gives to a prompt that
yields, with each of which the runner resumes the session, and give the
number of subagents that the agent launches. An eval of `scena:play`
plays the eval's prompt. An eval of `scena:author` has the author write
a prompt from the description, runs the checker on it, then plays it.
`evals/run.py` runs the evals of either skill several times under Claude
Code or Codex, with the plugin from the working tree, and records each
eval's result, with a copy of each prompt that an author wrote, on the
branch `eval-results`, so that the records stay out of main's history.
Evals are not deterministic, and each one runs an agent session, so they
run before a release and not in CI.
