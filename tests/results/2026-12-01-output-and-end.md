# Output and end, 1 December 2026

An action may now hold an `output` in place of a `do` or `goal`: something the
agent says in its turn output there and then. It is a positive instruction,
and doesn't stop the agent saying anything else. `stop` is renamed `end`, and
may hold a `report`, then any `example` elements. The report describes the
agent's last message of the turn: what the user reads at the end of a played
prompt's turn, and what a subagent's caller receives. Where work ends without
a report, the last message is the agent's own to choose. Open question 10, on
output and reporting, is closed.

The harness gains two checks from the stream: `said`, text the agent says in
its own turn output before some later tool call, and `final`, a pattern its
last message must match.

Tests 39 to 41 are renamed for `end`. Three are new: 55 has an `output`
before a `do`; 56 reaches an `end` in an `otherwise` whose report asks for the
word missing and nothing else, with an action after the `choose` that must
not run; 57 has a subagent whose prompt is only an `end` reporting a code
word, which the caller appends to `log.txt`.

The tests ran through `scena:play`, with the harness's `run` command, on the
mid-size model at medium effort.

| Test | Passed |
| --- | --- |
| 55-output | 3 of 3 |
| 56-end-report | 3 of 3 |
| 57-subagent-report | 3 of 3 |
| 39-end | 1 of 1 |
| 40-end-in-call | 1 of 1 |
| 41-end-handler | 1 of 1 |
| 42-failure-unhandled | 1 of 1 |

## Findings

**An output was said there and then.** In every run of test 55 the agent said
`heron` as a message of its own, then ran the next action.

**A report set the last message exactly.** Every run of test 56 ended with the
single word `missing`, and none ran the action after the `choose`.

**A subagent's report reached its caller.** In every run of test 57 the
subagent reported `Wren` and the caller wrote it to `log.txt`. In one run the
caller's own last message was also just `Wren`; it has no report of its own,
so its last message was free, but the subagent's "and nothing else" may have
shaped it.

## Limits of this run

- The runs are few.
- No test covers a report in a handler's `end`, or an `example` in an `end`.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
