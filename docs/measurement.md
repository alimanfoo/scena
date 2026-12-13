# Measurement

This page holds the latest measurement of Scena against
[the standard](standard.md). Before each minor or major release, the
[release prompt](release.scena.xml) takes every measure by the method
below, and replaces the results. Earlier measurements are in Git
history.

## Results

No measurement has been taken yet. The first is taken at the next minor
or major release.

## Method

Run the commands from the root of a checkout of the revision measured.
`$last` is the tag of the previous minor or major release:

```sh
last=$(git tag --sort=-v:refname | grep -E '^v[0-9]+\.[0-9]+\.0$' | head -1)
```

The scope is every tracked file except `poc/` and `uv.lock`.
`docs/reference.md` is a link to the specification, so it is read once,
as `plugins/scena/spec.md`.

- **Nothing unnecessary, Precise register, One vocabulary, True
  generality and Fair evals.** Read every file in the scope, largest
  first:

  ```sh
  git ls-files -z -- ':!poc' ':!uv.lock' | xargs -0 wc -l | sort -rn
  ```

  A file that `git diff --stat "$last" HEAD` shows unchanged may carry
  its findings forward from the previous measurement, once they are
  confirmed against the files that changed.

- **Small skills.** Take each skill's size in bytes:

  ```sh
  wc -c plugins/scena/skills/*/SKILL.md
  ```

- **No suppressions.** Search for suppression comments, then read each
  hit. The standard and this page name them without using them:

  ```sh
  git grep -n -E 'noqa|pragma: no ?cover|markdownlint-disable|prettier-ignore|fmt: ?(off|skip)' -- ':!poc' ':!docs/standard.md' ':!docs/measurement.md'
  ```

- **True documents.** Read each enduring document that `AGENTS.md` lists
  against the repository, and count the statements that the repository
  contradicts.

- **Machine-checked rules.** Compare this measurement's findings with
  those of earlier measurements, which
  `git log -p -- docs/measurement.md` shows, and with the issues opened
  since `$last` that report a violation. A rule violated in more than
  one of them has failed review more than once.

- **Current tracker.** Read every open issue against the criterion's
  measure, a page of 100 at a time, from page 1 until a page is empty:

  ```sh
  gh api "repos/alimanfoo/scena/issues?state=open&per_page=100&page=1" --jq '.[] | select(.pull_request | not) | "#\(.number) \(.title)"'
  ```

- **Reviewed changes.** List the pull requests merged since `$last`,
  then read each one's description:

  ```sh
  git log --first-parent --merges --format=%s "$last"..HEAD | sed -n 's/^Merge pull request #\([0-9]*\).*/\1/p'
  gh api repos/alimanfoo/scena/pulls/<number> --jq .body
  ```

  A pull request is held to the definition of done only if the standard
  had one when the pull request merged.

- **Full coverage.** Run the tests, which fail below full coverage:

  ```sh
  uv run pytest -q
  ```

- **Conforming executions.** The release prompt takes this measure after
  the evals run, from their records in `.eval-results/`. Every eval of
  `scena:play`, and every eval of `scena:author` that has a description,
  has a record for each harness, `<eval>/<skill>-<harness>.md`, that
  names the revision measured: count those that do not. For each skill
  and harness, add up the passed and total runs in those records.
  Diagnose each failing run from its record, and name the open issue
  that owns its cause. A diagnosis that finds the eval at fault is also
  a shortfall of Fair evals.

The results give, for each criterion, what was measured, with the
previous measurement's figure in brackets, and whether it meets its bar.
Each shortfall follows, with its evidence and the issue that owns it.
