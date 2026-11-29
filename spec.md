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
the schema and the static rules in section 3.2. `practice.md` suggests how to
write programs that work well. The examples in `examples/` show the language
applied to two prompts from the dream plugin.

## 1. Reading a program

### 1.1 Text or elements

Every element holds either text or elements, never both. Text appears only in
the leaves of the tree, so a program's shape is regular:

```
structures  →  actions  →  slots  →  text
```

The one exception is a `subagent`, which holds a whole prompt of its own.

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
| `never`    | an imperative constraint, saying what not to do | "never: _Merge the pull request yourself._" |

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
| `prompt`    | elements | the root, and a subagent's prompt                       |
| `routine`   | elements | a named sequence; `main` is the entry point             |
| `choose`    | elements | selection: the first action that applies                |
| `loop`      | elements | iteration, by a `for-each` or an `until` slot           |
| `action`    | elements | the unit of behaviour                                   |
| `subagent`  | elements | a method that hands the action to a fresh agent, with a `prompt` of its own |
| `context`   | text     | facts that inform the elements in scope                 |
| `always`    | text     | constraints that shape every action in scope            |
| `never`     | text     | constraints that forbid something in every action in scope |
| slots       | text     | `when`, `do`, `goal`, `example`, `except`, `for-each`, `until` |

The root holds scoped content first, then routines and standing actions in
any order. Any element that holds elements may begin with scoped content. An
action's slots come in the order `when`, `do` or `subagent`, `goal`, `example`,
`except`, and an action has a method, a `goal` or both. A `subagent` holds a
`prompt`, which is either written out or empty and names a file in its `from`
attribute. The schema also requires that:

- every standing action has a `when`;
- in a `choose`, every action but the last has a `when`, and the last may lack
  one, as the otherwise;
- every element that holds text holds some, other than white space, except a
  `do` that names a routine, whose text is optional;
- a `prompt` with a `from` attribute is empty, and appears only in a
  `subagent`.

### 3.2 Static rules

The schema checks structure. A checker should also apply these rules, which the
schema cannot express.

| Rule | Severity |
| ---- | -------- |
| S1. Every `do` with a `routine` attribute names a routine in the same prompt, or in the file that its `from` attribute names. | error |
| S2. Routine names are unique within a prompt. | error |
| S3. A prompt has at most one routine named `main`. | error |
| S4. Every routine other than `main` is named by some `do` in its prompt. | warning |
| S5. A `choose` whose last action has a `when` has no otherwise, so it does nothing when no action applies. | warning |
| S6. A routine that can reach itself through calls may not terminate. | warning |
| S7. Every `prompt` with a `from` attribute names a file whose root is a valid prompt. | error |

## 4. Meaning

### 4.1 Actions

An action specifies one piece of the agent's behaviour, which the agent carries
out by generating tool calls, turn output or both. An action means a set of
acceptable outcomes, not one particular output.

- `when` is the situation in which the action applies.
- `do` is the method when the agent carries out the action itself: what to do,
  or a routine to follow.
- `subagent` is the method when a fresh agent carries it out instead.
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
for the part of the action it covers. **To carry out an action with a
`subagent`, the agent hands it to a fresh agent, as section 4.10 describes.**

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

A `do` that also has a `from` attribute calls a routine in another program
file. The agent reads that file when the call is reached, and not before, then
follows the named routine. The call imports only that routine: the file's
`main` does not run, and its standing actions are not installed. A path in
`from` is relative to the directory of the file that holds the call, where the
agent knows it, and otherwise to the agent's working directory.

### 4.3 Routines

A routine is a named sequence. Its children are considered in order, each one
once, when the sequence reaches it.

The routine named `main` runs when the agent reads the prompt. Every other
routine runs only when a `do` calls it.

### 4.4 Choice

A `choose` carries out the first of its actions whose `when` holds. A final
action without a `when` is the otherwise. When no action is selected, the
`choose` does nothing, and the routine continues after it.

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

`context`, `always` and `never` apply within the element that holds them. That
includes any routine called from within it, for the duration of the call. A
constraint therefore holds wherever the work it governs goes. A routine called
from another file is also governed by the scoped content at the root of its own
file. A prompt nested in a `subagent` is a boundary: nothing outside it applies
within it.

Scope tells the agent what is relevant. It cannot hide anything: the model sees
everything in its context. A real boundary exists only at a subagent, which
receives its own prompt and nothing else.

### 4.7 Standing actions

An action outside any structure is a standing action. It is installed when the
agent reads the prompt, and from then on the agent considers it whenever new
content enters the context: an input, a tool result or the agent's own output.
It applies by rule A1.

A standing action fires once for each arrival of what its `when` describes, and
not again for the same arrival. A standing action with only a `goal` may be
considered again and again, and once its goal holds there is nothing to do.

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

### 4.9 Lifetime

Scoped content and standing actions last as long as their text stays in the
context. After compaction, a harness may keep only the start of an invoked
prompt.

### 4.10 Subagents

An action whose method is a `subagent` is carried out by a fresh agent, which
starts with nothing of the caller's conversation. Its task is the subagent's
prompt, passed verbatim.

A `prompt` with a `from` attribute stands for the root `prompt` of the file that
`from` names, as if it were written in its place. The path is resolved as for a
call, and the agent reads the file when the action is reached, and not before.
A prompt from a file is therefore passed as a written-out one is: verbatim, and
with nothing added.

The prompt is the whole of what the subagent receives. Nothing in the calling
prompt crosses into it: no scoped content, no routines and no standing actions.
The subagent reads its prompt as section 4.8 describes, then runs it.

The calling agent waits for the subagent's final report, which is all that
comes back, though the subagent's changes to files and other state persist. The
action's `goal` says what the report must establish, and rule A5 applies to the
caller when it doesn't.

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
| Subagents | Hoare's CSP and the actor model: processes that share nothing and communicate by messages |
| The machine | the dream plugin's guide to agent mechanics |

## 6. Open questions

1. **Dispatch on declared values.** A `when` that tests declared values, such as
   `<when sub-issue="open" assignment="idle"/>`, would let a checker prove that a
   `choose` covers every case and that no action overlaps another. Should the
   language declare values, and how?
2. **Failure.** Rule A5 says only that the agent doesn't carry on. Should the
   language say more, such as how to recover?
3. **Background subagents.** A `subagent` reports within the caller's turn. A
   harness can also run a subagent in the background, whose report then
   arrives in a later turn, as an event that a standing action could catch.
   Should a program be able to ask for that?
9. **Subagents in a loop.** A subagent's prompt is fixed text, so a subagent
   launched by an action in a `for-each` cannot be told which item it is for.
   Should a prompt be able to mark a part that the caller fills in?
4. **Characters in text.** Prompts are full of `<N>` and `&&`, which XML needs
   escaped. A program could be strict XML, or it could be read leniently, with
   the checker recognising only Scena's own tags and treating the rest as
   text.
5. **Conflicts with constraints.** When a `do` asks for something that an
   `always` or `never` in scope rules out, which wins, and should the agent
   say so?
6. **Several standing actions at once.** Section 4.7 applies all of them in order.
   Natural-language triggers can conflict in ways that no checker can see.
7. **Lifecycle triggers.** Some `when` clauses name harness events, such as
   "before you commit". A hook could carry those deterministically. Should the
   language mark them?
8. **Assertions.** A check that the world is as the program assumes, whose
   failure means stopping and reporting, is not a goal or a guard. Does it need
   its own form?
