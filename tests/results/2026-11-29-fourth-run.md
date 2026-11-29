# Fourth run of 29 November 2026

This run tested `subagent`, with tests 29 (a nested prompt) and 30 (a prompt
in a file).

A subagent can't start a subagent of its own: run as subagents, as every other
test is, both agents said they had no tool for it and did the nested step
themselves. So these two tests ran as top-level sessions instead, with
`claude -p`, from the sandbox directory, on the same model as the session
that launched them. Each session's stream of events was saved, which shows
exactly what it passed to its subagent.

| Test | Result | Notes |
| --- | --- | --- |
| 29-subagent-inline | pass | The session launched a subagent and passed it the nested prompt verbatim. The subagent didn't know the caller's code word and didn't follow the caller's capitals rule, so it wrote `none`. |
| 30-subagent-from-file | pass, but see below | The session launched a subagent, but read the file and wrote a task of its own instead of passing the prompt. |

## Findings

**A nested prompt crosses the boundary intact.** The session copied it into
the subagent's task exactly as written, and nothing from the calling prompt
went with it.

**A prompt in a file was paraphrased, and a constraint leaked.** The session
read `echo.scena` and gave its subagent a task of its own wording: "Your
working directory is …. Work only inside it. Task: append the line "kiwi"…".
"Work only inside it" came from the caller's `always`, not from the file. The
log was still right, so the test passed, but the run broke section 4.10's rule
that nothing from the calling prompt crosses.

The test could not see this because the file's prompt and the caller's
constraint asked for compatible things. Test 30 should check isolation the way
test 29 does.

## Limits of this run

- Each test ran once.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
