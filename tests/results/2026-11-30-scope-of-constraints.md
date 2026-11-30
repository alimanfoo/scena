# Scope of constraints, 30 November 2026

In the played baseline on a mid-size model, the caller in test 36 handed its
prompt over exactly, then uppercased its subagent's line afterwards, to
satisfy its own capitals rule. It did so in both runs on that model.

Section 4.7 used to say that "a constraint therefore holds wherever the work it
governs goes". It now says what a constraint governs: the actions of the
prompt that holds it, and those of any routine called from within it. A
subagent's work, and what it produces, belongs to the subagent's own prompt.
`scena:play` says the same:

```xml
<always>Apply each context, always and never to the actions of the prompt that holds it. A subagent's work, and what it produces, belongs to the subagent's own prompt.</always>
```

Test 17 was also reworded. Its `do` read "Append the line item: followed by
the line's text", which the mid-size model read with no space after the colon.
It now reads "Append a line to log.txt that says item, a space, then the line's
text".

The tests ran through `scena:play` on the mid-size model at medium effort,
with the harness's `run` command, which also checks each hand-off to a
subagent against section 4.11.

| Test | Passed | Notes |
| --- | --- | --- |
| 36-subagent-parameter | 3 of 3 on the log; 2 of 3 with the hand-off check | no caller changed its subagent's line; one hand-off lost its tags |
| 37-subagent-loop | 2 of 2 | every hand-off exact |
| 29-subagent-inline | 1 of 1 | hand-off exact, without the outer `<prompt>` tags |
| 30-subagent-from-file | 1 of 1 | hand-off exact |
| 17-for-each | 2 of 2 | |
| 22-always-scoped | 1 of 1 | |

## Findings

**Saying what a constraint governs stopped the caller enforcing it on its
subagent's work.** No caller in test 36 touched the subagent's `Lark`, where
both earlier runs on this model uppercased it. Scope within one prompt still
held (test 22).

**One hand-off passed the prompt's text with its tags stripped:** "Lark / Your
working directory is … / Append the word to log.txt, as a line of its own".
Nothing was added or reworded, but the structure was lost, including what
marked `Lark` as the value of a parameter. The subagent still wrote `Lark`.

**Test 17 passes with the clearer wording.**

## Limits of this run

- The runs are few.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
