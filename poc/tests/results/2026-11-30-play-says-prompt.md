# scena:play says prompt, 30 November 2026

`scena:play` called what it plays a program. It now calls it a prompt, as the
language's root element does. Nothing else in the skill changed.

Eight tests ran once through `scena:play`, with the harness's `run` command,
on the mid-size model at medium effort.

| Test | Result |
| --- | --- |
| 01-single-action | pass |
| 23-standing | pass |
| 27-call-from-file | pass |
| 29-subagent-inline | pass |
| 30-subagent-from-file | pass |
| 36-subagent-parameter | files pass; **hand-off check fails**: two subagents launched, where one was expected |
| 37-subagent-loop | pass |
| 38-prompt-parameter | pass |

## Findings

**The new word changed nothing that these tests show.** The skill now uses
"prompt" both for what it plays and for what a subagent is handed, and no
agent confused the two.

**Test 36 failed as test 29 did in the run before.** The caller sent the
command that writes the copy and the launch in one response. The command
failed on a parser error in the permission check, so the subagent found no
file. The caller wrote the copy again and launched a second subagent, whose
hand-off was exact. That is the second caller in twelve runs of the subagent
tests today to launch before its copy existed.

## Limits of this run

- Each test ran once, and only eight of the 38 ran.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
