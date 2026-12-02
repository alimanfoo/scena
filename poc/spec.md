# Scena

Draft 0.3, 2 December 2026.

Scena is a language for prompts. Its interpreter is a language model running in
an agent harness, such as Claude Code or Codex. A Scena prompt is given to the
model as written: nothing compiles or transforms it. XML gives the structure,
which a schema and a checker can verify, and prose carries the substance, which
the model follows.

The language has three aims:

- a person can read a prompt and see its logic;
- an agent can follow a prompt as written;
- a tool can check a prompt's structure before any agent runs it.

It keeps to three principles: one meaning for each element, one way to write
each thing, and structure only where prose can't be checked or agents go wrong
without it. Where the same construct exists in XSLT, Scena uses XSLT's name.

This document defines the language. The schema, `scena.rnc`, is the authority
on syntax. The `scena` command-line tool will check prompts against the
schema and the static rules in section 3.2. `practice.md` suggests how to write
prompts that work well. The examples in `examples/` show the language applied
to two prompts from the dream plugin, and a lead that hands a review to a
subagent with a callback.

## 1. The form of a prompt

A prompt is an XML document, kept in a file whose name ends in `.scena.xml`.
A prompt can include the declarations of another, as section 4.15 describes.

### 1.1 Text or elements

Every element holds either text or elements, never both, with one exception:
an `action` holds text, and may hold `example` elements among it. Otherwise
text appears only in the leaves of the tree, so a prompt's shape is regular:

```
routines and other instructions  →  actions, outputs and slots  →  text
```

Attributes hold only names and paths: a routine's or a param's `name`, the
`routine` that a call runs, and the file that a `from` names. Prose is never
in an attribute.

Every element and attribute is Scena's own. A prompt never adds tags or
attributes of its own: what it says is text, and the only values it puts in
attributes are the names and paths above. The line between the language and
the prompt's content is therefore always visible, to a reader and to a
checker.

### 1.2 A tag and its text read as a sentence

The text of an element completes its tag. Each kind of element therefore takes
one grammatical form, and an author always knows what to write in it.

| Element      | Write                                   | Reads as                                   |
| ------------ | --------------------------------------- | ------------------------------------------ |
| `condition`  | a clause stating a situation            | "if _the head has moved_", "until _every check passes_" |
| `assert`     | a clause stating a situation that should hold | "assert: _the worktree is on the campaign branch_" |
| `action`     | an order, or a sentence that asks for a state | "action: _Trace it._", "action: _Make sure every check passes._" |
| `output`     | a description of what to say            | "output: _One sentence saying which sub-issues merged._" |
| `report`     | a description of the last message       | "report: _Each thing that is missing._"    |
| `example`    | a concrete instance                     | "example: _gh pr merge 42 …_"              |
| `items`      | a noun phrase naming the items          | "items: _sub-issues in the campaign_"      |
| `with-param` | the value, as prose                     | "with question: _Why did it close?_"       |
| `context`    | statements of fact                      | "context: _You share one GitHub account._" |
| `rule`       | an imperative constraint                | "rule: _Never merge the pull request yourself._" |

### 1.3 Characters in text

Text is XML character data. Text that holds `<` or `&`, as a command or a
placeholder often does, is written in a CDATA section that wraps the element's
whole text, or, in an action that holds examples, a whole run of its text:

```xml
<example><![CDATA[make test 2>&1 | grep <FAILED> && echo done]]></example>
```

The agent reads what is inside as plain text, exactly as written. The one
sequence a CDATA section can't hold is `]]>`. XML's escapes, such as `&lt;` and
`&amp;`, are also valid, but CDATA is the way to write such text, since it
keeps the text as a reader will see it.

## 2. The machine

Scena has no runtime of its own. Its prompts run on a coding agent, and this
section names the parts of that machine that the semantics rely on. The dream
plugin's guide to agent mechanics describes them in full.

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

