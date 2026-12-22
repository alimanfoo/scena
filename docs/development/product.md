# Product

Scena is a scripting language for agents, with the tools to write,
check, format and execute its prompts. It makes the control flow of a
prompt explicit and leaves the rest as prose. XML elements express
sequence, branching, iteration, calls, early return, error handling,
suspension until the next input, handlers for new user turns, delegation
to subagents and parallel execution. The text inside them says what to
do, and the agent uses its judgement to do it. Scena adds structure only
where prose cannot be checked, or where agents do not follow prose
reliably.

A Scena prompt is:

- **interpreted directly**: an agent reads and executes it, with no
  compilation or rendering step, and with as little instruction beyond
  the prompt itself as possible;
- **readable**: a developer or an agent can read its control flow, so a
  review can find errors that a checker cannot detect;
- **checkable**: a schema validates its syntax, and a checker detects
  errors that can be found without running it.

## Users

Scena's users are developers who want prompts for agents. The agents
that write and execute those prompts for them are the
[author and the player](use-cases.md#actors).

## Parts

These parts of the repository make the product:

- the language, which `docs/spec.md` defines;
- the `scena` plugin for Claude Code and Codex, in `.claude-plugin/` and
  `skills/`;
- the `scena-lang` package, in `src/scena_lang/` and `pyproject.toml`;
- the pre-commit hooks, in `.pre-commit-hooks.yaml`;
- the rest of the user documentation, in `docs/` outside
  `docs/development/`;
- the README and `LICENSE`, which the package includes.

Everything else in the repository supports their development.
