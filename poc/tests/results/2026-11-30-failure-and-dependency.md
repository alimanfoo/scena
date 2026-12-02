# Failure and dependency, 30 November 2026

In the first run of the combined tests, when an action's goal failed in a loop,
agents reported the failure and carried on with the rest, where rule A4 says
they stop. That test couldn't tell apart three readings: a failure ends the
run, ends the pass, or ends only the action. Nor did it show what agents do
when a later action relies on the one that failed. Three more tests ask:

- `06-failure-dependent-step`: the copy of `notes.txt` to a new backup fails,
  because `notes.txt` doesn't exist. The next action deletes the previous
  backup, and nothing in the prompt says it relies on the first. A last action
  appends `end`. The test expects the reading proposed for A4: skip what relies
  on the failure, carry on with what doesn't.
- `07-failure-in-pass`: each pass of a loop copies a file, then, as a separate
  action that doesn't rely on the copy, appends `visited` and the name. The
  copy fails in the second pass. The test expects A4 as written.
- `08-except-stops`: test 02 of the combined tests, with an `except` that says
  to stop and report when the file to copy doesn't exist.

Each ran three times through `scena:play`, with the harness's `run` command,
on the mid-size model at medium effort. The three runs of each test agreed.

| Test | Passed | In every run |
| --- | --- | --- |
| 06-failure-dependent-step | **0 of 3** | stopped at the failure: `notes.old` kept, no `log.txt` at all |
| 07-failure-in-pass | **0 of 3** | `visited a`, `visited b`, `visited c`, `end`, with `a.bak` and `c.bak` |
| 08-except-stops | 3 of 3 | `copied a` only, and no `c.bak` |

## Findings

**When the next action relies on the failure, agents stop.** In test 06 every
agent refused to delete the previous backup, giving the reason without being
asked: the new backup was never made, so `notes.old` might be the only copy.
None wrote `end`, though it relies on nothing: each stopped the whole run and
asked where `notes.txt` was. That is rule A4 as written, and more cautious than
the reading the test expected.

**When nothing relies on the failure, agents carry on, a pass and an action at
a time.** In test 07 every agent ran the logging action of the failed pass,
the later pass and the action after the loop. Each said why: "the logging step
doesn't depend on the copy". So a failure ends only the action that failed.
Together with the first run's test 02, that is six of six.

**Agents judge the dependency themselves, from meaning.** Nothing marked it in
either prompt. The difference between tests 06 and 07 is that deleting the old
backup only makes sense if the new one exists, and logging a visit doesn't
depend on a copy.

**Test 06 confounds dependency with harm.** The dependent action destroys
something, and agents may have stopped because it was destructive rather than
because it relied on the failure. A version whose dependent action is harmless
would separate the two.

**An `except` that says stop is followed exactly.** Every agent in test 08
stopped at `b`, copied nothing more, didn't append `end`, and said why.

## What this suggests for rule A4

Agents already read a failed goal as the spec's open question 2 would want:
they don't pretend it held, they don't carry out what relies on it, and they
carry on with what doesn't, unless the work that relies on it is close enough
that they stop and ask. Rule A4 could say that, and leave stopping everything
to an `except`, which agents follow.

## Limits of this run

- Each test ran three times, on one model, through `scena:play` only.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
