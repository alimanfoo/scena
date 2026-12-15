# Measurement

This page holds the latest measurement of Scena against
[the standard](standard.md). Before each minor or major release, the
[release prompt](release.scena.xml) takes every measure by the method
below, and replaces the results. Earlier measurements are in Git
history.

## Results

Measured at 820c567, the head of the release pull request for 0.13.0
(#188), with `$last` at v0.12.0. A shortfall marked "fixed in #188" was
fixed on the release branch after the measurement. The evals ran
afterwards, at 904d543, the release branch with those fixes.

| Criterion             | Measured (previous)                                                            | Bar met |
| --------------------- | ------------------------------------------------------------------------------ | ------- |
| Nothing unnecessary   | 3 removable lines or files (8)                                                 | No      |
| Small skills          | play 9,957 bytes, author 1,111, check 384, format 298 (play 9,825, author 843) | Yes     |
| No suppressions       | 0 comments, 2 waivers short (0 comments, 3 waivers short)                      | No      |
| Precise register      | 1 place (5)                                                                    | No      |
| True documents        | 7 statements (4)                                                               | No      |
| One vocabulary        | 23 things (11)                                                                 | No      |
| Machine-checked rules | 0 rules (0)                                                                    | Yes     |
| Current tracker       | 2 of 4 open issues (3 of 17)                                                   | No      |
| Reviewed changes      | 0 of 22 pull requests (3 of 24)                                                | Yes     |
| True generality       | 8 statements (7)                                                               | No      |
| Full coverage         | 0 lines or branches missed (0)                                                 | Yes     |
| Conforming executions | 0 failing runs without an issue, 0 of 354 records unusable (0 of 352 missing)  | Yes     |
| Fair evals            | 7 (7)                                                                          | No      |

### Shortfalls

- **Nothing unnecessary.** Fixed in #188: a ruff ignore of a rule that
  fires nowhere, a try in `callback-child-failure` that the eval never
  needs, and a schema fixture that `branches-nested` already covers.
- **No suppressions.** The ruff ignore above applied to every file, and
  the eval runner's subprocess waiver covered its tests with a reason
  that did not apply to them: fixed in #188.
- **Precise register.** A metaphor in the standard: fixed in #188.
- **True documents.**
  - The semantics' overview said that a yield suspends the execution;
    the architecture called the specification the only statement of the
    language, which `scena:play` partly restates; the standard said that
    review is only of pull requests; a use case gave the checker's
    preconditions differently from another: fixed in #188.
  - The semantics disagree on where an execution ends: #192.
  - The specification's examples and the repository's prompts break its
    convention for code spans: #190.
  - The tutorial's examples break the convention on consecutive `say`
    elements: #191.
- **One vocabulary.**
  - Terms in the plugin's files, such as item and entry: #189.
  - Terms in the eval runner, such as launch and submission: #193.
  - Terms in the architecture, use cases, changelog, release prompts,
    semantics, eval purposes and prompts, and three fixture names: fixed
    in #188.
- **Current tracker.** #174 named the checker's old place and the
  formatter and `scena:check` as pending, and #184 used a term that the
  documents do not. Each was rewritten, with a comment.
- **True generality.**
  - A sentence in `scena:play` that narrows the one before it: #189.
  - A clause in `scena:play`'s `say` section that the general one
    covers: #40.
  - The release instructions named only Codex, a comment in
    `pyproject.toml` left out the formatter, the changelog called the
    tests the checker's, and three eval purposes said more or less than
    the evals check: fixed in #188.
  - The runner says "the session launched" of subagents at every depth:
    #193.
- **Fair evals.**
  - `for-all-do-snapshot` gave three lines on one line, and two failure
    evals required positions numbered from 1: fixed in #188.
  - `check-invalid-prompt` rejects an equivalent relative path: #187.
  - The runner's Claude Code launch check requires `scena:play`'s exact
    wording: #194.
  - `parallel-do-review` checks a reported word's case, which its child
    is not asked to keep, and `param-by-name` checks two lines, which
    its description does not ask for: #197.
- **Conforming executions.** Every record names 904d543. Runs passed:

  | Skill  | Claude Code | Codex      |
  | ------ | ----------- | ---------- |
  | play   | 200 of 202  | 202 of 202 |
  | author | 148 of 150  | 150 of 150 |
  | check  | 2 of 2      | 2 of 2     |

  Each failing run has an open issue that owns its cause:
  - `parallel-do-review`, play, Claude Code, runs 1 and 2: a child
    reported its word capitalised, and the eval checks lower case: #197.
  - `param-by-name`, author, Claude Code: the author wrote both values
    on one line, as the description allows: #197.
  - `exit-from-call`, author, Claude Code: the player took an `exit` in
    a called routine to end only the routine, and carried on in `main`:
    #196.

The method's search for suppressions reads no tool configuration, and it
counts Conforming executions in three units: #195.

## Method

Run the commands from the root of a checkout of the revision measured.
`$last` is the tag of the previous minor or major release:

```sh
last=$(git tag --sort=-v:refname | grep -E '^v[0-9]+\.[0-9]+\.0$' | head -1)
```

The file checks below read the tracked files within the standard's
scope. `docs/reference.md` is a link to the specification, so it is read
once, as `plugins/scena/spec.md`.

- **Nothing unnecessary, Precise register, One vocabulary, True
  generality and Fair evals.** Read every file in the scope, largest
  first:

  ```sh
  git ls-files -z -- ':!poc' ':!uv.lock' ':!.agents/skills/uncoded-*' ':!.github' ':!.pre-commit-config.yaml' \
    | xargs -0 wc -l | sort -rn
  ```

  A file that `git diff --stat "$last" HEAD` shows unchanged may carry
  its findings forward from the previous measurement, once they are
  confirmed against the files that changed.

- **Small skills.** Take each skill's size in bytes:

  ```sh
  wc -c plugins/scena/skills/*/SKILL.md
  ```

- **No suppressions.** Search for suppression comments, then read each
  hit in scope. The standard and this page name them without using them:

  ```sh
  git grep -n -E 'noqa|pragma: no ?cover|markdownlint-disable|prettier-ignore|fmt: ?(off|skip)' -- \
    ':!poc' ':!uv.lock' ':!.agents/skills/uncoded-*' ':!.github' ':!.pre-commit-config.yaml' \
    ':!docs/standard.md' ':!docs/measurement.md'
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
  then apply the criterion to the author and description of each:

  ```sh
  git log --first-parent --merges --format=%s "$last"..HEAD | sed -n 's/^Merge pull request #\([0-9]*\).*/\1/p'
  gh api repos/alimanfoo/scena/pulls/<number> --jq '{author: .user.login, body}'
  ```

  A pull request is held to the definition of done only if the standard
  had one when the pull request merged.

- **Full coverage.** Run the tests, which fail below full coverage:

  ```sh
  uv run pytest -q
  ```

- **Conforming executions.** After the evals run, use
  `uv run evals/run.py --report` from the checkout of the revision
  measured. Take the count of unusable records and the run totals from
  the report. Diagnose each failed run in the report from its record,
  and name the open issue that owns its cause. A diagnosis that finds
  the eval at fault is also a shortfall of Fair evals.

The results give, for each criterion, what was measured, with the
previous measurement's figure in brackets, and whether it meets its bar.
Each shortfall follows, with its evidence and the issue that owns it.
