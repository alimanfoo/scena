# Actions without a wrapper, 2 December 2026

Of the 213 actions in the proof of concept, 203 hold a `do`, a `goal` or an
`output` and nothing else. These runs tried writing such an action without the
`action` around it. The language keeps the `action`: on Claude Code a `goal`
beside a `do` that stands alone was read as the goal of that `do`, or of the
routine.

Nothing in the language changed. Each form was tried in a copy of the suite
with its schema changed to match, or, for the last form, in the working tree
before it was restored. `scena:play` was as committed unless a row says
otherwise. The runs were on Claude Code on the mid-size model, and on Codex on
`gpt-6.1-terra`, at medium effort.

## The suite

| Form | Claude Code | Codex |
| --- | --- | --- |
| Every lone `do`, `goal` and `output` written alone | 70 of 72 | 72 of 72 |
| Every lone `do` and `output` written alone, each `goal` in an `action` | 71 of 72 | 72 of 72 |

On Claude Code the failures were test 05 in both runs, and test 54 in the
first. Test 54 passed 4 of 6 with every action wrapped and 5 of 6 without, so
its failure is not the form's.

## A goal beside a do

Tests 05 and 06 have a `goal` and then a `do` in one routine. In test 05 the
goal already holds, and in test 06 it doesn't. The counts are of runs on
Claude Code, and include the runs of the suite.

| Form | 05-goal-holds | 06-goal-unmet |
| --- | --- | --- |
| Both in an `action`, as the language has it | 8 of 8 | |
| Both alone | 0 of 9 | 1 of 1 |
| Both alone, with the skill's rule saying that a goal is one instruction | 0 of 8 | 2 of 2 |
| The `goal` in an `action`, the `do` alone | 5 of 11 | 1 of 5 |
| Both alone, with the element named `achieve`, and no rule about it in the skill | 0 of 6 | 1 of 6 |
| Both alone, with the element named `ensure` | 12 of 12 | 14 of 14 |

Ten of the runs with `ensure` had no rule about it in the skill, and all
passed.

## Findings

**A `do` or an `output` alone was read as before.** With every lone action
unwrapped, the suite's only failures on Claude Code were test 05 and the
unsteady test 54, and Codex passed every test.

**A `goal` alone took the `do` beside it as its means.** In test 05 the agent
found that the goal held and didn't run the `do`. One run said that "the
prompt treats that step as the way to bring the goal about". Rewording the
skill's rule made no difference.

**An `action` around the goal alone didn't separate them.** With the goal
wrapped and the `do` alone, the agent still read the `do` as the goal's. In
test 06 it appended C, found no line B, and reported that the routine had
failed. What separates a goal from the `do` after it is that both are
actions, side by side.

**The reading follows the word, not its part of speech.** `achieve`, a verb,
was read as `goal` was. `ensure` was read as one instruction, and the agent
brought the state about each time, with or without a rule in the skill. A
person may read `ensure` as a check, which is what it is in Eiffel.

**Codex read every form it met as intended.**

## Other names tried the same day

`say` in place of `output` made no difference to when an output is said. In
test 55's shape the agent said `heron` before the work in 8 of 12 runs with
`say` and 4 of 8 with `output`. With either name it composed a described
output and didn't recite the description, in 6 runs of 6.

## Limits of this run

- The runs are few, and the goal beside a `do` was tried in one shape of
  routine.
- The suite never ran with `ensure`, and Codex never met `ensure` or
  `achieve`.
- Codex had no scena plugin installed, so its subagents worked from the
  prompt file alone.
- The sessions ran with `claude -p` and `codex exec` in this environment,
  which may load settings, instruction files, plugins and hooks that a user's
  own session would not.
