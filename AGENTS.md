# Agent instructions

## Before you start

- Run `uv run uncoded sync` once per session to update the index and
  skills.
- Load the `uncoded-code-navigation` skill once per session, before
  searching, reading or editing any code.
- Load the `uncoded-doc-navigation` skill once per session, before
  searching, reading or editing any docs.

## Enduring documents

At the start of every session, read these documents in full:

- [docs/development/goal.md](docs/development/goal.md)
- [docs/development/vocabulary.md](docs/development/vocabulary.md)
- [docs/development/use-cases.md](docs/development/use-cases.md)
- [docs/development/standard.md](docs/development/standard.md)
- [docs/development/proposals.md](docs/development/proposals.md)
- [docs/development/architecture.md](docs/development/architecture.md)
- [docs/development/semantics.md](docs/development/semantics.md)
- [docs/spec.md](docs/spec.md)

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

They fail unless they run every line and every branch of the
`scena_lang` package. Add `--no-cov` to run a subset. CI runs the tests
on every pull request and every push to main.

## Evals

For a minor or major release, run each eval twice for each applicable
skill on both Codex and Claude Code. For example, to run the play evals
on Claude Code:

```sh
uv run evals/run.py --harness claude --skill play --runs 2
```

Each run of an eval starts agent sessions, which take time and cost
money, so ask the maintainer before running the whole suite. The evals
that are new or have changed, or that cover a feature that is, need no
permission: name them, as in
`uv run evals/run.py --harness claude --skill play evals/routine-main`.

The runner writes each eval's record to `.eval-results/` in the main
checkout, a worktree of the branch `eval-results`, even when it runs
from another worktree. Commit the records of the evals you ran there,
naming the commit that they measured, and push the branch. Run these
commands from the main checkout, which `git worktree list` lists first:

```sh
git -C .eval-results add -A
PRE_COMMIT_ALLOW_NO_CONFIG=1 git -C .eval-results commit -m "Record ..."
git -C .eval-results push
```

Then report the results on the pull request whose change the evals
measured: the commit measured, each eval's passed and total runs for
each skill and harness, the cause of each failing run, and a link to the
records' commit on `eval-results`.

## Proposals

Before you propose a change, however small, answer the questions in
[docs/development/proposals.md](docs/development/proposals.md) for it.

## Pull requests

Before you open a pull request, review its diff against
[the standard](docs/development/standard.md), as its Review check
requires, and fix what you find. Answer
[the definition of done](docs/development/standard.md#definition-of-done)
in the pull request description where the standard requires it. Keep the
rest of the description short and current: say what the pull request
does and why, and leave line-by-line detail to the diff. Update the
description whenever a later commit changes what the pull request does.

Say what the pull request changes for a user, and whether it changes
[the interface](docs/development/release.md#versions): a release chooses
its version and writes the changelog from these descriptions. Leave the
version and the changelog alone, since both change only at a release.

## Releases

To make a release, follow
[docs/development/release.md](docs/development/release.md).
