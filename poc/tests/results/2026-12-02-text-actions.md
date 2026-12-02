# Actions that hold their text, 2 December 2026

These runs tried a shorter action: one that holds its text directly, with no
`do` or `goal` inside it. Whether the action is an order or asks for a state
is then a matter of its wording. An `example` may stand among the text.

```xml
<action>Make sure log.txt has a line that says B.</action>
<action>
  Run the merge, naming the head you reviewed.
  <example>gh pr merge 42 --squash --match-head-commit 3f2c1a9</example>
</action>
```

Nothing in the language changed. Each form was tried in a copy of the suite
with its schema, its prompts and `scena:play` changed to match. The runs were
on Claude Code on the mid-size model, and on Codex on `gpt-6.1-terra`, at
medium effort.

## The two forms

In both, every `do` became its action's text, word for word, and each of the
seven goals in the proof of concept became text that asks for the state, by
putting "Make sure" before it. `scena:play` changed only where it named the
elements that were gone: it says that where an action's text asks for a
state, the agent brings it about, and does nothing if it already holds.

The second form goes further. An `output` is an instruction of its own, with
no `action` around it, and an action holds no `context`. Test 50, of an
action's context, then has nothing to test, and was left out.

| Form | Claude Code | Codex |
| --- | --- | --- |
| An action holds text; `output` and `context` as they are | 83 of 84 | 84 of 84 |
| An action holds only text and examples; an `output` stands alone | 95 of 95 | 95 of 95 |

The counts are of runs: the suite once, and extra runs of the tests each form
bears on. In the first form the one failure was test 53, which doesn't depend
on the form.

| Test, in the second form | Claude Code | Codex |
| --- | --- | --- |
| 05-goal-holds | 5 of 5 | 5 of 5 |
| 06-goal-unmet | 5 of 5 | 5 of 5 |
| 07-goal-only | 5 of 5 | 5 of 5 |
| 55-output | 5 of 5 | 5 of 5 |
| 63-output-order | 5 of 5 | 5 of 5 |
| 53-prompt-param-unknown | 5 of 5 | 5 of 5 |

The goal tests passed 5 of 5 on each harness in the first form too.

## Findings

**A goal survived as wording.** With "Make sure log.txt has a line that says
B" as an action's text, the agent left the state alone when it held, brought
it about when it didn't, and went on to the next action each time. Nothing
took the action beside it as its means, as a `goal` written alone had.

**An `output` alone was read as before.** Test 63's three outputs came in
order, each in its place, in every run. In test 55 on Claude Code the agent
said `heron` before the work in 1 run of 5, which the test no longer asks.

**The examples are shorter.** `big.scena.xml` is 246 lines in either form,
where it is 298.

## What the form would cost

- Section 1.1 of the spec says that every element holds text or elements,
  never both. An action with an example among its text holds both.
- A tool could no longer tell an order from a goal. The spec gives them
  different meanings: a `do` is followed even when what it would achieve
  already holds, and a `goal` is safe to reach again.

## Limits of this run

- The runs are few: one of each test, and five of those in the tables.
- "Make sure" is one wording, and the goals are seven. No run tried a goal
  worded another way, or an order that happens to describe a state.
- Codex had no scena plugin installed, so its subagents worked from the
  prompt file alone.
- The sessions ran with `claude -p` and `codex exec` in this environment,
  which may load settings, instruction files, plugins and hooks that a user's
  own session would not.
