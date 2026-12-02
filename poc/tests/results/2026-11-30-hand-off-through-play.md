# Hand-off through scena:play, 30 November 2026

Section 4.11 now gives a hand-off in three steps. The caller copies the
subagent's prompt verbatim, root `prompt` element included, to a new file in
a temporary directory, fills in each parameter in the copy, and launches the
subagent with `/scena:play` and the file's path as its whole task. The
subagent then plays its prompt as any program is played. `scena:play` states
the steps:

```xml
<always>To hand work to a subagent, copy its prompt verbatim, root prompt element included, to a new file in a temporary directory. Fill in each parameter in the copy with its value, then launch the subagent with /scena:play and the file's path as its whole task.</always>
```

The four subagent tests ran through `scena:play` on the mid-size model at
medium effort, with the harness's `run` command. In played mode the session
now loads the `scena` plugin, so that its subagents can run `/scena:play`. The
hand-off check confirms that each task is `/scena:play` and a file, and that
the file holds the subagent's prompt, copied and filled in.

| Test | Passed |
| --- | --- |
| 29-subagent-inline | 1 of 1 |
| 30-subagent-from-file | 1 of 1 |
| 36-subagent-parameter | 2 of 2 |
| 37-subagent-loop | 2 of 2 |

## Findings

**Every hand-off followed the three steps.** All eight launches had
`/scena:play` and a file as their whole task, every copy matched its prompt
with the declarations filled in, and every subagent invoked the skill on its
file. The callers put the copies in their session's own scratch directory, and
in test 37 a separate file for each pass of the loop.

**No constraint crossed, and no caller touched a subagent's work.** Each
subagent in tests 29, 30 and 36 wrote its line in lowercase, and those in 37
wrote `painted red` and `painted blue`.

**A probe beforehand showed the mechanism works:** a subagent given the task
`/scena:play` and a file invoked the skill with the file as its argument, read
the file and followed it.

## Limits of this run

- The runs are few.
- A subagent needs the `scena:play` skill where it runs. These sessions loaded
  the plugin with `--plugin-dir`.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