| Kind | Element | Holds | Meaning |
| --- | --- | --- | --- |
| Root | `prompt` | elements | the prompt |
| Declarations | `include` | nothing | the context, rules, routines and handlers of another prompt, written in its place |
| | `routine` at the root | elements | named instructions in order: `main` runs when the prompt is read, and the others when called |
| | `whenever` | elements | a handler: every time what its condition describes arrives, its instruction runs |
| | `param` | nothing | a value that whatever runs the prompt or routine supplies |
| Scoped content | `context` | text | facts for the instructions in scope |
| | `rule` | text | a constraint on the instructions in scope |
| Instructions | `action` | text and examples | a piece of work: an order to follow, or a state to bring about |
| | `output` | text | something to say in the turn output |
| | `call` | elements | runs a named routine here |
| | `subagent` | elements | runs the prompt in a file in a fresh agent |
| | `end` | elements | ends the work that is running, and may say what to report |
| | `assert` | text | fails unless the situation it states holds |
| | `routine` in place | elements | runs its instructions in order, here |
| | `if` | elements | runs its instruction if its condition holds |
| | `choose` | elements | runs the first branch whose condition holds |
| | `for-each` | elements | runs its instruction for each item, one after another |
| | `for-all` | elements | runs a subagent for each item, all at once, then waits for them all |
| | `until` | elements | repeats its instruction until its condition holds |
| | `try` | elements | runs its instruction, and handles its failure |
| | `parallel` | elements | runs its branches at once, as far as the agent can, then waits for them all |
| Clauses | `when` | elements | a branch of a `choose` |
| | `otherwise` | elements | the branch of a `choose` when no `when` holds |
| | `catch` | elements | handles a failure in a `try` |
| | `callback` | elements | runs when its subagent's report arrives, while the agent carries on |
| Slots | `condition`, `items`, `report`, `example`, `with-param` | text | |

An instruction is an action, an `output`, a `call`, a `subagent`, an `end`, an
`assert`, a routine written in place, an `if`, a `choose`, a `for-each`, a
`for-all`, an `until`, a `try` or a `parallel`. A clause belongs to the
instruction that holds it. A declaration is not run in order: a named routine
runs when called, and a handler when its condition arrives.

The routine is the only sequence. Every other element that holds instructions
holds exactly one, so where an `if`, a branch, a pass of a `for-each` or a
`try` needs several, it holds a routine written in place. A `parallel` holds
one or more instructions, its branches, but they have no order, so they are
not a sequence.

The shapes, in order:

- A `prompt` holds its `param` elements, then its `include` elements, then its
  scoped content, then its routines and handlers in any order.
- An `include` has a `from` attribute naming a file, and holds nothing.
- Scoped content is `context` elements, then `rule` elements. It may begin a
  routine, a `whenever`, an `if`, a `choose`, a `when`, an `otherwise`, a
  `for-each`, an `until`, a `try`, a `catch`, a `callback` or a `parallel`. A
  `call`, a `for-all` and a `subagent` hold none: facts and rules for a call go
  on the element around it, and nothing crosses into a subagent. An action
  holds neither, as section 4.1 describes.
- A routine at the root has a `name`, then its `param` elements, scoped content
  and one or more instructions. A routine in place has no name and no params,
  since nothing can call it, and holds two or more instructions.
- A `whenever`, an `if` and a `when` hold a `condition` and one instruction. An
  `otherwise` holds one instruction.
- A `choose` holds `when` elements, then at most one `otherwise`, with at least
  two branches in all: a `choose` with one `when` is an `if`.
- A `for-each` holds `items`, then one instruction. A `for-all` holds `items`,
  then one `subagent`. An `until` holds a `condition`, then one instruction.
- A `parallel` holds one or more instructions.
- A `try` holds one instruction, then any `catch` elements: those with a
  `condition` first, then at most one without. A `catch` holds an optional
  `condition` and one instruction.
- An `action` holds text, with any `example` elements among it.
- An `output` holds text: a description of what to say.
- An `end` holds nothing, or a `report` then any `example` elements.
- An `assert` holds text: a clause stating a situation that should hold.
- A `call` has a `routine` attribute, and holds only its `with-param` elements.
- A `subagent` has a `from` attribute naming the file that holds its prompt,
  and holds its `with-param` elements, then at most one `callback`. A
  `subagent` run by a `for-all` has no `callback`.
