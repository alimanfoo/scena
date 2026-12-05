# Agent instructions

## Enduring documents

At the start of every session, read these documents in full:

- [docs/goal.md](docs/goal.md)
- [docs/use-cases.md](docs/use-cases.md)
- [docs/standard.md](docs/standard.md)
- [docs/architecture.md](docs/architecture.md)
- [plugins/scena/spec.md](plugins/scena/spec.md)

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

## Tests

To run the tests:

```sh
uv run pytest -q
```

They fail unless they run every line and every branch of the checker, so
to run only some of them, add `--no-cov`. CI runs them on every pull
request and every push to main.
