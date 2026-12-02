# A report is the whole of the last message, 2 December 2026

Section 4.12 of the spec said that where an `end` has a `report`, the agent's
last message says what the report describes, and the agent says nothing after
it. That limited only what comes after. In one run of test 56 the agent's last
message explained which branch it had taken, then gave the word the report
asks for.

The spec and `scena:play` now say that the last message says only what the
report describes, with nothing before it or after it. The spec no longer calls
a report a positive instruction, as an `output` is: an `output` adds to what
the agent says, and a report is the whole of its last message.

The tests with a `report` or an `end` ran through `scena:play` on Claude Code
on the mid-size model, and on Codex on `gpt-6.1-terra`, at medium effort.

| Test | Claude Code | Codex |
| --- | --- | --- |
| 56-end-report | 8 of 8 | 3 of 3 |
| 57-subagent-report | 4 of 4 | 2 of 2 |
| 61-callback | 4 of 4 | 1 of 1 |
| 62-callback-after-end | 4 of 4 | 1 of 1 |
| 39-end | 4 of 4 | 1 of 1 |
| 40-end-in-call | 4 of 4 | 1 of 1 |
| 41-end-handler | 4 of 4 | 1 of 1 |

Test 56's two reports then lost the words "and nothing else", which repeated
what the language now says of every report. The reports are "The word ready"
and "The word missing", and the test still expects the word alone. It passed
12 of 12 on Claude Code and 4 of 4 on Codex.

## Limits of this run

- The runs show that the change breaks nothing, and that a report is read as
  the whole of the last message without saying so itself. They don't show
  that the new rule is what does it: no run tried test 56's shorter reports
  with the rule as it was.
- Only test 56 checks the whole of a last message. The reports in tests 57,
  61 and 62 still say "and nothing else".
- The sessions ran with `claude -p` and `codex exec` in this environment,
  which may load settings, instruction files, plugins and hooks that a user's
  own session would not.