- A `callback` holds scoped content, then one instruction.
- A `param` is empty.
- The name of a `param` or `with-param` is a letter, then letters, digits and
  hyphens, such as `pull-request`.
- Every element that holds text holds some, other than white space.

### 3.2 Static rules

The schema checks structure. A checker should also apply these rules, which the
schema cannot express.

| Rule | Severity |
| ---- | -------- |
| S1. Every `call` names a routine in its prompt, counting the routines of the prompts it includes. | error |
| S2. Routine names are unique within a prompt, counting the routines of the prompts it includes. | error |
| S3. A prompt has at most one routine named `main`, and `main` has no params. | error |
| S4. In a prompt with a `main`, every routine at its root other than `main` is named by some `call` in the prompt or in a prompt it includes. | warning |
| S5. A `choose` without an `otherwise` does nothing when no `when` in it holds. | warning |
| S6. A routine that can reach itself through calls may not terminate. | warning |
| S7. Every `subagent` names a file whose root is a valid prompt. | error |
| S8. Every `call` gives one `with-param` for each `param` of the routine it names, and every `subagent` one for each `param` of its prompt, and no other. | error |
| S9. Param names are unique within a prompt, and a routine's params don't reuse its prompt's. | error |
| S10. Nothing follows an `end` in its routine, since it would never run. | warning |
| S11. A `parallel` has a `subagent` among its branches, since without one it runs as a routine in any order would. | warning |
| S12. Every `include` names a file whose root is a valid prompt with no `main` and no params, and no prompt includes itself, directly or through others. | error |
| S13. A `subagent` with a `callback` is not a branch of a `parallel`, which waits for its branches. | error |
| S14. Every `action` holds some text, other than white space. | error |

## 4. Meaning

### 4.1 Actions and outputs

An action is a piece of work, which the agent carries out by generating tool
calls, turn output or both. An action means a set of acceptable outcomes, not
one particular output. It says what to do, never whether: the instructions
around it decide whether and when it runs.

An action holds its text. The text gives an order, which the agent follows, or
asks for a state, which the agent brings about. Its wording says which:
"Append the line to log.txt" gives an order, and "Make sure log.txt has the
line" asks for a state. Any `example` elements among the text illustrate the
work, its result or its situation.

```xml
<action>Make sure the worktree is on the campaign branch and up to date.</action>
<action>
  Merge it with the method the repository allows, naming the head you reviewed.
  <example>gh pr merge 42 --squash --match-head-commit 3f2c1a9</example>
</action>
```

An action holds no `context` and no `rule`. A fact or a constraint for one
action is part of its text, and one that several instructions share goes on
the element around them.

An `output` is something to say, which the agent says in its turn output. It
is an instruction of its own, beside the actions of its routine, and not part
of an action.

**A1. To carry out an action that gives an order, the agent follows the order
literally,** even when what it would achieve already holds. **To carry out an
action that asks for a state, the agent brings the state about by its own
method,** within the rules in scope. When the state already holds, there is
nothing to do, so such an action is safe to reach again. **To carry out an
`output`, the agent says what it describes in its turn output,** composing the
words itself unless the text gives them. It says its outputs in the order in
which it reaches them. It says each one as it reaches it where it can, but it
may do the work that follows first, so a prompt can rely on the order of its
outputs, and not on when each is said. An `output` is a positive instruction:
it doesn't stop the agent saying anything else, which only a rule can do. What
the agent says last in a turn is a different matter, which section 4.12
describes.

**A2. An action that gives an order is one generative step, and so is an
`output`. An action that asks for a state is a task.** The agent forms its own
steps for a task, which may take several turns.

**A3. An action or an `output` runs at most once each time it is reached.**
Repetition is written as a `for-each`, a `for-all` or an `until`.

**A4. An action fails when what its order says hasn't happened, or when the
state it asks for doesn't hold after it. An `output` fails when the agent
hasn't said what it describes.** The agent confirms which before it counts the
action done, rather than taking a command's success for the outcome. A failure
is handled as section 4.13 describes.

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
call is the routine's instructions, put in place of the call. That is Algol
60's copy rule, which is how a reader naturally follows a reference. When the
routine finishes, the agent continues after the call.

