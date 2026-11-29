# Scena

Draft 0.1, 29 November 2026.

Scena is a language for prompts. Its interpreter is a language model running
in an agent harness, such as Claude Code or Codex. A Scena program is the
prompt itself: nothing compiles or transforms it. XML gives the structure, which
a schema and a checker can verify, and prose carries the substance, which the
model follows.

The language has three aims:

- a person can read a program and see its logic;
- an agent can follow a program as written;
- a tool can check a program's structure before any agent runs it.

This document defines the language. The schema, `scena.rnc`, is the
authority on syntax. `zanni`, the command-line tool, will check programs against
the schema and the static rules in section 3.2. The examples in `examples/` show
the language applied to two prompts from the dream plugin.

## 1. Reading a program

### 1.1 Text or elements

Every element holds either text or elements, never both. Text appears only in
the leaves of the tree, so a program's shape is regular:

```
structures  →  actions  →  slots  →  text
```

### 1.2 A tag and its text read as a sentence

The text of an element completes its tag. Each kind of element therefore takes
one grammatical form, and an author always knows what to write in it.

| Element    | Write                                     | Reads as                                      |
| ---------- | ----------------------------------------- | --------------------------------------------- |
| `when`     | a clause stating a situation              | "when _you make a change_"                    |
| `do`       | one or more imperative sentences          | "do: _Trace it._"                             |
| `goal`     | a statement of an observable state        | "goal: _Every check passes._"                 |
| `example`  | a concrete instance                       | "example: _gh pr merge 42 …_"                 |
| `except`   | a sentence beginning "When …"             | "except: _When the head has moved, …_"        |
| `for-each` | a noun phrase naming the items            | "for each _sub-issue in the campaign_"        |
| `until`    | a clause stating when to stop             | "until _every check passes_"                  |
| `context`  | statements of fact                        | "context: _You share one GitHub account._"    |
| `always`   | an imperative constraint                  | "always: _Keep your turn output brief._"      |

### 1.3 Characters in text

Text is XML character data, so `<` and `&` must be written as `&lt;` and
`&amp;`. See open question 6.4.

## 2. The machine

Scena has no runtime of its own. Its programs run on a coding agent, and
this section names the parts of that machine that the semantics rely on. The
dream plugin's guide to agent mechanics describes them in full.

1. **The context is the only state.** The model conditions only on its context.
   It sees the world, such as files and GitHub, only through what tool results
   report.
2. **A turn begins with an input and ends with a response that holds no tool
   call.** Within a turn, each tool result leads to another request.
3. **Events are whatever enters the context.** An input starts a turn: a user
   message, a notification, or text that a hook adds. A tool result arrives
   within a turn. The model's own output is also new content.
4. **Output is not deterministic.** Many outputs can satisfy one instruction.
5. **There is no program counter.** The agent knows where it is in a program
   only from what the context shows, including its own earlier output.
6. **Text lasts while it is in the context.** Compaction can remove or summarise
   earlier content. A harness may keep only part of an invoked prompt.
7. **A fresh subagent starts with a context of its own.** It holds none of the
   parent's conversation, only what its task passes it.

## 3. Programs

### 3.1 Elements

| Element     | Holds    | Role                                                    |
| ----------- | -------- | ------------------------------------------------------- |
| `prompt`    | elements | the root                                                |
| `routine`   | elements | a named sequence; `main` is the entry point             |
| `choose`    | elements | selection: the first action that applies                |
| `loop`      | elements | iteration, by a `for-each` or an `until` slot           |
| `action`    | elements | the unit of behaviour                                   |
| `context`   | text     | facts that inform the elements in scope                 |
| `always`    | text     | constraints that shape every action in scope            |
| slots       | text     | `when`, `do`, `goal`, `example`, `except`, `for-each`, `until` |

The root holds scoped content first, then routines and standing actions in
any order. Any element that holds elements may begin with scoped content. An
action's slots come in the order `when`, `do`, `goal`, `example`, `except`, and
an action has a `do`, a `goal` or both.

### 3.2 Static rules

The schema checks structure. A checker should also apply these rules, which the
schema cannot express.

| Rule | Severity |
| ---- | -------- |
| S1. Every `do` with a `routine` attribute names a routine in the program. | error |
| S2. Routine names are unique. | error |
| S3. At most one routine is named `main`. | error |
| S4. Every standing action has a `when`. | error |
| S5. A `do` without a `routine` attribute has text. | error |
| S6. Every routine other than `main` is named by some `do`. | warning |
| S7. In a `choose`, only the last action lacks a `when`. An action after one that lacks a `when` can never be chosen. | error |
| S8. A `choose` whose last action has a `when` has no otherwise, so it does nothing when no action applies. | warning |
| S9. A routine that can reach itself through calls may not terminate. | warning |

### 3.3 Review rules

These rules need a reader's judgment.

- `context` holds facts, not instructions.
- A `goal` states a state of the world that could be observed, not an activity.
  "The checks pass" is a goal; "Run the checks" is a `do`.
- A `when` states a situation, not an instruction.
- An `until` gives a bound, such as a number of attempts.
- An action is written with a `do`, as an instruction, or with a `goal`, as a
  task. Give it both only when stating the outcome helps the agent check or
  adapt its method.
- An action that should not repeat work already done says so in its `when`.
- A reason for an instruction follows it in the same `do`.

## 4. Meaning

### 4.1 Actions

An action specifies one piece of the agent's behaviour, which the agent carries
out by generating tool calls, turn output or both. An action means a set of
acceptable outcomes, not one particular output.

- `when` is the situation in which the action applies.
- `do` is the method: what to do, or a routine to follow.
- `goal` is the state that the action achieves.
- `example` illustrates the output or the situation.
- `except` gives a case in which the action differs.

