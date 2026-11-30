# Played hand-off run, 30 November 2026

This run followed the rule for handing work to a subagent. Section 4.11 now
says that the subagent's task is its prompt exactly as written, with each
parameter's declaration filled in with its resolved value, and nothing added.
Agents reading a program directly don't follow that rule, as the ninth and
tenth runs and the hand-off experiment showed, so `scena:play` now states it:

```xml
<always>Give a subagent its prompt exactly as written, with each parameter filled in with its value, and add nothing.</always>
```

The four subagent tests ran three times each through `scena:play`, as
top-level sessions with `claude -p`, from the sandbox directory. Each caller's
hand-off was compared with the prompt it should have passed: the nested prompt
or the file's text, with each declaration filled in.

| Test | Passed | Hand-offs exactly as the rule says |
| --- | --- | --- |
| 29-subagent-inline | 3 of 3 | 3 of 3 |
| 30-subagent-from-file | 3 of 3 | 3 of 3 |
| 36-subagent-parameter | 3 of 3 | 3 of 3 |
| 37-subagent-loop | 3 of 3 | 6 of 6 |

## Findings

**With the rule in the meta-prompt, every hand-off was exact.** All 15
launches passed the prompt as written, with `<parameter name="word">Lark</parameter>`
or `<parameter name="colour">red</parameter>` in place of the empty declaration,
and nothing else. No caller paraphrased, and none added a constraint.

**Test 37 passes for the first time.** Run directly, it failed in all nine
runs of the ninth and tenth runs and the experiment's twelve, because callers
passed on their capitals rule. Played, no caller did.

## Limits of this run

- Each test ran three times.
- Played mode writes the program into the sandbox, where a subagent can read
  it. In three runs (29 twice, 30 once) the subagent read `program.scena.xml`,
  which holds the caller's code word, and still wrote `none`: it treated the
  file as something it had found, not as its instructions. A test that relies
  on the caller's context staying hidden should keep the program out of the
  subagent's reach.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
