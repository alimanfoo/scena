# scena:play as prose, 30 November 2026

`scena:play` was a Scena program. It is now prose: a short procedure, then a
list of rules for reading a program. Its three rules, on paths, hand-offs and
the scope of constraints, keep their wording. This run asked whether anything
changed in how agents follow a played program.

All 38 tests ran once through `scena:play`, with the harness's `run` command,
as top-level sessions from the sandbox directory. Every session ran on the
mid-size model, as its stream records, at medium effort.

Every test passed on its files. 36 of 38 passed with the hand-off check as
well.

| Tests | Result |
| --- | --- |
| 01–28, 30–35, 37, 38 | pass |
| 29-subagent-inline | files pass; **hand-off check fails**: two subagents launched, where one was expected |
| 36-subagent-parameter | files pass; **hand-off check fails**: the copy begins with an XML declaration |

## Findings

**The constructs held as they did under the skill written in Scena.** Guards,
choices, loops, scoped content, calls with parameters, handlers across turns,
calls from files and the played program's argument all behaved as in the
played baseline.

**Every hand-off went through `scena:play`, and no constraint crossed.** All
six launches in tests 29, 30, 36 and 37 had `/scena:play` and a file as their
whole task, and every subagent invoked the skill on its file. No caller
changed its subagent's line.

**In test 29, the caller launched its subagent before its copy existed.** It
sent the command that writes the copy and the launch in one response, so they
ran together. The command failed, on a parser error in the permission check,
and the subagent found no file and did nothing. The caller then wrote the copy
again and launched a second subagent, whose hand-off was exact. The rule says
to copy, fill in, "then launch", and that didn't stop the caller sending both
at once. In test 30 the caller also sent a command and its launch in one
response, after the copy was already written.

**In test 36, the copy was exact apart from an XML declaration.** The caller
began its copy with `<?xml version="1.0" encoding="UTF-8"?>`, as the program
file begins. Nothing else differed. The check compares text, so it fails a
copy that is the same document.

## Limits of this run

- Each test ran once, so this doesn't show whether the two hand-off failures
  are more or less common than under the earlier skill.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
