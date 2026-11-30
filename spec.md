# Scena

Draft 0.1, 29 November 2026.

Scena is a language for prompts. Its interpreter is a language model running in
an agent harness, such as Claude Code or Codex. A Scena prompt is given to the
model as written: nothing compiles or transforms it. XML gives the structure,
which a schema and a checker can verify, and prose carries the substance, which
the model follows.

The language has three aims:

- a person can read a prompt and see its logic;
- an agent can follow a prompt as written;
- a tool can check a prompt's structure before any agent runs it.

This document defines the language. The schema, `scena.rnc`, is the
authority on syntax. `zanni`, the command-line tool, will check prompts against
the schema and the static rules in section 3.2. `practice.md` suggests how to
write prompts that work well. The examples in `examples/` show the language
applied to two prompts from the dream plugin.

## 1. The form of a prompt

A prompt is an XML document, kept in a file whose name ends in `.scena.xml`.

### 1.1 Text or elements

Every element holds either text or elements, never both. Text appears only in
the leaves of the tree, so a prompt's shape is regular:

```
structures  →  actions  →  slots  →  text
```

The one exception is a `subagent`, which holds a whole prompt of its own.

### 1.2 A tag and its text read as a sentence

The text of an element completes its tag. Each kind of element therefore takes
one grammatical form, and an author always knows what to write in it.

| Element     | Write                                     | Reads as                                      |
| ----------- | ----------------------------------------- | --------------------------------------------- |
| `condition` | a clause stating a situation              | "when _you make a change_"                    |
| `do`        | one or more imperative sentences          | "do: _Trace it._"                             |
| `goal`      | a statement of an observable state        | "goal: _Every check passes._"                 |
| `example`   | a concrete instance                       | "example: _gh pr merge 42 …_"                 |
| `for-each`  | a noun phrase naming the items            | "for each _sub-issue in the campaign_"        |
| `until`     | a clause stating when to stop             | "until _every check passes_"                  |
| `parameter` | in a call or subagent, the value, as prose | "parameter question: _Why did it close?_"    |
| `context`   | statements of fact                        | "context: _You share one GitHub account._"    |
| `always`    | an imperative constraint                  | "always: _Keep your turn output brief._"      |
| `never`     | an imperative constraint, saying what not to do | "never: _Merge the pull request yourself._" |

### 1.3 Characters in text

Text is XML character data, so `<` and `&` must be written as `&lt;` and
`&amp;`. See open question 6.4.

## 2. The machine

Scena has no runtime of its own. Its prompts run on a coding agent, and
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
5. **There is no program counter.** The agent knows where it is in a prompt
   only from what the context shows, including its own earlier output.
6. **Text lasts while it is in the context.** Compaction can remove or summarise
   earlier content. A harness may keep only part of an invoked prompt.
7. **A fresh subagent starts with a context of its own.** It holds none of the
   parent's conversation, only what its task passes it.

## 3. Prompts

### 3.1 Elements

| Element     | Holds    | Role                                                    |
| ----------- | -------- | ------------------------------------------------------- |
| `prompt`    | elements | the root, and a subagent's prompt                       |
| `routine`   | elements | a sequence of instructions, and the only one: at the root, named, and run by a `call`, or as `main`; in place of an instruction, unnamed, and run where it stands |
| `call`      | elements | runs a routine, with a value for each of its parameters |
| `when`      | elements | a guard: its instruction runs when its `condition` holds; at the root, a handler |
| `choice`    | elements | selection: the first `when` that holds, or else the `otherwise` |
| `otherwise` | elements | the instruction a `choice` runs when no `when` in it holds     |
| `loop`      | elements | iteration, by a `for-each` or an `until` slot           |
| `action`    | elements | the unit of behaviour                                   |
| `subagent`  | elements | a method that hands the action to a fresh agent, with a `prompt` of its own |
| `try`       | elements | protects an instruction: when it fails, the first `except` that applies runs |
| `except`    | elements | the instruction a `try` runs when its instruction fails and the `except`'s optional `condition` holds |
| `stop`      | nothing  | ends the work that is running                           |
| `context`   | text     | facts that inform the elements in scope                 |
| `always`    | text     | constraints that shape every action in scope            |
| `never`     | text     | constraints that forbid something in every action in scope |
| `parameter` | nothing or text | in a prompt or routine, empty: a named value that whatever runs it supplies; in a call or subagent, the value given for it |
| slots       | text     | `condition`, `for-each`, `until`, `do`, `goal`, `example` |

