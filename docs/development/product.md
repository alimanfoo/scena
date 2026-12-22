# Product

Scena is a scripting language for agents. It makes a prompt's control
flow explicit, in XML, and leaves the rest as prose, which the agent
carries out by its own judgement. It adds structure only where prose
cannot be checked, or where agents do not follow prose reliably.

A Scena prompt is:

- **interpreted directly**: an agent executes the prompt as it is
  written, with as little instruction beyond it as possible;
- **readable**: a developer or an agent can follow its control flow, so
  a review can find the errors that a checker cannot;
- **checkable**: a checker can find errors in it before it is executed.

## Users

Scena is for developers who want prompts for agents. Agents write and
execute the prompts for them.

## Parts

These parts of the repository are the product:

- the user documentation, in `docs/` outside `docs/development/`, in
  which `docs/spec.md` defines the language;
- the `scena` plugin for Claude Code and Codex, in `.claude-plugin/` and
  `skills/`;
- the `scena-lang` package, in `src/scena_lang/` and `pyproject.toml`;
- the pre-commit hooks, in `.pre-commit-hooks.yaml`;
- the README and `LICENSE`.

Everything else supports their development.
