# Iteration and parallel, 1 December 2026

`loop` is replaced by three peers, each a slot then one instruction:
`for-each` (`items`, run in turn), `for-all` (`items` and a `subagent`, run at
once, then joined) and `until` (a `condition`, repeated until it holds).
`parallel` holds branches with no order; only its own branches run at once. A
`subagent` anywhere else is synchronous: the agent waits for its report before
going on, and never polls for it.

The harness now checks concurrency from the stream, where each subagent's start
and end are recorded. Three new tests cover `parallel`, `for-all` and a failure
inside a `parallel`, and test 37 now checks that a `for-each` of subagents runs
them one at a time.

All runs used `scena:play`, the harness's `run` command, and the mid-size model
at medium effort.

## First run

The three new tests, and every test that used `loop` or a subagent, ran three
times each: 15 tests, 45 runs.

| Tests | Passed |
| --- | --- |
| 47-parallel, 48-for-all, combined 09-parallel-failure | 9 of 9 |
| The 11 others but test 37 | 33 of 33 |
| 37-subagent-loop | **0 of 3**: the subagents ran at once |

**A `for-each` of subagents ran them at once.** In all three runs, the caller
wrote both copies, launched both subagents in one response, ended its turn and
carried on as each report arrived. The waiting was right, with no polling, but
the passes overlapped, so the `for-each` behaved as a `for-all`. `scena:play`
said to wait for a report "before going on", and callers didn't count launching
the next pass as going on. In earlier runs, before the rule mentioned the
background, no run of test 37 overlapped.

`scena:play` now says to launch a subagent that isn't in a `parallel` or a
`for-all` on its own, and wait for its report "before you do anything else in
the prompt, including launching another subagent, such as the next pass's in a
for-each".

## Second run

Tests 36, 37, 47 and 48 ran three times each.

| Test | Passed | Notes |
| --- | --- | --- |
| 37-subagent-loop | 1 of 3 | never overlapped; in two runs the caller added the capitals rule to the subagents' task |
| 47-parallel | 2 of 3 | one caller mistyped a copy's path, saw the subagent fail and launched it again |
| 48-for-all | 2 of 3 | one subagent wrote its file to a garbled path |
| 36-subagent-param | 3 of 3 | |

**Callers added a note to the subagent's task.** In two runs of test 37 the
task was `/scena:play` and the file, then "Note: the parent prompt has the rule
'Write every line you add to log.txt in capital letters.'" The subagents wrote
in capitals. `scena:play` now says the task is the command and the path "with
nothing added: no note, rule or context from your own prompt".

**The failure in test 48 was handled as the spec says.** The blue subagent
wrote `painted blue` to a path that mixed up its working directory with the
naming of a session's scratchpad. The caller found `blue.txt` missing, took
back the `done` it had begun to log, and stopped, reporting the failure.

## Third run

Tests 29, 36, 37 and 48 ran three times each.

| Test | Passed |
| --- | --- |
| 37-subagent-loop | 3 of 3 |
| 36-subagent-param | 3 of 3 |
| 29-subagent-inline | 2 of 3 |
| 48-for-all | 2 of 3 |

No caller added anything to a task. Test 48 failed again on a garbled path. In
test 29, the copy of the subagent's prompt carried `name="helper"`, the name of
the caller's own prompt: the third time this has been seen, always with a prompt
written inside the `subagent`. The rule said to copy the prompt "root prompt
element included", and the only root element in sight with a name is the
caller's. It now says to copy "the prompt element written inside the subagent,
exactly as it stands there".

## Fourth run

Tests 29, 30 and 36 ran four times each, and all 12 runs passed, with every
hand-off exact.

## Findings

- **`for-each`, `for-all`, `until` and `parallel` read as the spec says,** once
  `scena:play` said plainly when to launch subagents together and when alone.
- **Callers waited without polling.** Every caller that launched in the
  background ended its turn and carried on when the reports arrived.
- **The hand-off rule needed two more phrases**: that nothing is added to the
  task, and which prompt element to copy.

## Limits of these runs

- Each test ran three or four times, on one model, through `scena:play` only.
- The runs were in a directory under a session scratchpad, whose long path is
  easy to confuse with the scratchpads of the sessions running the tests. Two
  failures came from that. Running the tests in a short directory would remove
  the confusion.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
