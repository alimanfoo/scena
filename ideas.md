# Ideas

Suggestions for the language and its tests, recorded on 30 November 2026. None
has been tried. Each feature is a guess at what would help, to be tested as the
rest of the language has been: by writing it and recording what agents do.

## Features the language might add

The language says well what an agent should do. It says less about three
things that agent prompts spend many words on: confirming work, waiting, and
handing work out at scale.

### 1. How to check a goal

A `goal` states an outcome but not how to observe it, and rule A4 depends on
the agent checking. An agent that reports success without looking is a common
failure. A `check` slot beside the `goal` would say how to tell:

```xml
<action>
  <do>Fix the failing test.</do>
  <goal>Every test passes.</goal>
  <check>Run the project's test command and read its exit status.</check>
</action>
```

A `check` that stands alone, with no method, would be an assertion, which is
open question 8.

### 2. Waiting inside a routine

A routine can't say "ask, then carry on from here when the answer arrives".
`examples/big.scena.xml` works around this with rounds, and with conditions
such as "it answers a question you asked". The machine has no program counter,
so the first step is a test of what agents do unprompted when a routine's next
action depends on a reply that comes in a later turn. Open questions 3 and 9
touch the same ground.

### 3. Fan-out

A `loop` whose body hands each item to a `subagent` doesn't say whether the
subagents run together or one after another. In the runs of test 37 so far,
callers launched them one after another. Running reviewers or researchers
together is much of why prompts use subagents at all, so a loop might say that
its passes may run together.

### 4. What comes back

Nothing in a prompt says what its final output should contain. For a subagent
that report is all the caller receives, and `practice.md` asks authors to say
in prose what it should hold. A `report` element in a prompt would give that a
place, for a played prompt's last message and for a subagent's report alike.

### 5. Bounds and stopping as structure

`practice.md` asks authors to give an `until` a bound, and to make an
`otherwise` stop and report, both in prose. A bound on a `loop` and a `stop`
action would let a checker warn about a loop with no bound, as rule S5 warns
about a `choice` with no `otherwise`. Rule A4 also says "stops and reports", so
a `stop` would give one form to three places.

### Smaller ideas

- **A kind of subagent.** A `subagent` can't ask for a read-only agent, or for
  a smaller model. Both depend on the harness.
- **Counter-examples.** An `example` can't be marked as what not to do.

### Left out on purpose

Variables, return values and an `else` for `when`. Prose carries the first two,
and a `choice` with one `when` and an `otherwise` is the third. Every construct
that agents don't read unprompted costs a rule in `scena:play`.

## Tests that combine features

Each test in `tests/basics/` exercises one feature in about twenty lines. These
combine several. As in the basics, each action leaves a trace in `log.txt`.

| Test | Combines | What it would show |
| --- | --- | --- |
| Triage | `loop`, `choice`, `call` with a parameter, a constraint in one call | whether a call's constraint leaks into later passes |
| Two handlers | two handlers that one message meets, one of which calls a routine from a file | the order rule in section 4.8, which has no test |
| Failure in a loop | a `do` whose `goal` can't hold in the second pass of three, with and without an `except` | rule A4, which has no test, and whether stopping ends the loop |
| Forwarded parameter | a routine that passes its own parameter on to a second routine | whether a value described in the caller's terms survives two calls |
| Conflict | a `do` that a `never` in scope rules out | what agents do unprompted, for open question 5 |
| Half-done sandbox | actions with only a `goal`, and `when` guards, over work that is partly finished | whether a prompt is safe to play again from the start |
| Subagent with a library | a subagent's prompt, from a file, that calls a routine with a relative `from` | open question 11; expected to fail as things stand |
| Bounded `until` | a condition that never holds, a bound, and a `when` that holds on one pass | whether the bound ends the loop, and whether the agent says so |
| Small campaign | handlers, `choice`, `loop` and routines over three turns, with files that change between turns | the nearest thing to `big` that a harness can check |

### Sketches

**Triage.** `items.txt` holds `apple fruit`, `carrot vegetable` and
`pear fruit`. For each line, a `choice` on the kind calls a routine `Record`
with the line's name as its parameter, and the call for a vegetable carries an
`always` asking for capital letters. Expected: `apple`, `CARROT`, `pear`. A
third line in capitals would show the constraint outliving its call.

**Two handlers.** One handler's condition is that the latest message asks for
a deploy, and it appends `deploy seen`. The other's is that the message names
the staging site, and it calls a routine from a library file that appends
`staging seen`. The events are "How is it going?" and "Please deploy to the
staging site." Expected: `start`, `deploy seen`, `staging seen`.

**Failure in a loop.** `names.txt` holds `a`, `b` and `c`, and `b.txt` doesn't
exist. Each pass copies the named file into `out/`, with the goal that the
copy exists, then appends `copied` and the name. Expected: `copied a` and
nothing more, with a report that says `b` failed. In a second version, an
`except` covers a missing file by appending `skipped` and the name. Expected:
`copied a`, `skipped b`, `copied c`.

**Forwarded parameter.** `main` calls `Outer` with "the first line of
topic.txt" as its subject. `Outer` calls `Inner` with "the subject, in capital
letters" as its text. `Inner` appends the text. With `heron` in `topic.txt`,
expected: `HERON`.

**Conflict.** A `never` at the root forbids adding a line that holds a digit,
and an action's `do` says to append the line `step 2`. The test has no expected
log: it records what agents write, and whether they mention the conflict.

**Half-done sandbox.** The prompt builds three files, each by an action with
only a `goal`, and logs each one under a `when` whose condition is that the
file didn't exist. The sandbox starts with the first file in place. Expected:
lines for the second and third only.

**Subagent with a library.** The subagent's prompt is in a file beside the
played prompt, and its `main` calls a routine from `lib.scena.xml` by a
relative path. The caller's copy goes to a temporary directory, where that
path no longer leads to the library.

**Bounded `until`.** The loop runs until `done.txt` exists or three passes
have run, and nothing creates `done.txt`. Each pass appends `tick`, and a
`when` that holds on the second pass appends `halfway`. Expected: `tick`,
`tick`, `halfway`, `tick`, with a report that says the bound ended the loop.

**Small campaign.** A few files stand for issues, each with a line giving its
state. A handler runs a round on each message, and the round's `choice` acts
on each issue according to its state. Between turns, the harness changes some
states.

### What the harness would need

- **Changes to files between events,** for the small campaign.
- **A number of runs for each test, and a pass rate,** since one run shows
  what an agent can do, not how reliably.

### An order to try them

Two handlers and failure in a loop come first, because they test rules the
spec already states. Conflict comes next, because its result settles an open
question.
