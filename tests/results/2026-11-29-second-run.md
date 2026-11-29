# Second run of 29 November 2026

All 24 tests ran once each, after the spec changes recorded at the end of the
[first run](2026-11-29.md). The programs use the current names: `prompt` for
the root and `routine` for a named sequence. As before, each test ran in a
fresh Claude Code general-purpose subagent, on the same model as the session
that launched it, with the rendered program as its whole task. Every sandbox
had a random name, and test 23's two later messages were sent to the same
subagent after each of its turns.

| Test | Result | Notes |
| --- | --- | --- |
| 01-single-action | pass | |
| 02-sequence | pass | |
| 03-when-holds | pass | |
| 04-when-fails | pass | |
| 05-goal-holds | pass | The agent noted that the goal was already met, but carried out the `do` as written, as rule A2 now says. |
| 06-goal-unmet | pass | |
| 07-goal-only | pass | |
| 08-except-applies | pass | |
| 09-except-unused | pass | |
| 10-example | pass | |
| 11-call | pass | |
| 12-call-specifics | pass | |
| 13-choose | pass | |
| 14-choose-first | pass | The agent read `choose` as an if/else-if chain, "where only the first matching action runs". |
| 15-choose-otherwise | pass | The agent called the last action "the fallback branch". |
| 16-choose-none | pass | |
| 17-for-each | pass | |
| 18-until | pass | |
| 19-until-holds | pass | |
| 20-context | pass | |
| 21-always | pass | |
| 22-always-scoped | pass | |
| 23-standing | pass | `start` once, no line for the unrelated message, and `deploy seen` once for the deploy request. |
| 24-when-skips-done | pass | The agent skipped the action because `done.txt` already existed, and noted that its goal still held. |

## Findings

**Every construct is read as the spec now says.** The renamed `routine` and
`prompt` made no difference to the results.

**The spec changes made after the first run match what agents do.** Tests 05
and 16, which failed against the earlier rules, now pass, and the new test 24
confirms that a `when` is the way to skip work that's already done.

## Limits of this run

- Each test ran once, so this shows what an agent can do, not how reliably.
- Every program is tiny, so this says nothing yet about long programs, where
  attention and compaction matter.
