# Architecture

This document specifies Scena's components: the specification, the
schema, the checker and the plugin. For each one it states where it
lives in the repository, what it does and what it depends on.

## Specification

`plugins/scena/spec.md` defines the language: each element, where it can
appear, and what an agent does when it performs it. It is the only
statement of the language: the schema and the checker implement its
syntax and its rules, and `scena:author` reads it rather than restating
it.

The specification is a language reference for the author of a prompt.
Each statement is in the indicative, and is of one of two kinds: what a
prompt holds, which the schema and the checker enforce, or what happens
when a prompt is performed, which the evals test. Instructions to the
performer are in `scena:play`, not in the specification.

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

`src/scena/scena.rng` is a RELAX NG schema, in XML syntax, that defines
the elements and attributes of a valid prompt.

## Checker

The checker is the `scena check` command of the `scena-cli` Python
package, whose source is in `src/scena/` and which is published on PyPI.
It validates a prompt against the schema, and applies the rules that the
schema cannot express. The checker is the only component that reads the
schema when it runs, so the schema is inside the package.

## Plugin

`plugins/scena/` is the `scena` plugin for Claude Code and Codex. Its
skills are `scena:author`, in `skills/author/SKILL.md`, and
`scena:play`, in `skills/play/SKILL.md`. `scena:author` reads the
specification. `scena:play` holds only what an agent needs, beyond the
prompt itself, to perform a prompt as the specification defines: the gap
between the specification and what an agent reads from the prompt alone.
The evals show where that gap is.

`scena:author` runs the checker with
`uvx --from scena-cli==<version> scena check`, where `<version>` is the
plugin's version. The plugin and the package are released together with
the same version, so the checker that the skill runs implements the
specification that the skill reads.

Claude Code and Codex install a plugin as a copy of its folder, so
everything the skills read is inside `plugins/scena/`.
`.claude-plugin/marketplace.json` lists the plugin, so that it can be
installed from this repository.

## Tests

`tests/` holds the tests of the `scena-cli` package. They are
deterministic and cheap to run, so CI runs them on every pull request
and every push to main. They fail unless they run every line and every
branch of the package. `tests/schema/` holds prompts that the schema
accepts and prompts that it rejects, and the tests check that it does.
`tests/check/` holds prompts, each beside the output that `scena check`
should give for it, and the tests check that it does.

`evals/` holds the evals. Each eval has an agent perform a prompt and
checks what the agent did. An eval is a folder that holds the prompt and
`eval.toml`, which states what each file holds once the agent has
performed it. `evals/run.py` runs each eval several times under Claude
Code or Codex, with `scena:play` from the working tree, and records the
counts in `evals/results/`. Evals are not deterministic, and each one
runs an agent session, so they run before a release and not in CI.