An instruction is an action, a call, a `when`, a `choice`, a `loop`, a `try`, a
`stop` or a routine written in place. An `otherwise` and an `except` are clauses
of the instruction that holds them, as a `when` is inside a `choice`. A named
routine and a `when` at the root are declarations: they run when called, or when
their condition arrives, not in order. A `when`, an `otherwise` and a `loop`
each hold exactly one instruction, so the routine is the only sequence: where a
guard, a branch or a pass of a loop needs several instructions, it holds a
routine. A routine at the root has a name, may declare parameters and holds one
or more instructions. A routine in place of an instruction has no name and no
parameters, since nothing can call it, and holds two or more instructions. The
root holds scoped content first, then routines and handlers in any order. Any
element that holds elements may begin with scoped content: its `context`
elements, then its `always` elements, then its `never` elements. A prompt's or
routine's `parameter` elements come before its scoped content. A call's
`parameter` elements, which give values, come before its scoped content, and a
subagent's before its prompt. After the scoped content, a `when` holds its
`condition` and its instruction, as a `loop` holds its `for-each` or `until` and
its instruction. A `choice` holds one or more `when` elements, then at most one
`otherwise`. A `try` holds the instruction it protects, then any `except`
elements: those with a `condition` first, then at most one without. An `except`
holds an optional `condition` and one instruction. A `call` holds nothing but
its `parameter` elements and scoped content, and may be empty. An action's slots
come in the order `do` or `subagent`, `goal`, `example`, and an action has a
method, a `goal` or both. A `subagent` holds a `prompt`, which is either written
out or empty and names a file in its `from` attribute. The schema also requires
that:

- every element that holds text holds some, other than white space;
- a `prompt` with a `from` attribute is empty, and appears only in a
  `subagent`.

### 3.2 Static rules

The schema checks structure. A checker should also apply these rules, which the
schema cannot express.

| Rule | Severity |
| ---- | -------- |
| S1. Every `call` names a routine in the same prompt, or in the file that its `from` attribute names. | error |
| S2. Routine names are unique within a prompt. | error |
| S3. A prompt has at most one routine named `main`, and `main` has no parameters. | error |
| S4. Every routine at the root other than `main` is named by some `call` in its prompt. | warning |
| S5. A `choice` without an `otherwise` does nothing when no `when` in it holds. | warning |
| S6. A routine that can reach itself through calls may not terminate. | warning |
| S7. Every `prompt` with a `from` attribute names a file whose root is a valid prompt. | error |
| S8. Every `call` gives one value for each parameter of the routine it names, and every `subagent` one for each parameter of its prompt, and no other. | error |
| S9. Parameter names are unique within a prompt, and a routine's parameters don't reuse its prompt's. | error |
| S10. Nothing follows a `stop` in its routine, since it would never run. | warning |
| S11. A `try` protects an instruction that holds an action with a `goal`, directly or through a call, since only a goal can fail. | warning |

## 4. Meaning

### 4.1 Actions

An action specifies one piece of the agent's behaviour, which the agent carries
out by generating tool calls, turn output or both. An action means a set of
acceptable outcomes, not one particular output. An action says what to do,
never whether: the structures around it decide whether and when it runs. An
action is therefore atomic. What to do instead in another situation is a
`choice` around it, and what to do when it fails is a `when` after it.

- `do` is the method when the agent carries out the action itself.
- `subagent` is the method when a fresh agent carries it out instead.
- `goal` is the state that the action achieves.
- `example` illustrates the output or the situation.

**A1. To carry out an action with a `do`, the agent follows the `do`, whether or
not its `goal` already holds.** Agents follow the instructions in a `do`
literally, so a goal never turns a `do` off. A `goal` beside a `do` says what
the action is for: the agent works towards it if the method runs into trouble,
and checks it afterwards by rule A4. **To carry out an action with only a
`goal`, the agent brings the goal about by its own method,** within the
constraints in scope. When the goal already holds, there is nothing to do. **To
carry out an action with a `subagent`, the agent hands it to a fresh agent, as
section 4.11 describes.**

