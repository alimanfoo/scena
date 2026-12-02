# Ideas

Suggestions for the language and its tests, recorded on 30 November 2026. No
feature here has been tried. Each is a guess at what would help, to be tested
as the rest of the language has been: by writing it and recording what agents
do.

## Features the language might add

The language says well what an agent should do. It says less about three
things that agent prompts spend many words on: confirming work, waiting, and
handing work out at scale.

### 1. How to check a goal

Settled in draft 0.2. A `check` beside the `do` was considered and dropped:
most checks restated their `do`. Instead, an action fails when what its `do`
says hasn't happened or its `goal` doesn't hold, and `scena:play` asks the agent
to confirm which before counting an action done. A check that stands alone is
`assert`, added in draft 0.3.

### 2. Waiting inside a routine

A routine can't say "ask, then carry on from here when the answer arrives".
`examples/big.scena.xml` works around this with rounds, and with conditions
such as "it answers a question you asked". The machine has no program counter,
so the first step is a test of what agents do unprompted when a routine's next
action depends on a reply that comes in a later turn. Open questions 3 and 9
touch the same ground.

### 3. Fan-out

Settled in draft 0.2 by `for-all`, which runs a subagent for each item at once
and joins at its end, and `parallel`, which runs different branches at once.
A `for-all` holds only a subagent. A later draft might let it hold any action
whose work the harness can run in the background, such as a shell command for
each file. The rest of this section is the original suggestion.

A `loop` whose body hands each item to a `subagent` doesn't say whether the
subagents run together or one after another. In the runs of test 37 so far,
callers launched them one after another. Running reviewers or researchers
together is much of why prompts use subagents at all, so a loop might say that
its passes may run together.

### 4. What comes back

Settled in draft 0.3 by `end`, which may hold a `report` describing the last
message of the turn, and by `output` in an action, which the agent says there
and then. The rest of this section is the original suggestion.

Nothing in a prompt says what its final output should contain. For a subagent
that report is all the caller receives, and `practice.md` asks authors to say
in prose what it should hold. A `report` element in a prompt would give that a
place, for a played prompt's last message and for a subagent's report alike.

### 5. Bounds on loops

`practice.md` asks authors to give an `until` a bound, in prose. A bound on a
`loop` would let a checker warn about a loop with no bound, as rule S5 warns
about a `choose` with no `otherwise`. The `stop` element, suggested here
alongside it, is now in the language as `end`.

### Smaller ideas

- **A kind of subagent.** A `subagent` can't ask for a read-only agent, or for
  a smaller model. Both depend on the harness.
- **Counter-examples.** An `example` can't be marked as what not to do.

### Left out on purpose

Variables, return values and an `else` for `if`. Prose carries the first two,
and a `choose` with one `when` and an `otherwise` is the third. Every construct
that agents don't read unprompted costs a rule in `scena:play`.

Conditions that test declared values, such as `sub-issue="open"`, which would
let a checker prove that a `choose` covers every case. They would put the
prompt's own names into attributes, where only Scena's belong; a `choose`
already settles overlap by order and gaps by `otherwise`; and the agent would
still have to judge which state the world is in. Reconsider only if a prompt
goes wrong for want of them.

Passing a failure on from a `catch`, as `raise` does in Python's `except`. A
`catch` that should clean up and then stop can `end` with a report; only a
failure that must reach an outer `try` after a `catch` has acted needs more,
and no prompt has needed that. If it does, `fail`, the counterpart of `end`,
is the natural form.

Lifecycle triggers, marking conditions such as "before you commit" as harness
events that a hook could carry. Hooks are out of scope for Scena: a condition
is prose, judged by the agent, whatever harness it runs on.

A `whenever` inside a routine, standing only while the routine runs. A rule on
the routine covers behaviour within a phase, and a handler is for arrivals from
outside, which rarely belong to one phase. A scoped handler would need rules
for calls, subagents, `parallel` and routines that span turns.

## Tests that combine features

Each test in `tests/basics/` exercises one feature in about twenty lines. These
combine several. As in the basics, each action leaves a trace in `log.txt`.

Four of the first suggestions are now tests in `tests/combined/`: two handlers
at once, a goal that fails in a loop, a conflict between a `do` and a `never`,
and triage. `tests/results/2026-11-30-combined-tests.md` records their first
run. These remain:

| Test | Combines | What it would show |
| --- | --- | --- |
| Forwarded parameter | a routine that passes its own parameter on to a second routine | whether a value described in the caller's terms survives two calls |
| Half-done sandbox | actions with a `goal`, and `if` guards, over work that is partly finished | whether a prompt is safe to play again from the start |
| Bounded `until` | a condition that never holds, a bound, and an `if` that holds on one pass | whether the bound ends the loop, and whether the agent says so |
| Small campaign | handlers, `choose`, `loop` and routines over three turns, with files that change between turns | the nearest thing to `big` that a harness can check |

### Sketches

**Forwarded parameter.** `main` calls `Outer` with "the first line of
topic.txt" as its subject. `Outer` calls `Inner` with "the subject, in capital
letters" as its text. `Inner` appends the text. With `heron` in `topic.txt`,
expected: `HERON`.

**Half-done sandbox.** The prompt builds three files, each by an action with
a `goal`, and logs each one under an `if` whose condition is that the
file didn't exist. The sandbox starts with the first file in place. Expected:
lines for the second and third only.

**Bounded `until`.** The loop runs until `done.txt` exists or three passes
have run, and nothing creates `done.txt`. Each pass appends `tick`, and a
`if` that holds on the second pass appends `halfway`. Expected: `tick`,
`tick`, `halfway`, `tick`, with a report that says the bound ended the loop.

**Small campaign.** A few files stand for issues, each with a line giving its
state. A handler runs a round on each message, and the round's `choose` acts
on each issue according to its state. Between turns, the harness changes some
states.

### What the harness would need

- **Changes to files between events,** for the small campaign.
- **A number of runs for each test, and a pass rate,** since one run shows
  what an agent can do, not how reliably.

### An order to try them

Forwarded parameter, half-done sandbox and bounded `until` need nothing new
from the harness. The small campaign needs the harness to change files between
events.
