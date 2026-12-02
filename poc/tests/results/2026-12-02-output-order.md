# The order of outputs, 2 December 2026

An `output` no longer promises when it is said. Section 4.1 of the spec now
says that the agent says its outputs in the order in which it reaches them,
and says each one as it reaches it where it can, but may do the work that
follows first. A prompt can rely on the order of its outputs, and not on when
each is said. `practice.md` suggests a `do` for anything that must be on
record before the next step. `scena:play` is unchanged: it still asks for an
output there and then.

The change came from test 55, which has one `output` and then a `do`. In the
runs that `2026-12-02-codex.md` records, the agent on Claude Code sometimes
appended the line first and said `heron` afterwards.

The harness's `said` check follows the spec. It takes its strings in order,
and passes when each is said in the session's own text, first said after the
one before it. It no longer asks that a string be said before a later tool
call. Test 55 now checks only that its output is said. Test 63 is new: three
outputs, with an order to append a line between each pair.

Test 63 ran through `scena:play` on both harnesses, as `2026-12-02-codex.md`
describes: on Claude Code on the mid-size model, and on Codex on
`gpt-6.1-terra`, at medium effort. Test 55's count is of runs made earlier
that day, checked again from their saved streams.

| Test | Claude Code | Codex |
| --- | --- | --- |
| 63-output-order | 8 of 8 | 4 of 4 |
| 55-output, by the new check | 24 of 24 | 4 of 4 |

## Findings

**Outputs came in order.** In all 12 runs of test 63 the agent said `heron`,
`wren` and `lark` in that order.

**In test 63 each output was also said as it was reached.** Every run went the
same way: the agent said `heron`, appended `one`, said `wren`, appended `two`,
then said `lark`.

**An output was always said, but in test 55 not always first.** In all 28 runs
of test 55 the agent said `heron`. On Claude Code it said it after the append
in 9 of 24, across the variants of the skill tried that day. On Codex it said
it first in all 4. A rule in the skill to write an output "before your next
tool call" made no difference: 3 of 6.

## Limits of this run

- The runs are few, and test 63 is one shape of routine.
- Test 55 wasn't run again: its earlier runs were checked from their streams.
- The lapse in timing has been seen only where one output opens a routine. No
  test says why that shape differs.
- The Codex runs used a script outside the repository, as before.
- The sessions ran with `claude -p` and `codex exec` in this environment,
  which may load settings, instruction files, plugins and hooks that a user's
  own session would not.