**A2. An action with a `do` is one generative step. An action with only a
`goal` is a task.** The agent forms its own steps for a task, which may take
several turns.

**A3. An action runs at most once each time it is reached.** Repetition is
written as a `loop`.

**A4. When an action's `goal` doesn't hold after the action, the action has
failed, and the agent carries on no further.** It abandons the rest of the
routine that holds the action, and of everything around it, up to the nearest
`try`, as section 4.13 describes. With no `try` to catch it, the run stops and
the agent reports the failure. An action with no `goal` doesn't fail in this
sense, since nothing says what success is.

### 4.2 Routines

A routine is a sequence of instructions, and the only sequence in the language.
Its instructions are considered in order, each one once, when the routine
reaches it.

A routine at the root has a name. The routine named `main` runs when the agent
reads the prompt. Every other routine at the root runs only when a `call` names
it.

A routine written in place of an instruction has no name, and runs where it
stands, as if a call to it were there. Write a routine in place when its
instructions are needed in one place only, and give it a name at the root when
they are needed in several, or are worth naming.

### 4.3 Calls

A `call` runs the routine that its `routine` attribute names. The meaning of a
call is the routine's instructions, put in place of the call. That is Algol 60's
copy rule, which is how a reader naturally follows a reference. When the routine
finishes, the agent continues after the call.

A routine's `parameter` elements name the values that every call supplies. A
parameter holds nothing: anything the agent should know about its value is a
fact, and goes in a `context`. The routine's text refers to a parameter by its
name, as in "the question". A call gives each value in a `parameter` of the
same name, which holds the value, and within that call the name means that
value. A `parameter` is empty where it is declared, and holds text where a
value is given:

```xml
<routine name="Ask the user">
  <parameter name="question"/>
  <action>
    <do>Ask the question on the campaign's pull request.</do>
  </action>
</routine>

<call routine="Ask the user">
  <parameter name="question">Why did the sub-issue close without a merge?</parameter>
</call>
```

A value is prose, which the agent reads in the calling context, so it may
describe a value rather than state it, as in "the sub-issue this pass is for".

A prompt may also declare parameters, which apply throughout it. Section 4.9
says where their values come from when a prompt is read, and section 4.11 when
a subagent runs it.

Scoped content in a `call` applies within the routine for the duration of the
call, as section 4.7 describes. A constraint on one call is therefore an
`always` or `never` in that call.

A call that also has a `from` attribute runs a routine in another file. The
agent reads that file when the call is reached, and not before, then
follows the named routine. The call imports only that routine: the file's
`main` does not run, its handlers are not installed, and its prompt's
parameters have no values. A path in `from` is
relative to the directory of the file that holds the call, where the agent
knows it, and otherwise to the agent's working directory.

### 4.4 Guards

A `when` guards its instruction with its `condition`. When a `when` is reached,
the agent checks its condition once. If the condition holds, the agent carries
out the instruction. If not, the `when` does nothing, and the agent continues
after it. A `when` at the root is a handler instead, as section 4.8 describes.

`when` elements placed one after another in a routine are independent: each
one whose condition holds runs. A `choice` is for alternatives, of which
exactly one runs.

### 4.5 Choice

A `choice` runs the instruction of the first of its `when` elements whose
condition holds. When none holds, it runs its `otherwise`. A `choice` with no
`otherwise` then does nothing, and the routine continues after it.

### 4.6 Iteration

A `loop` with a `for-each` carries out its instruction once for each item that
the `for-each` names. The agent takes the items in any order, unless the text
gives one.

A `loop` with an `until` checks its condition before each pass. It ends once the
condition holds, so if the condition already holds, the instruction never runs.

### 4.7 Scoped content

`context`, `always` and `never` govern the actions of the prompt that holds
them: the actions within their element, and those of any routine called from
within it, for the duration of the call. A routine called from another file is
also governed by the scoped content at the root of its own file.

A subagent's work belongs to the subagent's own prompt. The actions it carries
out, and what they produce, are governed by that prompt alone, so a constraint
in the calling prompt applies to the calling agent's own actions and not to
the subagent's.

Scope tells the agent what is relevant. It cannot hide anything: the model sees
everything in its context. A real boundary exists only at a subagent, which
receives its own prompt and nothing else.