A routine's `param` elements name the values that every call supplies. A
`param` holds nothing: anything the agent should know about its value is a
fact, and goes in a `context`. A param's name is a letter, then letters,
digits and hyphens, such as `pull-request`, so that it can be given on a
command line, as section 4.9 describes. The routine's text refers to a param by
its name, reading each hyphen as a space, as in "the pull request". A call
gives each value in a `with-param` of the same name, and within that call the
name means that value:

```xml
<routine name="Ask the user">
  <param name="question"/>
  <action>Make sure the question is on the campaign's pull request.</action>
</routine>

<call routine="Ask the user">
  <with-param name="question">Why did the sub-issue close without a merge?</with-param>
</call>
```

A value is prose, which the agent reads in the calling context, so it may
describe a value rather than state it, as in "the sub-issue this pass is for".

A prompt may also declare params, which apply throughout it. Section 4.9 says
where their values come from when a prompt is read, and section 4.11 when a
subagent runs it.

A call holds nothing but its values. Scoped content around it, in the routine
or other element that holds it, governs the routine for the duration of the
call, as section 4.7 describes. A routine that should behave differently on
different calls takes a param that says how.

A call names a routine of its prompt, which counts the routines of any prompt
it includes, as section 4.15 describes.

### 4.4 Ifs

An `if` guards its instruction with its `condition`. When an `if` is reached,
the agent checks its condition once. If the condition holds, the agent carries
out the instruction. If not, the `if` does nothing, and the agent continues
after it.

The agent checks a condition by looking at the world, never by changing it: it
does nothing to make a condition hold, or not hold. That is true of every
`condition`, and of an `assert`.

`if` elements placed one after another in a routine are independent: each one
whose condition holds runs. A `choose` is for alternatives, of which at most
one runs.

### 4.5 Choose

A `choose` runs the instruction of the first of its `when` elements whose
condition holds. When none holds, it runs its `otherwise`. A `choose` with no
`otherwise` then does nothing, and the agent continues after it.

### 4.6 Iteration

A `for-each` carries out its instruction once for each item that its `items`
names, one after another. The agent takes the items in any order, unless the
text gives one. A `for-all` does the same with a subagent, all at once, as
section 4.14 describes.

An `until` checks its condition before each pass. It ends once the
condition holds, so if the condition already holds, the instruction never runs.

### 4.7 Scoped content

`context` and `rule` govern the instructions of the prompt that holds them: the
instructions within their element, and those of any routine called from within
it, for the duration of the call. Scoped content that a prompt includes is at
its root, and governs it as its own does.

A rule outweighs an action. When an action asks for something that a rule in
scope forbids, the agent doesn't do it, so the action fails, by rule A4, and
the failure can be handled like any other.

A subagent's work belongs to the subagent's own prompt. The instructions it
carries out, and what they produce, are governed by that prompt alone, so a
rule in the calling prompt applies to the calling agent's own work and not to
the subagent's.

Scope tells the agent what is relevant. It cannot hide anything: the model sees
everything in its context. A real boundary exists only at a subagent, which
receives its own prompt and nothing else.

### 4.8 Handlers

A `whenever` is a handler. It is installed when the agent reads the prompt, and
from then on the agent considers it whenever new content enters the context: an
input, a tool result or the agent's own output. When its condition describes
what has arrived, the agent carries out its instruction.

A handler fires once for each arrival of what its condition describes, and not
again for the same arrival. A handler whose instruction is made only of actions
that ask for a state is safe to fire again and again: once the states hold,
there is nothing to do.

When one arrival meets the conditions of several handlers, each runs, once,
in the order in which they appear in the prompt, as everything else in a
prompt runs in order. Handlers that should exclude one another are written as
one `whenever` whose instruction is a `choose`.

### 4.9 Reading a prompt

When the agent reads a prompt, it:

1. reads every prompt it includes, then takes in the values of the prompt's
   params and the scoped content at the root, and asks for any value it lacks;
2. installs the handlers;
3. runs `main`, if there is one.

