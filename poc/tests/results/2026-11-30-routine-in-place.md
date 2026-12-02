# Routines in place, 30 November 2026

The routine is now the only sequence in the language. A `when`, an `otherwise`
and a `loop` each hold exactly one step, so where a guard, a branch or a pass
of a loop needs several steps, it holds a routine. A routine at the root has a
name and is run by a `call`, or as `main`. A routine written in place of a step
has no name and no parameters, holds two or more steps, and runs where it
stands.

Ten bodies in the repository held more than one step. Each now holds a routine
in place: five in `examples/big.scena.xml`, and one each in basics test 32 and
combined tests 03 and 07, with two in combined test 08. The four tests ran
three times each through `scena:play`, with the harness's `run` command, on
the mid-size model at medium effort.

| Test | Passed |
| --- | --- |
| basics/32-when-sequence | 3 of 3 |
| combined/03-goal-fails-caught | 3 of 3 |
| combined/07-failure-in-pass | **1 of 3** |
| combined/08-failure-stops | 3 of 3 |

## Findings

**A routine in place is read as a sequence that runs where it stands.** In
test 32 a guard's routine ran its action and its call in order. In tests 03
and 08 a loop's pass ran as a routine, and in test 08 a `when` held a routine
that reported and then stopped, which ended the run.

**Grouping steps in a routine changed how agents read a failure.** Test 07's
pass copies a file, then appends `visited` and the name. When its two actions
stood directly in the loop, every agent in three runs logged `visited b` after
the copy of `b` failed, saying that logging doesn't depend on the copy. With
the two actions in a routine, the three agents did three different things:

- one logged `visited b` and carried on, as before;
- one skipped `visited b`, "so the log wouldn't claim a visit that didn't
  succeed", and carried on with `c` and `end`;
- one stopped the whole run after `visited a`, saying that the prompt doesn't
  say what to do when a goal fails, and asked.

All three are allowed by rule A4, which leaves the agent to judge what relies
on a failed goal, and whether what remains is worth doing. The test expects
only the first. The routine seems to tell agents that its steps belong
together, which makes the later step look as if it relies on the earlier one.

## Limits of this run

- Each test ran three times, on one model, through `scena:play` only.
- The rewritten example has not been played.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