### 4.8 Handlers

A `when` at the root is a handler. It is installed when the agent reads the
prompt, and from then on the agent considers it whenever new content enters the
context: an input, a tool result or the agent's own output. When its condition
describes what has arrived, the agent carries out its instruction.

A handler fires once for each arrival of what its condition describes, and not
again for the same arrival. A handler whose instruction is made only of actions
with a `goal` and no method is safe to fire again and again: once the goals
hold, there is nothing to do.

When several handlers fire at once, each runs, in the order in which they
appear in the prompt. This rule is provisional; see open question 6.6.

### 4.9 Reading a prompt

When the agent reads a prompt, it:

1. takes in the values of the prompt's parameters, and the scoped content at
   the root;
2. installs the handlers;
3. runs `main`, if there is one.

The values come from whatever gave the agent the prompt: a skill's arguments,
the text of the message that holds it, or a subagent's `parameter` elements.

The immediate work of the turn ends when `main` completes and no handler fires.

### 4.10 Lifetime

Scoped content and handlers last as long as their text stays in the context.
After compaction, a harness may keep only the start of an invoked prompt.

### 4.11 Subagents

An action whose method is a `subagent` is carried out by a fresh agent, which
starts with nothing of the caller's conversation.

**To hand an action to a subagent, the calling agent:**

1. copies the subagent's prompt verbatim, its root `prompt` element included,
   to a new file in a temporary directory;
2. fills in each parameter in the copy, writing its value into the
   parameter's declaration;
3. once a tool result shows that the copy is written, launches a fresh agent
   whose whole task is `/scena:play` followed by the file's path.

The launch waits for that result because a harness may run the tool calls of
one response together, and a subagent launched beside the write finds no file.

The subagent then reads the file in full and follows it, as `scena:play` has
any agent do with a prompt. This needs the `scena:play` skill wherever the
subagent runs.

The `subagent` gives each value in a `parameter`, as a call does. The calling
agent resolves the value in its own context, into a form that the subagent can
use without that context, as "pull request 42" rather than "the pull request
this pass is for". This `subagent`:

```xml
<subagent>
  <parameter name="pull request">the pull request this pass is for</parameter>
  <prompt from="review.scena.xml"/>
</subagent>
```

launches its agent with `/scena:play /tmp/…/review.scena.xml`, a copy of the
prompt in `review.scena.xml` with the declaration filled in:

```xml
<prompt>
  <parameter name="pull request">pull request 42</parameter>
  …
</prompt>
```

A checker can confirm a hand-off by comparing the copy with the prompt: only
the `parameter` elements differ.

A `prompt` with a `from` attribute stands for the root `prompt` of the file that
`from` names, as if it were written in its place. The path is resolved as for a
call, and the agent reads the file when the action is reached, and not before.

Nothing else in the calling prompt crosses into the subagent: no scoped
content, no routines and no handlers. A constraint that should hold in the
subagent must therefore be written in its prompt. The subagent reads its prompt
as section 4.9 describes, then runs it.

The calling agent waits for the subagent's final report, which is all that
comes back, though the subagent's changes to files and other state persist. The
action's `goal` says what the report must establish, and rule A4 applies to the
caller when it doesn't.

### 4.12 Stopping

A `stop` ends the work that is running. Nothing after it runs: not the rest of
its routine, nor the rest of any routine around it or that called it, nor any
later pass of a loop around it. When `main` or a handler stops, the immediate
work of the turn ends.

A `stop` holds nothing. To say why the work stopped, put an action before it,
in a routine.

A `stop` doesn't remove the prompt's handlers, which stay installed and fire on
later arrivals. In a subagent, a `stop` ends the subagent's run, and its final
report goes back to the caller as usual. A `stop` is not a failure, so a `try`
doesn't catch it.

### 4.13 Failure

An action fails when its `goal` doesn't hold after it, by rule A4. The failure
abandons the rest of the routine that holds the action. It goes on outward in
the same way: through any `when`, `choice`, loop and routine around it, and
through the routine that called it, abandoning the rest of each, including any
later passes of a loop, until it reaches a `try`.

