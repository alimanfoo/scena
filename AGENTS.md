# Agent instructions

## Enduring documents

At the start of every session, read these documents in full:

- [docs/goal.md](docs/goal.md)
- [docs/use-cases.md](docs/use-cases.md)

## Checks

At the start of every session, install the pre-commit hooks:

```sh
uv run pre-commit install
```

The hooks in `.pre-commit-config.yaml` then run on every commit, and CI
runs them on every pull request and every push to main. To run them on
every file:

```sh
uv run pre-commit run --all-files
```

## Development principles

Maintain strong pressure against adding anything: code, features, docs,
text. Every file, every line of code and every sentence must be
necessary and serve a clear purpose.

Write in a precise technical register, as one experienced developer
writes for another. Use the established term where a field has one, use
one term for each thing, and state claims plainly rather than through
metaphor.

State each thing at the level of generality at which it holds. Don't
narrow a statement to an example, and give an example only where it
makes the general statement clearer.
