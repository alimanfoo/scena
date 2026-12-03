# Engineering standard

This standard sets the quality criteria that the contents of this
repository must meet: its documents, code and configuration. For each
criterion it gives how the criterion is measured and what checks it.

## Qualities

The criteria are grouped by the quality they serve:

- **Simplicity**: the contents are no larger than their purpose needs.
- **Clarity**: a reader can determine what each part says and means from
  the text alone.
- **Consistency**: the same idea is expressed the same way everywhere.
- **Elegance**: each statement holds generally, not for a single case.

## Criteria

Each criterion opens with its statement, then gives its **measure**,
what is read; its **bar**, what value passes; and its **check**, what
enforces it. A machine is the check where it can decide the criterion
cheaply and exactly, and review is the check everywhere else.

### Simplicity

#### Nothing unnecessary

Every file, every line of code and every sentence is necessary and
serves a clear purpose.

- **Measure:** files, lines and sentences that could be removed without
  loss.
- **Bar:** zero.
- **Check:** review.

### Clarity

#### Precise register

Writing is in a precise technical register, as one experienced developer
writes for another, and states claims plainly rather than through
metaphor.

- **Measure:** informal phrasing, and claims made through metaphor.
- **Bar:** zero.
- **Check:** review.

#### One vocabulary

Each thing has one term, and that term is the established one where a
field has one.

- **Measure:** things named by more than one term, and terms used in
  place of a field's established term.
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

#### Machine-checked rules

A rule that a machine can check cheaply and exactly is checked by a
machine.

- **Measure:** such rules that no machine checks.
- **Bar:** zero. The machine checks are the hooks in
  `.pre-commit-config.yaml`, each explained where it is configured.
- **Check:** review. The hooks run on every commit, and CI runs them on
  every pull request and every push to main.

#### Reviewed changes

Every change reaches main through a reviewed pull request whose checks
pass.

- **Measure:** commits that reached main by another route.
- **Bar:** zero.
- **Check:** review.

### Elegance

#### True generality

Each statement is made at the level of generality at which it holds. An
example appears only where it makes the general statement clearer.

- **Measure:** statements narrowed to an example, and examples that add
  nothing to the statement they illustrate.
- **Bar:** zero.
- **Check:** review.
