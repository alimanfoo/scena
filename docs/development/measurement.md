# Measurement

This page holds the latest measurement of Scena against
[the standard](standard.md). Before each minor or major release, the
[release prompt](release.scena.xml) takes every measure by the method
below, and replaces the results. Earlier measurements are in Git
history.

## Results

Measured at cd66955, on the release branch for 0.17.0 (#289), with
`$last` at v0.16.0. A shortfall marked "fixed in #289" was fixed on the
release branch after the measurement. The evals ran afterwards, at
dbc8447, the release branch with those fixes.

| Criterion             | Measured (previous)                                                      | Bar met |
| --------------------- | ------------------------------------------------------------------------ | ------- |
| Nothing unnecessary   | 3 removable places (3)                                                   | No      |
| Small skills          | play 9,409 bytes, author 1,092, check 439, format 367 (unchanged)        | Yes     |
| Small specification   | 23,895 bytes (23,147)                                                    | Yes     |
| No suppressions       | 0 comments, 0 waivers short (0 comments, 0 waivers short)                | Yes     |
| Precise register      | 4 places (4)                                                             | No      |
| True documents        | 1 statement (0)                                                          | No      |
| True names            | 1 name (1)                                                               | No      |
| One vocabulary        | 16 things (12)                                                           | No      |
| Machine-checked rules | 0 rules (0)                                                              | Yes     |
| Current tracker       | 2 of 16 open issues (0 of 11)                                            | No      |
| Reviewed changes      | 0 of 5 pull requests (0 of 5)                                            | Yes     |
| True generality       | 4 statements (4)                                                         | No      |
| Full coverage         | 0 lines or branches missed; 382 tests passed (0; 378)                    | Yes     |
| Conforming executions | 0 failing runs without an issue, 0 of 376 records unusable (0, 0 of 376) | Yes     |
| Fair evals            | 1 eval (1)                                                               | No      |

The measure of One vocabulary is wider than it was for 0.16.0: #279
added uses of a deprecated term, and terms of the vocabulary used in
another sense.

### Shortfalls

- **Nothing unnecessary.** A message in `check.py` that
  `find_duplicate_names` already builds, with low confidence: #262. A
  `say` in `think-before-do` that no expectation observes: #264. The
  release document's and the release prompt's instructions for a first
  release: fixed in #289.
- **Precise register.** Three places in `src/scena_lang/`: #262. The
  tutorial, which is playful on purpose: #290.
- **True documents.** The architecture said that each eval run takes one
  agent session: fixed in #289.
- **True names.** `find_interactive_subagent_elements`, which finds the
  elements in a subagent's prompt rather than `subagent` elements: #262.
- **One vocabulary.**
  - In `src/scena_lang/` and its tests: a context or rule with a `from`
    attribute, the relation "reaches", a non-interactive prompt, the
    routine named `main`, render and format, a prompt with its includes,
    "Scena XML", and the parameter-default fixtures: #262.
  - "child" for any subagent in the eval runner: #263.
  - "Test", "evaluate" and "child order" in the play skill, and
    "maintainer" for the agent in the maintainer skill: #280.
  - "user message" in the specification, where the semantics defines a
    message as the agent's: #281.
  - "conversation" for a session in the evals, and "entry point" in the
    semantics: fixed in #289.
- **Current tracker.** #280 and #281 described the vocabulary as it was
  before #279: both rewritten.
- **True generality.** Four docstrings in `src/scena_lang/`: #262.
- **Conforming executions.** No shortfall. Every record names dbc8447
  ([records](https://github.com/alimanfoo/scena/commit/778f7f4)), and
  every run passed:

  | Skill  | Claude Code | Codex      |
  | ------ | ----------- | ---------- |
  | play   | 226 of 226  | 226 of 226 |
  | author | 148 of 148  | 148 of 148 |
  | check  | 2 of 2      | 2 of 2     |

  The Claude Code runs were the first on Claude Sonnet 5.6. The logs of
  the runs for 0.16.0 name Claude Sonnet 5.5. The Codex runs were on
  GPT-6.1 Terra, as before.

- **Fair evals.** `think-before-do` expects the conclusion of a `think`,
  which the specification says Scena does not guarantee: #264.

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
    ':!docs/development/standard.md' ':!docs/development/measurement.md'
  ```

  Read each waiver in `[tool.ruff.lint.per-file-ignores]` in
  `pyproject.toml`, `.markdownlint-cli2.yaml`, `.prettierrc` and
  `.remarkrc.json`. Count those whose reason a reader cannot find.

- **True documents.** Read each
  [maintained document](documentation.md#maintained-documents) against
  the repository, and count the statements that the repository
  contradicts.

- **Machine-checked rules.** Compare this measurement's findings with
  those of earlier measurements, which
  `git log --follow -p -- docs/development/measurement.md` shows, and
  with the issues opened since `$last` that report a violation. A rule
  violated in more than one of them has failed review more than once.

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
