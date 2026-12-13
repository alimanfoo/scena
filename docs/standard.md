# Engineering standard

This standard sets the quality criteria that the contents of this
repository must meet: its documents, code and configuration. For each
criterion it gives how the criterion is measured and what checks it, and
it ends with the definition of done that every pull request answers.

## Qualities

The criteria are grouped by the quality they serve:

- **Simplicity**: the contents are no larger than their purpose needs.
- **Clarity**: a reader can determine what each part says and means from
  the text alone.
- **Consistency**: the same idea is expressed the same way everywhere.
- **Elegance**: each statement holds generally, not for a single case.
- **Correctness**: the code does what the documents say it does.

## Checks

Each criterion has one of three checks:

- **Hooks**: a criterion that a machine can decide cheaply and exactly
  is checked by a hook in `.pre-commit-config.yaml`. The hooks run on
  every commit, and CI runs them on every pull request and every push to
  main.
- **Tests**: a criterion that the tests decide is checked when they run.
  CI runs them on every pull request and every push to main.
- **Review**: every other criterion is checked by review of a pull
  request whose hooks and tests pass. An agent reviews it first, then
  the maintainer.

## Criteria

Each criterion opens with its statement, then gives its **measure**,
what is read; its **bar**, what value passes; and its **check**, hooks,
tests or review.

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

#### Reviewed changes

Every pull request is reviewed against this standard.

- **Measure:** pull requests merged since the previous release whose
  description omits any of these: what it changes and why, a link to any
  issue it relates to, and answers to the definition of done.
- **Bar:** zero.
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

## Definition of done

A pull request is done when its author can answer yes to each of these
questions.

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