The values come from whatever gave the agent the prompt: a skill's arguments,
the text of the message that holds it, or, for a subagent, the arguments that
its caller launched it with.

A prompt played with `scena:play` takes its values from the text after the
file's path, each given as `--name value`, in any order:

```
/scena:play review.scena.xml --pull-request 42 --tone keep it brief
```

A value runs from its `--name` to the next `--` that is followed by the name
of one of the prompt's params, or to the end, and may be quoted. When a param
has no value, or a `--name` names no param of the prompt, the agent asks for
what it needs, and runs `main` only once it has every value.

The immediate work of the turn ends when `main` completes and no handler fires.

### 4.10 Lifetime

Scoped content and handlers last as long as their text stays in the context.
After compaction, a harness may keep only the start of an invoked prompt.

### 4.11 Subagents

A `subagent` runs the prompt in the file that its `from` names, in a fresh
agent, which starts with nothing of the caller's conversation.

**To run a subagent, the calling agent launches a fresh agent whose whole task
is `/scena:play`, the file's absolute path, and `--name value` for each
`with-param`,** as section 4.9 describes for any played prompt. The subagent
then reads the file in full and follows it, as `scena:play` has any agent do.
This needs the `scena:play` skill wherever the subagent runs.

A path in `from` is resolved as for an include. The caller passes it on as an
absolute path, since the subagent may work in another directory, and the
subagent resolves paths in its own prompt against the file that holds them,
as any agent does.

The calling agent resolves each value in its own context, into a form that the
subagent can use without that context, as "pull request 42" rather than "the
pull request this pass is for". This `subagent`:

```xml
<subagent from="review.scena.xml">
  <with-param name="pull-request">the pull request this pass is for</with-param>
</subagent>
```

launches its agent with this task:

```
/scena:play /home/…/prompts/review.scena.xml --pull-request pull request 42
```

A checker can confirm a hand-off from the task alone: the right file, one
value for each `with-param`, and nothing else.

Nothing else in the calling prompt crosses into the subagent: no scoped
content, no routines and no handlers. A rule that should hold in the subagent
must therefore be written in its prompt. The subagent reads its prompt as
section 4.9 describes, then runs it.

The calling agent waits for the subagent's final report before going on, unless
the `subagent` has a `callback`, as below, or is a branch of a `parallel` or is
run by a `for-all`, as section 4.14 describes. The report is all that comes
back, though the subagent's changes to files and other state persist. A
`subagent` is synchronous in meaning, however the harness runs it. How the
agent waits depends on its harness. Where the harness can launch the subagent
in the foreground, the agent does so. Where a report starts a new turn, as
under Claude Code, the agent ends its turn, and carries on after the `subagent`
when the report arrives, as a new event. Where a report reaches the agent only
while its turn is running, as under Codex, the agent stays in its turn, and
waits with the tool that its harness gives for that. The agent never sleeps or
polls for a report. When the subagent's run ends with a failure that its prompt
didn't handle, its report says so, and the `subagent` fails in the caller.

**A `subagent` with a `callback` doesn't wait.** The agent launches it as
above, then carries on at once with the next instruction. When the subagent's
report arrives, the agent runs the callback's instruction, in which "the
subagent's report" means that report:

```xml
<subagent from="review.scena.xml">
  <with-param name="pull-request">pull request 42</with-param>
  <callback>
    <call routine="Act on the review">
      <with-param name="review">the subagent's report</with-param>
    </call>
  </callback>
</subagent>
```

Once the report has arrived, the agent chooses when to run the callback: at
once, or when the work in hand reaches a point where it can turn to it, as it
would with any message that arrives while it works. Each callback runs once.
The agent never sleeps or polls for a report. When it has nothing else to do,
it ends its turn, and runs the callback when the report arrives, as a new
event. Where a report reaches the agent only while its turn is running, the
agent waits within its turn when it has nothing else to do, then runs the
callback. Where a harness can run a subagent only in the foreground, the agent
runs it to the end, then the callback, then carries on.

