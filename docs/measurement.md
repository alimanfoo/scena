# Measurement

This page holds the latest measurement of Scena against
[the standard](standard.md). Before each minor or major release, the
[release prompt](release.scena.xml) takes every measure by the method
below, and replaces the results. Earlier measurements are in Git
history.

## Results

Measured at c6e7175, the head of the release pull request for 0.12.0
(#144), with `$last` at v0.11.0. This is the first measurement, so no
criterion has a previous figure. A shortfall marked "fixed in #144" was
fixed on the release branch after the measurement. The evals ran
afterwards, at 764193f, the release branch with those fixes.

| Criterion             | Measured (previous)                 | Bar met |
| --------------------- | ----------------------------------- | ------- |
| Nothing unnecessary   | 8 removable lines or files (none)   | No      |
| Small skills          | play 9,825 bytes, author 843 (none) | Yes     |
| No suppressions       | 0 comments, 3 waivers short (none)  | No      |
| Precise register      | 5 places (none)                     | No      |
| True documents        | 4 statements (none)                 | No      |
| One vocabulary        | 11 things (none)                    | No      |
| Machine-checked rules | 0 rules (none)                      | Yes     |
| Current tracker       | 3 of 17 open issues (none)          | No      |
| Reviewed changes      | 3 of 24 pull requests (none)        | No      |
| True generality       | 7 statements (none)                 | No      |
| Full coverage         | 0 lines or branches missed (none)   | Yes     |
| Conforming executions | 0 of 352 records missing (none)     | Yes     |
| Fair evals            | 7 evals (none)                      | No      |

### Shortfalls

- **Nothing unnecessary.** Fixed in #144:
  - a stylesheet rule that matched nothing;
  - `--strict` in the docs workflow, which `mkdocs.yml` already sets;
  - two Tidy options set to their defaults;
  - `pyi` in the ruff hooks' types;
  - a repeated case in `say-without-text`;
  - a schema fixture that `for-each` already covers;
  - a second fault in `while-with-items`;
  - a `say` that `for-all-duplicates` never checks.
- **No suppressions.** Two waivers with no reason, for `poc/` in ruff's
  and Prettier's configuration: fixed in #144. The MD033 waiver applies
  to every Markdown file, though only the home page needs it: #150.
- **Precise register.**
  - The tutorial's comic register: #148.
  - "Under Codex release finished slots." in `scena:play`: #145.
  - Figurative purposes in four evals, "a modest model" in the runner,
    and a test named for "python recursion": fixed in #144.
- **True documents.**
  - The architecture said that the runner's docstring defines
    `eval.toml`, which it did not fully do.
  - The architecture and the semantics said that evals test only files
    and the order of messages and tool calls.
  - The architecture said that the runner records results on the
    `eval-results` branch.

  These three were fixed in #144. The spec and the semantics may
  disagree on whether a caller continues past a callback launch: #146.

- **One vocabulary.**
  - In the spec and `scena:play`, five things have several terms: #145.
  - The tutorial called a prompt a script, and the use cases and evals
    used "resolve", "prepare" and "lower-case": fixed in #144.
  - The runner's "handoff" and "launch", and the fixtures' names: #149.
- **Current tracker.** #54 and #69 quoted text that `scena:play` no
  longer holds, and #70 did not say that #103 had done part of its first
  option. Each was rewritten, with a comment.
- **Reviewed changes.** #109 gives no reason, and #110 and #111 have no
  description. They merged before the definition of done.
- **True generality.**
  - The checker's docstrings name includes but not subagents: #145.
  - Five eval purposes said that an exit, a return, an uncaught failure
    or a yield ends more than the spec says, or claimed of every prompt
    what holds for one: fixed in #144.
- **Conforming executions.** Every record names 764193f. Runs passed:

  | Skill  | Claude Code | Codex      |
  | ------ | ----------- | ---------- |
  | play   | 201 of 202  | 202 of 202 |
  | author | 149 of 150  | 150 of 150 |

  Each failing run has an open issue that owns its cause:
  - `say-in-order`, play, Claude Code: the player wrote the opening
    `say` after the first append: #40.
  - `for-all-reviews`, author, Claude Code: the play was right, but the
    player scheduled a wakeup while it waited for its subagents, which
    kept the session open past the time limit: #151.

- **Fair evals.**
  - Five rule evals asked for a colour's name but checked it in lower
    case, and `for-all-do-failure` asked for a line containing a
    filename but checked for the filename alone: fixed in #144.
  - The runner's order check rejects one tool call that realizes two
    occurrences, which the semantics allow: #147.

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
  git ls-files -z -- ':!poc' ':!uv.lock' ':!.github' ':!.pre-commit-config.yaml' \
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
    ':!poc' ':!uv.lock' ':!.github' ':!.pre-commit-config.yaml' \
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
