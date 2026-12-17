# Measurement

This page holds the latest measurement of Scena against
[the standard](standard.md). Before each minor or major release, the
[release prompt](release.scena.xml) takes every measure by the method
below, and replaces the results. Earlier measurements are in Git
history.

## Results

Measured at ab9bdcb, the head of the release pull request for 0.14.0
(#214), with `$last` at v0.13.0. A shortfall marked "fixed in #214" was
fixed on the release branch after the measurement. The evals ran
afterwards, at 4238fc1, the release branch with those fixes.

| Criterion             | Measured (previous)                                                                                     | Bar met |
| --------------------- | ------------------------------------------------------------------------------------------------------- | ------- |
| Nothing unnecessary   | 7 removable lines or files (3)                                                                          | No      |
| Small skills          | play 9,957 bytes, author 1,177, check 462, format 367 (play 9,957, author 1,111, check 384, format 298) | Yes     |
| No suppressions       | 0 comments, 0 waivers short (0 comments, 2 waivers short)                                               | Yes     |
| Precise register      | 10 places (1)                                                                                           | No      |
| True documents        | 12 statements (7)                                                                                       | No      |
| One vocabulary        | 17 things (23)                                                                                          | No      |
| Machine-checked rules | 0 rules (0)                                                                                             | Yes     |
| Current tracker       | 4 of 16 open issues (2 of 4)                                                                            | No      |
| Reviewed changes      | 1 of 2 pull requests (0 of 22)                                                                          | No      |
| True generality       | 14 statements (8)                                                                                       | No      |
| Full coverage         | 0 lines or branches missed; 344 tests passed (0)                                                        | Yes     |
| Conforming executions | 0 failing runs without an issue, 0 of 354 records unusable (0, 0 of 354)                                | Yes     |
| Fair evals            | 4 (7)                                                                                                   | No      |

### Shortfalls

- **Nothing unnecessary.** The four files in
  `specs/2026-12-15-prompt-cli/`, which describe planned work: `specs/`
  is now an exception of the standard, as dated records kept as written,
  fixed in #214. A changelog sentence about them that changed nothing
  for a user: fixed in #214. The absolute variants that the runner
  accepts for `check-invalid-prompt`: #187.
- **Precise register.** Nine places in `specs/`, now outside the
  standard's scope, and one in the changelog: fixed in #214.
- **True documents.**
  - The architecture said that every skill runs the package and calls
    the formatter: fixed in #214.
  - The specification and the semantics say the execution, not the task,
    suspends and resumes, and leave unsaid which failure fails a
    `subagent` element: #215.
  - Still open: #190, #191 and #192.
- **One vocabulary.**
  - In the README, use cases, eval runner, tests and `pyproject.toml`:
    commands and subcommands, the files a prompt refers to, the form of
    a use case, the initial task, folder and directory, search and
    discovery, and unreadable and inaccessible: fixed in #214. "linter"
    was in `specs/`.
  - In the specification and the semantics: the parties to a subagent
    and its first input: #215.
  - In `src/scena_lang/`: error and diagnostic, search and scan, white
    space: #216.
  - Still open: #189 and #193.
- **Current tracker.** #189 and #190 named `plugins/scena/` and `poc/`,
  and #210 and #211 used terms the documents do not. Each was rewritten,
  with a comment.
- **Reviewed changes.** #198 had no definition of done: its description
  now answers it.
- **True generality.**
  - The changelog's output format, exit status and page move, the
    README's Python version, the standard's Correctness and Full
    coverage, `AGENTS.md`, and the architecture's account of who reads
    the command's output: fixed in #214.
  - Two docstrings in `src/scena_lang/`: #216. The specification's
    layout convention names a skill: #215.
  - Still open: #40, #189 and #193.
- **Conforming executions.** Every record names 4238fc1. Runs passed:

  | Skill  | Claude Code | Codex      |
  | ------ | ----------- | ---------- |
  | play   | 200 of 202  | 201 of 202 |
  | author | 150 of 150  | 150 of 150 |
  | check  | 2 of 2      | 2 of 2     |

  Each failing run has an open issue that owns its cause:
  - `for-all-do-snapshot`, play, Claude Code: after the harness refused
    a compound command, the player repeated a child's `./work.py amber`:
    #217.
  - `subagent-literal`, play, Claude Code: the player escaped a
    multi-line literal value as `\n`, which `scena:play` does not
    define, then launched the subagent a second time: #218.
  - `for-all-reviews`, play, Codex: one child stalled after reading
    `scena:play`, and the turn timed out while the player waited for it:
    #219.

- **Fair evals.** All owned: `check-invalid-prompt` (#187, now wider,
  since the command prints paths relative to its working directory), the
  launch check (#194), and `parallel-do-review` and `param-by-name`
  (#197).

## Method

Run the commands from the root of a checkout of the revision measured.
`$last` is the tag of the previous minor or major release:

```sh
last=$(git tag --sort=-v:refname | grep -E '^v[0-9]+\.[0-9]+\.0$' | head -1)
```

The file checks below read the tracked files within the standard's
scope.

- **Nothing unnecessary, Precise register, One vocabulary, True
  generality and Fair evals.** Read every file in the scope, largest
  first:

  ```sh
  git ls-files -z -- ':!specs' ':!uv.lock' ':!.agents/skills/uncoded-*' ':!.github' ':!.pre-commit-config.yaml' \
    | xargs -0 wc -l | sort -rn
  ```

  A file that `git diff --stat "$last" HEAD` shows unchanged may carry
  its findings forward from the previous measurement, once they are
  confirmed against the files that changed.

- **Small skills.** Take each skill's size in bytes:

  ```sh
  wc -c skills/*/SKILL.md
  ```

- **Small specification.** Take the specification's size in bytes:

  ```sh
  wc -c docs/spec.md
  ```

- **No suppressions.** Search for suppression comments, then read each
  hit in scope. The standard and this page name them without using them:

  ```sh
  git grep -n -E 'noqa|pragma: no ?cover|markdownlint-disable|prettier-ignore|fmt: ?(off|skip)' -- \
    ':!specs' ':!uv.lock' ':!.agents/skills/uncoded-*' ':!.github' ':!.pre-commit-config.yaml' \
    ':!docs/standard.md' ':!docs/measurement.md'
  ```

  Read each waiver in `[tool.ruff.lint.per-file-ignores]` in
  `pyproject.toml`, `.markdownlint-cli2.yaml`, `.prettierrc` and
  `.remarkrc.json`. Count those whose reason a reader cannot find.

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
  the report. Diagnose each failed run from its record. Record the run
  on the open issue that owns its cause, or file an issue with that
  evidence if none owns it. Include the eval name, run number, skill,
  harness, measured revision, a link to the record's commit on
  `eval-results` and the session logs named in the record. Name the
  owning issue in the results. A diagnosis that finds the eval at fault
  is also a shortfall of Fair evals.

  After publishing the release, review every open issue that owns the
  cause of a failed eval run. Close it if the evals for this release and
  the previous minor or major release both ran after its latest recorded
  occurrence and show no recurrence. Name both releases and link their
  eval results in a comment on the issue. If a fix lands first, its pull
  request closes the issue as usual.

The results give, for each criterion, what was measured, with the
previous measurement's figure in brackets, and whether it meets its bar.
Each shortfall follows, with its evidence and the issue that owns it.