A callback outlives the work that launched it, as a handler does: it runs
when its report arrives even if an `end` or a failure has ended that work. A
failed subagent's report says why, and the callback runs with it, so the
callback is where a prompt deals with that failure. A failure within the
callback is handled as a failure in a handler is: by a `try` within the
callback, or else by ending the callback's work, with the agent's last message
reporting the failure.

### 4.12 Ending

An `end` ends the work that is running. Nothing after it runs: not the rest of
its routine, nor the rest of any routine around it or that called it, nor any
later pass of a `for-each` or `until` around it. The immediate work of the
turn then ends, whether the `end` is in `main`, in a handler or in a routine
either of them called.

An `end` may hold a `report`, which describes the agent's last message of the
turn: the final output, which the user reads at the end of a played prompt's
turn, and which a subagent's caller receives as its report. When an `end` has a
`report`, the agent's last message says only what the report describes, with
nothing before it or after it. Any `example` elements after the `report` show
the form the message takes.

```xml
<choose>
  <when>
    <condition>the pull request is ready to merge</condition>
    <end>
      <report>That the pull request is ready, and the head you reviewed.</report>
    </end>
  </when>
  <otherwise>
    <end>
      <report>Each thing that is missing, and what would show that it is done.</report>
      <example>Tests for the new parser are missing; a passing test of the empty input would show it.</example>
    </end>
  </otherwise>
</choose>
```

A report is the whole of the last message, where an `output` only adds to what
the agent says. Where the work ends without an `end`, because `main` or a
handler simply finishes, or ends at an `end` with no `report`, the agent's last
message is its own to choose. A prompt whose final output matters, such as any
prompt a subagent runs, therefore finishes each path through its work with an
`end` that has a `report`.

An `end` doesn't remove the prompt's handlers, which stay installed and fire on
later arrivals. In a subagent, an `end` ends the subagent's run. An `end` is
not a failure, so a `try` doesn't catch it.

### 4.13 Failure

An action fails by rule A4, a `subagent` as section 4.11 describes, and a
`parallel` or a `for-all` as section 4.14 describes. An `assert` fails when the
situation it states doesn't hold. It states what the prompt expects to be true
already, so the agent checks it by looking, as for a condition, and changes
nothing:

```xml
<assert>the worktree is on the campaign branch</assert>
```

The failure abandons the rest of the routine that holds the failed instruction.
It goes on outward in the same way: through any `if`, `choose`, `for-each`,
`until`, `parallel` and routine around it, and through the routine that called
it, abandoning the rest of each, including any later passes, until it reaches a
`try`.

A `try` protects its instruction. When a failure reaches it, the agent considers
the `try`'s `catch` elements in order, and runs the instruction of the first
whose `condition` holds, or that has no `condition`. The failure is then
handled, and the agent carries on after the `try`. A `try` with no `catch`
handles every failure by carrying on. A `try` whose `catch` elements all have a
`condition`, none of which holds, passes the failure on outward. So does a
failure in a `catch`'s own instruction.

```xml
<try>
  <action>Copy notes.txt to notes.bak.</action>
  <catch>
    <condition>notes.txt doesn't exist</condition>
    <action>Report that there are no notes to back up.</action>
  </catch>
  <catch>
    <action>Report why the copy failed.</action>
  </catch>
</try>
```

When a failure reaches `main`, a handler or a callback with no `try` to handle
it, the run ends, as at an `end`, and the agent's last message reports the
failure. The handlers stay installed.

### 4.14 Parallel

A `parallel` runs its branches at once, as far as the agent can, and waits for
them all before going on. Each instruction it holds is a branch, and the
branches have no order. A branch that is a `subagent` starts without waiting
for its report. The agent does the other branches itself, one at a time, in any
order, while the subagents work. Where its harness can run a branch's work in
the background, such as a long shell command, the agent may start it there and
go on to the next. When it has started or done every branch, the agent waits
for every subagent's report, and for any work in the background, as section
4.11 describes, and only then goes on past the `parallel`.

```xml
<parallel>
  <subagent from="review.scena.xml">
    <with-param name="pull-request">pull request 42</with-param>
  </subagent>
  <subagent from="test.scena.xml">
    <with-param name="pull-request">pull request 42</with-param>
  </subagent>
  <action>Draft the release notes for the campaign.</action>
</parallel>
```

