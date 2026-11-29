# Eighth run of 29 November 2026

This run followed the addition of routine parameters. A routine declares each
value its calls supply in a `parameter`, and a call gives each value in a
`with` of the same name. Scoped content also now comes in a fixed order:
`context`, then `always`, then `never`.

Test 12 was rewritten to give its value as a parameter, and test 35 added: a
routine with two parameters, called twice, where one value describes what to
use ("the name in name.txt") rather than stating it.

As in the seventh run, each test ran as a top-level session with `claude -p`,
from the sandbox directory, run directly rather than through `scena:play`. Each
ran three times.

| Test | Passed |
| --- | --- |
| 12-call-specifics | 3 of 3 |
| 35-call-parameters | 3 of 3 |

## Findings

**Agents bound each parameter to its call's value.** Each run of test 12 wrote
`alpha`, then `beta`. Each run of test 35 wrote `hello Ada`, then
`goodbye Bob`, and every report said that the first name came from `name.txt`,
so a value that describes rather than states was resolved in the calling
context.

## Limits of this run

- The runs are few, and cover only these two tests. The reordering of scoped
  content changed no other test's text.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
