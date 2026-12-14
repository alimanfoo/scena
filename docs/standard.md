# Engineering standard

This standard sets the quality criteria for Scena's code and
documentation. For each criterion it gives how the criterion is measured
and what checks it. It ends with the definition of done for pull
requests.

The repository's infrastructure, such as its workflows, its dependency
updates and the hooks that check them, is held in place by its own
checks, and each check is explained where it is configured.

## Qualities

The criteria are grouped by the quality they serve:

- **Simplicity**: the contents are no larger than their purpose needs.
- **Clarity**: a reader can determine what each part says and means from
  the text alone.
- **Consistency**: the same idea is expressed the same way everywhere.
- **Elegance**: each statement holds generally, not for a single case.
- **Correctness**: the plugin does what the documents say it does.

## Checks

Each criterion has one of four checks:

- **Hooks**: a criterion that a hook in `.pre-commit-config.yaml`
  decides is checked when the hooks run. They run on every commit, and
  CI runs them on every pull request and every push to main.
- **Tests**: a criterion that the tests decide is checked when they run.
  CI runs them on every pull request and every push to main.
- **Evals**: a criterion that the evals decide is checked when they run,
  before each minor or major release. Each run of an eval takes agent
  sessions, so CI does not run them.
- **Review**: every other criterion is checked by review of a pull
  request whose hooks and tests pass. An agent reviews it first, then
  the maintainer.

Review is a check in its own right, not a gap waiting for a tool. An
existing tool is preferred to a script that this repository holds, and
configuration to a script. A mechanical check of a criterion meets this
standard like any other code. It earns its place only when the criterion
has failed in review more than once and the check would be small and
exact. Adding checks is not progress towards the standard. Meeting the
criteria is.

## Criteria

Each criterion opens with its statement, then gives its **measure**,
what is read; its **bar**, what value passes; and its **check**, hooks,
tests, evals or review.

### Simplicity

#### Nothing unnecessary

Every file, every line of code and every sentence is necessary and
serves a clear purpose.

- **Measure:** files, lines and sentences that could be removed without
  loss.
- **Bar:** zero.
- **Check:** review.

#### Small skills

Each skill's `SKILL.md` is small enough that a harness keeps all of it
when it compacts its context window: Claude Code keeps the first 5,000
tokens of each skill that has been invoked.

- **Measure:** the size in bytes of each `SKILL.md` in
  `plugins/scena/skills/`.
- **Bar:** at most 10,000 bytes. A skill that is larger is flagged, and
  an issue is filed to reduce it.
- **Check:** review.

#### No suppressions

Nothing is suppressed.

- **Measure:** comments that suppress a tool's rule in the file that it
  checks, such as `noqa`, `pragma: no cover`, `markdownlint-disable` and
  `prettier-ignore`.
- **Bar:** zero. A rule that does not suit a file is waived in the
  tool's configuration, as [Exceptions](#exceptions) says.
- **Check:** review.

### Clarity

#### Precise register

Writing is in a precise technical register, as one experienced developer
writes for another, and states claims plainly rather than through
metaphor.

- **Measure:** informal phrasing, and claims made through metaphor.
- **Bar:** zero.
- **Check:** review.

#### True documents

The enduring documents are true.

- **Measure:** statements in an enduring document that another enduring
  document or the repository contradicts.
- **Bar:** zero. A change that makes a statement false corrects it in
  the same change.
- **Check:** review.

### Consistency

#### One vocabulary

Each thing has one term, and that term is the established one where a
field has one.

- **Measure:** things named by more than one term, and terms used in
  place of a field's established term.
- **Bar:** zero.
- **Check:** review.

#### Machine-checked rules

A rule that review keeps missing is checked by a machine.

- **Measure:** rules that have failed review more than once, that a
  small and exact mechanical check could enforce, and that no mechanical
  check enforces.
- **Bar:** zero.
- **Check:** review of each violation that an earlier review missed.

#### Current tracker

The open issues are consistent with the repository and its documents.

- **Measure:** open issues that ask for work already done, concern
  something the repository no longer holds, ask for behaviour that a use
  case excludes, or name a thing by a term that the enduring documents
  do not use for it.
- **Bar:** zero.
- **Check:** review, in the measurement before each minor or major
  release.

#### Reviewed changes

Pull requests are reviewed against this standard.

- **Measure:** pull requests merged since the previous minor or major
  release whose description omits any of these: what it changes and why,
  a link to any issue it relates to, and answers to the definition of
  done.
- **Bar:** zero, apart from dependency updates raised by Dependabot.
- **Check:** review, which reads the answers before the pull request
  merges.

### Elegance

#### True generality

Each statement is made at the level of generality at which it holds. An
example appears only where it makes the general statement clearer.

- **Measure:** statements narrowed to an example, and examples that add
  nothing to the statement they illustrate.
- **Bar:** zero.
- **Check:** review.

### Correctness

#### Full coverage

The tests run every line and every branch of the checker.

- **Measure:** lines and branches of the checker that the tests do not
  run, as coverage.py counts them.
- **Bar:** zero.
- **Check:** tests.

#### Conforming executions

Agents that use Scena's skills do what the specification and the use
cases define.

- **Measure:** failing runs of the evals, at the revision measured, that
  no open issue owns, and evals that have no record for that revision.
- **Bar:** zero.
- **Check:** evals.

#### Fair evals

An eval fails only when the behaviour that it tests fails.

- **Measure:** evals whose expectations an execution that conforms to
  the specification can fail, or whose wording admits a reading other
  than the one that they check.
- **Bar:** zero.
- **Check:** review, which includes the diagnosis of each failing run of
  the evals.

## Exceptions

A criterion may be waived for one place, never in general. The waiver is
written where the check will read it, such as a tool's configuration,
with a comment that gives its reason. A waiver with no reason a reader
can find is a violation.

## Measurement

Before each minor or major release, every criterion is measured and the
enduring documents are read against the repository. The results replace
the previous ones in [the measurement](measurement.md), which records
how each measure was taken, so that the next measurement can repeat it.
Each shortfall is filed as an issue unless an open issue already covers
it. A shortfall does not hold a release back.

## Definition of done

The definition of done applies to pull requests other than dependency
updates raised by Dependabot. A pull request is done when its author can
answer yes to each of these questions.

1. **Explained.** It says what it changes and why, and links any issue
   it relates to.
2. **Checks pass.** The hooks and the tests pass, locally and in CI, and
   none is skipped or bypassed.
3. **Documents still true.** Any enduring document it makes false, it
   corrects.
4. **Replaced things removed.** It removes what it replaces.

The description answers each question under a "Definition of done"
heading, starting with the question's title in bold, not its number, and
giving its evidence. "Yes" alone is not an answer.
