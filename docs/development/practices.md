# Development practices

Every change to Scena follows these practices. This document is Scena's
statement of practices: it lists each practice, and links to each
document that a practice requires. Before a first change, read the
documents that `AGENTS.md` lists.

The first six practices below, and the
[Practices](https://github.com/alimanfoo/igata/blob/v0.1.0/docs/practices.md)
practice that this document follows, are taken from
[Igata](https://github.com/alimanfoo/igata/tree/v0.1.0), version 0.1.0.
Scena adopts each with its recommendations, except where an adaptation
is stated with its reason. The documents in this repository state what a
change must follow, so the links to Igata are for reference. The other
practices are Scena's own.

## Purpose

Scena's [purpose](purpose.md) document adopts Igata's
[Purpose](https://github.com/alimanfoo/igata/blob/v0.1.0/docs/purpose.md)
practice.

## Product

Scena's [product](product.md) document adopts Igata's
[Product](https://github.com/alimanfoo/igata/blob/v0.1.0/docs/product.md)
practice.

## Principles

Scena's [principles](principles.md) adopt Igata's
[Principles](https://github.com/alimanfoo/igata/blob/v0.1.0/docs/principles.md)
practice.

## Documentation

Scena's [documentation guide](documentation.md) adapts Igata's
[Documentation](https://github.com/alimanfoo/igata/blob/v0.1.0/docs/documentation.md)
practice:

- **Recommendation 2**, that developer documentation is kept in
  `docs/development/`. The records of planned work are developer
  documentation, but are kept in `specs/`. They do not describe Scena as
  it is, and their place shows that.
- **Recommendation 4**, that `AGENTS.md` directs agents to read all the
  developer documentation. It leaves out the measurement, which only a
  release needs, and the records in `specs/`, which describe past work.
  It adds the specification, which is user documentation, because the
  developer documentation uses the terms that it defines.

## Vocabulary

Scena's [vocabulary](vocabulary.md) adapts Igata's
[Vocabulary](https://github.com/alimanfoo/igata/blob/v0.1.0/docs/vocabulary.md)
practice:

- **Requirement 1**, that the vocabulary defines each concept particular
  to the project. Scena's covers only the language, its execution and
  its semantics, because misreading one of those terms changes what a
  prompt means. A document defines any term that it needs for its own
  subject.
- **Requirement 1 and recommendation 2**, that each concept has an
  entry, under its own heading. The vocabulary refers to the
  specification and the semantics as a whole. They define each term
  once, and an agent reads both before it starts work, so an entry would
  only repeat or link to a definition.

## Release

To make a release, follow the [release document](release.md). Scena
adopts Igata's
[Release](https://github.com/alimanfoo/igata/blob/v0.1.0/docs/release.md)
practice.

## Standard

The [engineering standard](standard.md) sets the criteria that Scena
meets, how each is checked, and the definition of done for a pull
request. Scena is [measured](measurement.md) against it before each
minor or major release.

## Behaviour

The [use cases](use-cases.md) specify Scena's behaviour as its users see
it. A change to that behaviour revises them.

## Architecture

The [architecture](architecture.md) specifies Scena's components, and
records the decisions that shape them with their reasons. A change to
either revises it.

## Checks

The hooks in `.pre-commit-config.yaml` run on every commit once
`uv run pre-commit install` has installed them, and CI runs them on
every pull request and every push to main. To run them on every file:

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
[proposals.md](proposals.md) for it.

## Pull requests

Before you open a pull request, review its diff against
[the standard](standard.md), as its Review check requires, and fix what
you find. Answer
[the definition of done](standard.md#definition-of-done) in the pull
request description where the standard requires it. Keep the rest of the
description short and current: say what the pull request does and why,
and leave line-by-line detail to the diff. Update the description
whenever a later commit changes what the pull request does.

Say what the pull request changes for a user, and whether it changes
[the interface](release.md#versions): a release chooses its version and
writes the changelog from these descriptions. Leave the version and the
changelog alone, since both change only at a release.