Only a `parallel`'s own branches run at once. A subagent within a branch, in a
routine, an `if` or a call, is part of that branch's work, and the agent waits
for it as usual. Instructions that must run in order go in a routine, as one
branch. Nothing in a `parallel` can use the report of a subagent in it, which
arrives only at the end, so instructions that need a report go after the
`parallel`.

A `for-all` runs its subagent once for each item that its `items` names, all at
once, then waits for every report before going on, wherever it stands. It is
the `for-each` of subagents that run at once:

```xml
<for-all>
  <items>pull requests in the campaign</items>
  <subagent from="review.scena.xml">
    <with-param name="pull-request">this pull request</with-param>
  </subagent>
</for-all>
```

A `for-all` in a `parallel` is one branch, which the agent does itself, so its
subagents don't overlap with the `parallel`'s other branches.

When anything in a `parallel` or a `for-all` fails, the agent still waits for
every subagent to report, then the `parallel` or `for-all` fails, and the
failure goes on outward as section 4.13 describes.

### 4.15 Includes

An `include` at a prompt's root stands for the root content of the prompt in
the file that its `from` names: its context, rules, routines and handlers,
written in place of the `include`. That is a copy rule for declarations, as a
call is for instructions. The included prompt has no `main` and no params, and
may itself include others.

```xml
<prompt>
  <param name="pull-request"/>

  <include from="project.scena.xml"/>
  <include from="coherent-coding.scena.xml"/>

  <rule>Leave the merge to the user.</rule>

  <routine name="main">
    …
  </routine>
</prompt>
```

Here the facts and rules of both files govern the whole of `review`, their
routines can be called by name as if written in it, and their handlers are
installed with its own, the included ones first, in the order of the
`include` elements. A routine name that two of these prompts share is an
error, by rule S2.

The agent reads each included file when it reads the prompt, before it runs
`main`, since the handlers must be installed and the rules in force from the
start. A path in `from` is relative to the directory of the file that holds
it, where the agent knows it, and otherwise to the agent's working directory.

A prompt with no `main` can also be played on its own. Its rules and context
then govern the agent's work, and its handlers stand, for as long as its text
stays in the context.

## 5. Lineage

| Construct | Source |
| --- | --- |
| Action as a set of acceptable outcomes | Morgan, _Programming from Specifications_: specification statements |
| An action that asks for a state | Hoare logic: postconditions; Eiffel: `ensure` |
| Actions that ask for a state, safe to reach again | make: up-to-date checks; Kubernetes: level-triggered reconciliation |
| `if` as a guard | Dijkstra: guarded commands |
| `if`, `choose`, `when`, `otherwise`, `for-each` | XSLT: `xsl:if`, `xsl:choose`, `xsl:when`, `xsl:otherwise`, `xsl:for-each` |
| `param` and `with-param` | XSLT: `xsl:param` and `xsl:with-param` |
| `try` and `catch` | XSLT 3.0: `xsl:try` and `xsl:catch`; exceptions in Python and Java |
| `end` | C and Python: `exit` |
| `assert` | XSLT 3.0: `xsl:assert`; C and Python: `assert` |
| Calls | Algol 60: the copy rule |
| `include` | XSLT: `xsl:include` |
| `main` | C and Python: the entry point |
| `--name value` | GNU long options |
| `routine`, `choose`, `for-each` and `until` | Böhm and Jacopini: sequence, selection and iteration |
| `whenever` | event-condition-action rules; BDI agent languages |
| Subagents | Hoare's CSP and the actor model: processes that share nothing and communicate by messages |
| `callback` | JavaScript: callbacks, run from the event loop |
| `parallel` | fork and join; BPEL: `flow` |
| `for-all` | Chapel and Fortran: `forall`, the parallel loop |
| The machine | the dream plugin's guide to agent mechanics |

## 6. Open questions

1. **Reading on demand.** An `include` is read with the prompt that holds it,
   so everything it brings is in the context from the start. A large prompt
   might rather disclose its parts progressively, reading a routine's text
   only when a call reaches it. Should the language offer a way to do that,
   and with what effect on scope and names?