A `try` protects its instruction. When a failure reaches it, the agent considers
the `try`'s `except` elements in order, and runs the instruction of the first
whose `condition` holds, or that has no `condition`. The failure is then
handled, and the agent carries on after the `try`. A `try` with no `except`
handles every failure by carrying on. A `try` whose `except` elements all have a
`condition`, none of which holds, passes the failure on outward. So does a
failure in an `except`'s own instruction.

```xml
<try>
  <action>
    <do>Copy notes.txt to notes.bak.</do>
    <goal>notes.bak exists.</goal>
  </action>
  <except>
    <condition>notes.txt doesn't exist</condition>
    <action>
      <do>Report that there are no notes to back up.</do>
    </action>
  </except>
  <except>
    <action>
      <do>Report why the copy failed.</do>
    </action>
  </except>
</try>
```

When a failure reaches `main` or a handler with no `try` to handle it, the run
stops, as at a `stop`, and the agent reports the failure. The handlers stay
installed.

In a subagent, an unhandled failure ends the subagent's run, and its report says
so. In the caller, the `subagent` action fails when the report doesn't
establish its `goal`.

## 5. Lineage

| Construct | Source |
| --- | --- |
| Action as a set of acceptable outcomes | Morgan, _Programming from Specifications_: specification statements |
| `goal` | Hoare logic: postconditions; Eiffel: `ensure` |
| `when` as a guard | Dijkstra: guarded commands |
| `stop` | C and Python: `exit` |
| `try` and `except` | Python: `try` and `except`; Eiffel: `rescue` |
| `choice`, `when` and `otherwise` | XSLT: `xsl:choose`, `xsl:when` and `xsl:otherwise` |
| Goal-only actions, safe to re-run | make: up-to-date checks; Kubernetes: level-triggered reconciliation |
| Calls | Algol 60: the copy rule |
| `main` | C and Python: the entry point |
| `routine`, `choice`, `loop` | Böhm and Jacopini: sequence, selection and iteration |
| Handlers | event-condition-action rules; BDI agent languages |
| Subagents | Hoare's CSP and the actor model: processes that share nothing and communicate by messages |
| The machine | the dream plugin's guide to agent mechanics |

## 6. Open questions

1. **Dispatch on declared values.** A condition that tests declared values, such
   as `<condition sub-issue="open" assignment="idle"/>`, would let a checker
   prove that a `choice` covers every case and that no `when` in it overlaps
   another. Should the language declare values, and how?
2. **Passing a failure on.** An `except` handles a failure, so the agent
   carries on after its `try`. Should an `except` be able to act and then pass
   the failure on outward, as Python's `raise` does in an `except` clause?
3. **Background subagents.** A `subagent` reports within the caller's turn. A
   harness can also run a subagent in the background, whose report then
   arrives in a later turn, as an event that a handler could catch. Should a
   prompt be able to ask for that?
4. **Characters in text.** Prompts are full of `<N>` and `&&`, which XML needs
   escaped. A prompt could be strict XML, or it could be read leniently, with
   the checker recognising only Scena's own tags and treating the rest as
   text.
5. **Conflicts with constraints.** When a `do` asks for something that an
   `always` or `never` in scope rules out, which wins, and should the agent
   say so?
6. **Several handlers at once.** Section 4.8 runs all of them in order.
   Natural-language conditions can conflict in ways that no checker can see.
7. **Lifecycle triggers.** Some conditions name harness events, such as
   "before you commit". A hook could carry those deterministically. Should the
   language mark them?
8. **Assertions.** A check that the world is as the prompt assumes, whose
   failure means stopping and reporting, is not a goal or a guard. Does it need
   its own form?
9. **Handlers for one phase.** A handler stands for as long as its text is in
   the context. To limit one to a phase of the work, such as a review, its
   condition must name the phase. Is that enough, or should a `when` in a
   routine be able to stand while the routine runs?
10. **Goals for calls.** A `call` has no `goal`. Should a call, or a routine, be
    able to state a goal that the agent checks afterwards, as rule A4 does for
    an action?
11. **Paths in a copied prompt.** A `from` in a subagent's prompt is resolved
    against the file that holds it, and the copy is in a temporary directory,
    so a relative `from` in the copy no longer finds its file. Should the copy
    go beside the original, or should a copy's relative paths be resolved
    against the file it was copied from?
