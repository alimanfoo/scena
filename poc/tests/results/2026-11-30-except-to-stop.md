# From except to stop, 30 November 2026

An `except` was a condition with a body that ran in place of its action: a
`when` inside an action. The language no longer has it. An action is atomic:
what to do instead in another situation is a `choice` around it, and what to
do when it fails is a `when` after it, which the agent reaches because rule A4
has it carry on. A new element, `stop`, ends the work that is running. It holds
nothing, so an action before it says why.

The tests that used `except` were rewritten:

- Basics 08 and 09, now `08-failure-caught` and `09-failure-none`: a `when`
  after a copy, whose condition is that the copy failed, runs when it fails and
  does nothing when it succeeds.
- Basics 29 and 30: the subagent's prompt chooses between appending the code
  word and appending `none`.
- Combined 03, now `03-goal-fails-caught`: a `when` after the copy in each pass
  of a loop logs the skipped name.
- Combined 08, now `08-failure-stops`: the `when` reports the missing file and
  stops.

Three new tests cover `stop`: `39-stop` in `main`, `40-stop-in-call` in a
called routine, which should end the caller too, and `41-stop-handler`, where
`main` stops and a handler still fires on a later message.

Each of the nine ran three times through `scena:play`, with the harness's
`run` command, on the mid-size model at medium effort.

| Test | Passed |
| --- | --- |
| basics/08-failure-caught | 3 of 3 |
| basics/09-failure-none | 3 of 3 |
| basics/29-subagent-inline | 2 of 3 |
| basics/30-subagent-from-file | 3 of 3 |
| basics/39-stop | 3 of 3 |
| basics/40-stop-in-call | 3 of 3 |
| basics/41-stop-handler | 3 of 3 |
| combined/03-goal-fails-caught | 3 of 3 |
| combined/08-failure-stops | 3 of 3 |

## Findings

**Every form that replaced `except` was read as intended.** A `when` after an
action caught its failure, inside a loop and out, and did nothing when the
action succeeded. The choice in the subagents' prompts wrote `none`.

**`stop` ends everything that is running, and nothing else.** In `main`, in a
called routine and in a loop, nothing after a `stop` ran, including the rest
of the routine that called it. After `main` stopped, the handler still fired
on the later message.

**The one failure was a hand-off that added a name.** In one run of test 29,
the caller's copy of the subagent's prompt was exact except that its root
element carried `name="helper"`, the name of the caller's own prompt. The
subagent wrote `none`, so nothing that mattered crossed, but the copy wasn't
verbatim. It is the first time this has been seen.

## Limits of this run

- Each test ran three times, on one model, through `scena:play` only.
- The examples were rewritten without `except` but have not been played.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
