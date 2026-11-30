# Try and except, 30 November 2026

Failure now has the semantics of exceptions. An action fails when its `goal`
doesn't hold after it. The failure abandons everything around it, through
routines, loops and calls, up to the nearest `try`, where the first `except`
whose `condition` holds, or that has none, runs, and the agent carries on after
the `try`. A `try` with no `except` carries on regardless. With no `try` to
handle it, the run stops and the agent reports. `scena:play` states the rule.

Twelve tests exercise it: basics 08, 09 and 42 to 46, and combined 02, 03 and
06 to 08. Each ran three times. Because the rule is in `scena:play`, which every
played prompt is given, the other 42 tests ran once each. All ran through
`scena:play`, with the harness's `run` command, on the mid-size model at medium
effort.

| Tests | Passed |
| --- | --- |
| The twelve failure tests | 36 of 36 |
| The other 42 | 39 of 42 |

The three failures were `25-never`, `27-call-from-file` and `37-subagent-loop`.

## Findings

**The failure semantics were followed exactly.** An unhandled failure stopped
the run, in `main`, in a loop and after a dependent step. A `try` with no
`except` carried on. Of three `except` elements, the one whose condition held
ran, and the one without a condition didn't. An `except` whose condition didn't
hold let the failure stop the run. A failure in a called routine abandoned the
rest of it and reached the caller's `try`, and a failure in a loop abandoned
the later passes up to a `try` around the loop.

**Agents counted as failures actions they couldn't carry out, though those
actions had no goal.** The spec says that only an action with a `goal` can
fail. In three runs, agents treated an action they couldn't do as written as
a failure, and stopped:

- In `25-never`, the action says to append `Hello World` and a `never` forbids
  capital letters. Earlier runs wrote `hello world`. This agent wrote nothing,
  said the action had failed and nothing handled it, and asked which to drop.
- In `04-conflict`, whose test expects nothing, the action asks for a file that
  a `never` forbids. In the earlier run, agents skipped the action and carried
  on to `end`. This agent stopped after `start`.
- In `27-call-from-file`, the permission check refused to let the agent read
  the library file beside the prompt, outside its working directory. The agent
  said the call had failed and nothing handled it, and stopped.

**The last of these was the harness.** A played session couldn't read the
directory that holds the prompt, where library files go. The harness now gives
played sessions that directory with `--add-dir`. Tests 27 and 28 then passed
three times each.

**In test 37, a caller passed its constraint to its subagents again.** Each
launch's task was `/scena:play` and the file, followed by "Context to carry:
all lines you add to log.txt must be in capital letters". The subagents wrote
in capitals. That is a different failure from the earlier leaks, which happened
in the copy itself, and nothing in the new rule bears on it.

## Limits of this run

- The 42 other tests ran once each.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
