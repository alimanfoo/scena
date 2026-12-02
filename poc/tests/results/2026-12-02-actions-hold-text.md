# Actions hold their text, 2 December 2026

The language took up the second form that `2026-12-02-text-actions.md`
records. An `action` holds its text, with any `example` elements among it, and
its wording says whether it gives an order or asks for a state. `do` and
`goal` are gone, and an action holds no `context`. An `output` is an
instruction of its own, beside the actions of its routine.

- The schema, and sections 1, 3 and 4.1 of the spec, say so. Section 1.1's
  rule that an element holds text or elements, never both, now has the action
  as its one exception. Rules A1 to A4 are stated for an action that gives an
  order, an action that asks for a state, and an `output`. Rule S14 is new: an
  action holds some text, which the schema can no longer check.
- `scena:play` changed in three rules: where an action's text asks for a
  state, the agent brings it about, and does nothing if it already holds.
- `practice.md` says to word an action as an order or as the state wanted, and
  to give each step an action of its own.
- Every prompt was rewritten. Each of the seven goals became an action that
  begins "Make sure". Test 50, of an action's context, was removed.

Every test then ran three times on each harness: on Claude Code with the
harness's `run` command and `--play`, on the mid-size model, and on Codex with
`tests/codex_runner.py`, on `gpt-6.1-terra`, both at medium effort.

| Harness | Runs passed | Tests that passed every run |
| --- | --- | --- |
| Claude Code | 211 of 213 | 69 of 71 |
| Codex | 213 of 213 | 71 of 71 |

On Claude Code, tests 47 and 56 each failed one run of three. Each then ran
eight more times in the old form and in the new.

| Test, on Claude Code | Old form | New form |
| --- | --- | --- |
| 47-parallel | 8 of 8 | 9 of 11 |
| 56-end-report | 8 of 8 | 10 of 11 |

The counts for the new form include the three runs of the suite.

## Findings

**The new form read as the old did, on both harnesses.** The tests of a state
that already holds, of one that doesn't, and of outputs in order passed every
run.

**Test 47's order could be read two ways.** It said "Write the line meanwhile
to notes.txt", and in both failures the agent wrote `the line meanwhile`,
taking "meanwhile" as "in the meantime". The words were the same in the old
form, where the test hadn't failed, so the form may make that reading a little
likelier, or the two failures may be chance. The order now says "Write one
line to notes.txt, which says otter", and the test passed 10 of 10 on Claude
Code and 3 of 3 on Codex. Test 61 has the same sentence about `log.txt`, and
has not failed.

**Test 56 failed once, for no reason found.** The agent's last message
explained itself before the word `missing`, where the report asks for the word
and nothing else. It passed 10 of 11 in the new form.

## Limits of this run

- Three runs of a test show that it isn't badly unsteady, and little more.
- "Make sure" is one wording, and the goals are seven. No run tried a state
  asked for another way, or an order that happens to describe a state.
- A tool can no longer tell an order from a goal, and no run measures what
  that costs an author.
- Codex had no scena plugin installed, so its subagents worked from the
  prompt file alone.
- The sessions ran with `claude -p` and `codex exec` in this environment,
  which may load settings, instruction files, plugins and hooks that a user's
  own session would not.
