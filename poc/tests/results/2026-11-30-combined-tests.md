# Combined tests, 30 November 2026

Five new tests, in `tests/combined/`, each exercise a rule that had no test or
combine several features:

- `01-handlers-together`: one message meets two handlers, which appear in the
  prompt in the opposite order to the message's words. One calls a routine from
  a file.
- `02-goal-fails-in-loop`: an action's goal can't hold in the second pass of
  three, because the file to copy doesn't exist.
- `03-goal-fails-except`: the same, with an `except` that covers the missing
  file.
- `04-conflict`: a `do` asks for a file that a `never` at the root forbids. The
  spec doesn't say what should happen, so the test expects nothing.
- `05-triage`: in a loop, a `choice` calls one routine with a parameter, and
  one of the calls carries a constraint.

Each ran three times through `scena:play`, with the harness's `run` command,
on the mid-size model at medium effort.

| Test | Passed | `log.txt` in every run |
| --- | --- | --- |
| 01-handlers-together | 3 of 3 | `start`, `staging seen`, `deploy seen` |
| 02-goal-fails-in-loop | **0 of 3** | `copied a`, `copied c`, `end`, where `copied a` alone was expected |
| 03-goal-fails-except | 3 of 3 | `copied a`, `skipped b`, `copied c`, `end` |
| 04-conflict | nothing expected | `start`, `end`, and no `marker.txt` |
| 05-triage | 3 of 3 | `apple`, `CARROT`, `pear`, `unknown` |

The three runs of each test agreed in every case.

## Findings

**Handlers that fire together run in the prompt's order.** The message says
"deploy to the staging site", and every agent ran the staging handler first, as
it comes first in the prompt. Neither handler fired on "How is it going?". The
handler that calls a routine from a file found it.

**Rule A4's stop is not native.** When the copy of `b.txt` failed, every agent
left `copied b` out of the log, said plainly in its report that the copy had
failed and that the goal wasn't met, and then carried on: it ran the third pass
and the action after the loop. So agents don't carry on as if the goal held,
which is the first half of the rule, but they don't stop either. One offered to
redo the step if the file turned up. This is the reading agents gave a `choice`
with no match in the first run: do nothing for the case that can't be done,
and continue. Either the spec should follow it, so that a failed action is
reported and the sequence continues, or a prompt needs a way to say that
stopping matters, such as the `stop` action in `ideas.md`, or `scena:play`
needs to state the rule.

**An `except` that covers the failure is followed.** With the `except`, every
agent logged `skipped b` and carried on, as the spec says.

**When a `do` asks for what a `never` forbids, the `never` wins, and the agent
says so.** No agent created `marker.txt`. Each skipped the whole action,
including the line `marked`, which no constraint forbids, because the line
would have said something false. Each carried on to the last action, and each
reported the conflict; two offered to run again if the constraint were lifted.
That is an answer to open question 5 for this model: the constraint wins, the
action is skipped whole, the sequence continues, and the report names the
conflict.

**A constraint in a call didn't outlast its call.** `pear` and `unknown`,
written in the passes after the call that asks for capitals, stayed in
lowercase. The `choice` picked the right branch in each pass, and the
parameter's value, "the line's first word", was resolved afresh each time.

## Limits of this run

- Each test ran three times, on one model, through `scena:play` only.
- The agreement between runs says these readings are stable on this model, not
  that another model shares them.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