**A1. An action applies when its `when` holds.** An action without a `when`
applies wherever it is reached.

**A2. To carry out an action with a `do`, the agent follows the `do`, whether or
not its `goal` already holds.** Agents follow the instructions in a `do`
literally, so a goal never turns a `do` off. A `goal` beside a `do` says what
the action is for: the agent works towards it if the method runs into trouble,
and checks it afterwards by rule A5. **To carry out an action with only a
`goal`, the agent brings the goal about by its own method,** within the
constraints in scope. When the goal already holds, there is nothing to do. When
an `except` describes the situation, the agent follows the `except` instead,
for the part of the action it covers.

**A3. An action with a `do` is one generative step. An action with only a
`goal` is a task.** The agent forms its own steps for a task, which may take
several turns.

**A4. An action runs at most once each time it is reached.** Repetition is
written as a `loop`.

**A5. When an action's `goal` doesn't hold after the action, the agent doesn't
carry on as if it did.** The agent stops and reports what happened, unless an
`except` covers the case. This rule is provisional; see open question 6.2.

### 4.2 Calls

A `do` with a `routine` attribute calls that routine. The meaning of a call
is the routine's body, put in place of the call. That is Algol 60's copy rule,
which is how a reader naturally follows a reference. Text in the calling `do`
gives the specifics for that call, which the routine's text refers to. When
the routine finishes, the program continues after the calling action.

### 4.3 Routines

A routine is a named sequence. Its children are considered in order, each one
once, when the sequence reaches it.

The routine named `main` runs when the agent reads the prompt. Every other
routine runs only when a `do` calls it.

### 4.4 Choice

A `choose` carries out the first of its actions whose `when` holds. A final
action without a `when` is the otherwise. When no action is selected, the
`choose` does nothing, and the routine continues after it. Give a `choose` an
otherwise when doing nothing is not acceptable, such as an action that stops and
reports.

Actions with `when` placed directly in a sequence are independent: each one
that applies is carried out. A `choose` is for alternatives, of which exactly
one applies.

### 4.5 Iteration

A `loop` with a `for-each` carries out its body once for each item that the
`for-each` names. The agent takes the items in any order, unless the text gives
one.

A `loop` with an `until` checks its condition before each pass. It ends once the
condition holds, so if the condition already holds, the body never runs.

### 4.6 Scoped content

`context` and `always` apply within the element that holds them. That includes
any routine called from within it, for the duration of the call. A
constraint therefore holds wherever the work it governs goes.

Scope tells the agent what is relevant. It cannot hide anything: the model sees
everything in its context. A real boundary exists only at a subagent, which
receives no scoped content unless its task passes it.

### 4.7 Standing actions

An action outside any structure is a standing action. It is installed when the
agent reads the prompt, and from then on the agent considers it whenever new
content enters the context: an input, a tool result or the agent's own output.
It applies by rule A1.

A standing action fires once for each arrival of what its `when` describes, and
not again for the same arrival. So state its `when` as something that arrives,
such as a reply or a tool result, rather than as a state that stays true. A
standing action with only a `goal` is the exception: it is safe to consider
again and again, because once its goal holds there is nothing to do.

When several standing actions apply at once, each is carried out, in the order
in which they appear in the program. This rule is provisional; see open question
6.6.

### 4.8 Reading a prompt

When the agent reads a prompt, it:

1. takes in the scoped content at the root;
2. installs the standing actions;
3. runs `main`, if there is one.

The immediate work of the turn ends when `main` completes and no standing action
applies.

### 4.9 Lifetime and placement

Scoped content and standing actions last as long as their text stays in the
context. Because a harness may keep only the start of an invoked prompt after
compaction, place them before long routines. Content meant to last a whole
session belongs in an instruction file or a hook.

## 5. Lineage

| Construct | Source |
| --- | --- |
| Action as a set of acceptable outcomes | Morgan, _Programming from Specifications_: specification statements |
| `goal` | Hoare logic: postconditions; Eiffel: `ensure` |
| `when` as the guard of an action | Dijkstra: guarded commands |
| Goal-only actions, safe to re-run | make: up-to-date checks; Kubernetes: level-triggered reconciliation |
| Calls | Algol 60: the copy rule |
| `main` | C and Python: the entry point |
| `routine`, `choose`, `loop` | Böhm and Jacopini: sequence, selection and iteration |
| Standing actions | event-condition-action rules; BDI agent languages |
| The machine | the dream plugin's guide to agent mechanics |

## 6. Open questions

1. **Dispatch on declared values.** A `when` that tests declared values, such as
   `<when sub-issue="open" assignment="idle"/>`, would let a checker prove that a
   `choose` covers every case and that no action overlaps another. Should the
   language declare values, and how?
2. **Failure.** Rule A5 says only that the agent doesn't carry on. Should the
   language say more, such as how to recover?
3. **Delegation.** A routine can be followed inline, read from a file when it
   is called, or handed to a subagent. Each choice changes what the routine
   costs and what it can see. Should a program say which?
4. **Characters in text.** Prompts are full of `<N>` and `&&`, which XML needs
   escaped. A program could be strict XML, or it could be read leniently, with
   the checker recognising only Scena's own tags and treating the rest as
   text.
5. **References across prompts.** dream's skills share files, such as its Collect
   guide. Should a `do` be able to call a routine in another program?
6. **Several standing actions at once.** Section 4.7 applies all of them in order.
   Natural-language triggers can conflict in ways that no checker can see.
7. **Lifecycle triggers.** Some `when` clauses name harness events, such as
   "before you commit". A hook could carry those deterministically. Should the
   language mark them?
8. **Assertions.** A check that the world is as the program assumes, whose
   failure means stopping and reporting, is not a goal or a guard. Does it need
   its own form?
