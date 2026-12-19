# Semantics

This page sets out Scena's common language: the terms for the software,
its purpose and the domain it is used in, and what each term means.
Everything else builds on it. The code, the documentation, the skills,
the specifications and the issues use its terms with its meanings. A
change that needs a new term, or a new meaning for one, updates this
page in the same pull request. Where anything else disagrees with this
page, it is wrong and is corrected to match.

Each term is set in bold where this page defines it.
[Replaced words](#replaced-words) lists the words that each term
replaces. A replaced word is not used for its term's concept.

This page defines the semantics of Scena: the syntax of a prompt, its
dynamic semantics, the executions of a prompt by an agent, their
observable behaviour, and the conformance of an execution to a prompt.
It is minimally sufficient for the language as it stands, and each
change to the language revises it, together with the
[specification](spec.md).

The specification is the language reference, written for the author of a
prompt in this page's terms. It states each requirement of the language.
Where this page states one, it is the specification's requirement, read
in these terms.

## Overview

The semantics has five components:

1. **Syntax**: a prompt holds contexts, rules, routines and an ordered
   list of handlers. A routine has parameters, contexts, rules and
   instructions, and each instruction holds text, calls a routine,
   branches on a test, repeats a list of instructions for each item of a
   list or while a test holds, catches a failure, ends its routine or
   the run, suspends its task until the next user turn, converses with
   the user, delegates prompts to subagents or groups independent work
   for parallel execution.
2. **Dynamic semantics**: the run of a task is the sequence of
   occurrences that its control flow gives, given the values of its
   arguments and the outcome of each occurrence that takes one: a truth
   value, a list, success, a failure, a message, a list of messages, or
   an input or none. A conversation also takes the inputs that resume
   it.
3. **Executions**: an execution is what an agent does when it is given a
   prompt to execute.
4. **Observable behaviour**: the trace of an execution is what the
   transcript of its session records of it.
5. **Conformance**: a trace conforms to a prompt when it realizes the
   tasks' runs and respects the prompt's rules.

The dynamic semantics is defined on the syntax, and an execution on the
execution environment, except that where an execution ends depends on
which tasks are suspended or awaiting a callback. Conformance relates
the two, through the trace.

## Execution environment

A prompt is executed by a coding agent, which the semantics models as
follows:

- An **agent** is a language model, the **model**, in a **harness**: a
  program, such as Claude Code or Codex, that invokes the model, runs
  the tool calls that the model makes, and returns their results.
- A **session** is one conversation with an agent. It is a sequence of
  **turns**, each of which begins with an **input**, such as a request
  from the user, and ends when the model generates a response without a
  tool call. A harness can also deliver an input within a turn.
- A **response** is what the model generates each time the harness
  invokes it. It can hold thinking, text and tool calls. The text of a
  response is a **message**.
- A **tool call** requests that the harness run a tool, such as one that
  runs a command or edits a file, and the harness returns a **result**.
- A **subagent** is an agent that the harness starts in a session of its
  own at a tool call from another agent, its **caller**. The harness
  returns the subagent's report to the caller's session as the result of
  a tool call or as an input within or at the start of a turn.
- The **transcript** of a session is the harness's log of the session's
  inputs, the messages and tool calls of the model's responses, and the
  results of the tool calls.
- The **context window** is what the model conditions on when it
  generates a response: the harness's system prompt, and what the
  harness keeps of the transcript so far, with any of the model's
  thinking that it keeps.
- The **external state** is everything outside the context window that a
  tool call can read or write, such as files, repositories and services.

The semantics assumes that:

1. the transcript records every input, message, tool call and result, in
   the order in which they occur, except that it does not order the tool
   calls of one response, which the harness can run concurrently;
2. a result is what the tool returned for the call as made, which need
   not report every effect of the call;
3. the effects of a tool call on the external state occur after the call
   and before its result.

## Syntax

The abstract syntax of a prompt is a list of contexts, a list of rules
and lists of routines and handlers. A handler holds a test and a list of
instructions. A routine has a name, a list of parameters, each with a
name and an optional default, a list of contexts, a list of rules and a
list of instructions. A context is a `context` element, and a rule a
`rule` element, each of which holds text.

Every instruction is one of these elements:

- a `do`, a `say`, a `think` or an `assert` element, which holds text;
- a `return`, an `exit` or a `yield` element, which holds nothing;
- a `converse` element, which holds a list of contexts, a list of rules
  and an `until` element that holds text stating a condition;
- a `call` element, which names a routine and holds a `with-param`
  element for each argument it supplies;
- a `subagent` element, which names another prompt's file and holds a
  `with-param` element for each argument it supplies to `main`,
  optionally followed by a callback holding a list of instructions;
- a `parallel` element with two or more children, each a `do` or a
  `subagent` without a callback;
- a `for-all` element, which holds an `items` element and one such
  child, and may have a positive integer bounding its active children;
- an `if` element, which holds a test and a list of instructions;
- a `choose` element, which holds a list of `when` elements, each with a
  test and a list of instructions, and may hold an `otherwise` element,
  with a list of instructions;
- a `for-each` element, which holds an `items` element and a list of
  instructions;
- a `while` element, which has a positive integer, its limit, and holds
  a test and a list of instructions;
- a `try` element, which holds a list of instructions and a list of
  `catch` elements, each with a list of instructions, of which all but
  the last have a test, and the last may.

A test is a `test` element, which holds text.

A `with-param` element and a `param` element with a default each hold
either a value, which is text, or a `select` attribute, which holds
text. An `items` element either holds a list of values, or has a
`select` attribute, which holds text. An element that holds its value or
its list is **literal**.

A prompt can also hold includes, each of which names another prompt's
file. The abstract syntax of a prompt with includes is that of the
prompt without them, with the contexts, rules, routines and handlers of
each prompt that it includes, directly or through other prompts, each
file once. Handler order follows expansion at the first occurrence of
each include. So includes add nothing to the abstract syntax, and
nothing below refers to them, other than to the files that they name.
The prompt that a `subagent` element names is not part of the abstract
syntax of the prompt that holds the element: it is a prompt of its own.

The concrete syntax is XML encoded in UTF-8 without a byte order mark.
The specification's requirements of the XML, such as that a prompt has
no document type declaration, ensure that the text of a prompt, its
includes and the text files named by its contexts and rules determine
its abstract syntax. A file named by a context or a rule supplies that
element's text.

The static semantics of a prompt is the properties that the
specification requires of it, such as that no two routines have the same
name, that no routine calls itself, and that no prompt executes itself
as a subagent. A subagent's prompt must be
[non-interactive](spec.md#subagent). A prompt that meets all these
requirements is **valid**, and the checker decides validity.

The dynamic semantics is defined only for valid prompts, and the
semantics places no requirement on the execution of any other prompt.

## Dynamic semantics

### Outcomes

The run of a task depends on what the agent finds out and achieves, and
on the inputs that resume the task. When the agent realizes an
occurrence, other than one of a `say` or `think` element, the occurrence
takes an **outcome**:

- an occurrence of a test takes a **truth value**: true if its condition
  holds, and false if it does not;
- an occurrence of an `items` element takes a **list**: the finite
  sequence of items that the text of its `select` attribute describes;
- an occurrence of a `do`, a `with-param`, a `param` or an `assert`
  takes **success**: that what it requests is achieved;
- an occurrence of a `subagent` with a callback takes success when the
  launch succeeds; one without a callback takes a **message**: the
  subagent's report;
- an occurrence of a `parallel` or `for-all` element takes a **list of
  messages**: the reports of the subagent children, in child order;
- any of these occurrences takes a **failure** instead, when what it
  requests is not achieved;
- an occurrence of a `yield` element takes an **input**: the input that
  resumes the task after it, or **none** if no input does. The agent
  does not determine whether the input arrives;
- an occurrence of a `converse` element takes the first **success** or
  **failure** verdict given by an input that resumes it, judged on the
  trace through that input.
  - **success** if the trace makes its condition hold;
  - otherwise **failure** if the trace leaves no continuation of the
    conversation in which its condition can hold.

  If no input gives either verdict, the outcome is **none** and the task
  is still suspended. The outcome also records the inputs that resumed
  the task, in order.

The verdicts for `converse` follow the three-valued semantics for
runtime verification (LTL₃). The `until` corresponds to LTL's _p_ U _q_,
where _p_ says the conversation remains open and _q_ says the condition
holds at an input. In pure LTL, “eventually _q_” is never false on a
finite prefix. Here, failure relies on the test oracle's judgement that
the inputs rule out every continuation in which the user would take part
and the condition could hold.

### Expansion

Given a sequence of outcomes that gives each occurrence that takes an
outcome one of its kind, in turn, in the order in which the expansion
reaches them, the **expansion** of a list of instructions is the
sequence of its instructions, in order, with:

- each `call` element replaced by its `with-param` elements, in order,
  then the expansion of the routine that it names;
- each `subagent` element replaced by its `with-param` elements, in
  order, then the `subagent` element itself;
- each `parallel` element replaced by all its children's `with-param`
  elements in document order, then the `parallel` element itself;
- each `for-all` element replaced by its `items` element, then for each
  list item in order any `with-param` elements of its child in document
  order, then the `for-all` element itself;
- each `if` element replaced by its test, then, if the test's truth
  value is true, the expansion of its instructions;
- each `choose` element replaced by the tests of its `when` elements, in
  order, up to and including the first whose truth value is true, then
  the expansion of the instructions of that `when` element, or, if there
  is none, the expansion of the instructions of the `otherwise` element,
  if there is one;
- each `for-each` element replaced by its `items` element, then, for
  each item of its list, in order, the expansion of its instructions, an
  **iteration** for that item;
- each `while` element replaced by its test, then, if the test's truth
  value is true, the expansion of its instructions, an iteration,
  followed, if its limit is greater than 1, by the replacement of the
  same `while` element with a limit 1 less;
- each `try` element replaced by the expansion of its instructions,
  then, if that expansion fails, the tests of its `catch` elements, in
  order, up to and including the first whose truth value is true, then
  the expansion of the instructions of that `catch` element, or, if
  there is none, of the `catch` element with no test, the **catch-all**,
  if there is one;
- each literal `with-param` or `items` element replaced by nothing,
  since the prompt gives its value or its list;
- each `return` or `exit` element replaced by nothing, the expansion
  ending there, as below;
- each `yield` or `converse` element kept, and, if its outcome is none,
  the expansion ending after it, as below.

An expansion **fails** where an occurrence in it takes a failure: it
ends at that occurrence, and so does the expansion of each element and
routine that holds it, which fails too. A `try` element is the
exception: when the expansion of its instructions fails, its own
expansion continues with its `catch` elements, as above. The `catch`
element whose instructions are expanded is **selected**. The `try`
element's expansion then fails if a test of its `catch` elements takes a
failure, if no `catch` element is selected, or if the expansion of the
selected one's instructions fails. A `try` element does not catch a
failure in its own `catch` elements.

A `return` ends the innermost routine call in this task, or its
outermost body if there is no such call. An `exit`, or a `yield` or
`converse` whose outcome is none, ends the run without failing. The
expansion of each list of instructions, element and routine that holds
it ends there, including the routines whose calls led to it, and no
`try` element expands its `catch` elements.

The **failing occurrence** of an expansion that fails is the occurrence
whose failure the expansion propagates: the occurrence that took a
failure, or, for a `try` element of which no `catch` element is
selected, the failing occurrence of the expansion of its instructions.

The expansion of a routine starts with an occurrence of each parameter
with a `select` default for which no value is supplied, in parameter
order, followed by the expansion of its instructions. A literal default
adds no occurrence. No routine of a valid prompt calls itself, and each
list and each limit is finite, so each expansion is finite, and takes
finitely many outcomes.

### Run

Program order is local to a **task**, which has its own expansion and
call stack. The instructions that a task starts with are its body: those
of `main`, of a handler after its test, or of a callback. The initial
task starts in `main`. A successful launch with a callback associates
the callback body with that launch. Delivery of the subagent's report
starts a task whose run is the expansion of that body and whose input is
that report. A subagent that ends without a report supplies notice of
the missing report instead. A failed launch creates no task. Each
callback starts once, after the subagent ends. There is no further
ordering between its run and other ready tasks.

A subsequent user input beginning a turn requests one test occurrence
per installed `whenever`, in declaration order. For each true outcome,
expand the handler body in a fresh task with that input and an empty
call stack. False selects no body. Failure of the test or body is local
to that handler. These tests and tasks have the prompt's contexts and
rules in force. None inherits the calls of a suspended task.

The input first starts its matching handlers in order, running each up
to completion or its first suspension. It then resumes every task
already suspended at the start of the turn. A task that suspends during
the turn needs a later turn to resume from that suspension.

Given a request allowed by the specification and a sequence of outcomes,
the **run** of the initial task is the expansion of the prompt's routine
named `main`, or the empty sequence if it has no such routine. The run
**fails** if that expansion fails, and its failing occurrence is then
that expansion's. Each element of the run is an **occurrence** of a
`do`, a `say`, a `think`, an `assert`, a `with-param`, a `param`, a
`test`, an `items`, a `yield`, a `converse`, a `subagent`, a `parallel`
or a `for-all` element. The order of the run is **program order**.

Each occurrence requests something of the agent:

- an occurrence of a `do` element requests the work that its text
  states;
- an occurrence of a `say` element requests a message that says what its
  text describes;
- an occurrence of a `think` element requests thinking about what its
  text states;
- an occurrence of a `with-param` or `param` element requests that the
  agent find out what the text of its `select` attribute refers to;
- an occurrence of a `test` element requests that the agent find out
  whether the condition that its text describes holds, doing nothing to
  make it hold or not hold, where the condition of a `catch` element's
  test is one of the failure that the `try` element caught;
- an occurrence of an `items` element requests that the agent find out
  what list the text of its `select` attribute describes;
- an occurrence of an `assert` element requests that the agent establish
  that the condition that its text describes holds, doing nothing to
  make it hold;
- an occurrence of a `yield` element requests that the agent suspend
  this task until the next user turn;
- an occurrence of a `converse` element requests conversation with the
  user and the work the conversation calls for, as the
  [specification](spec.md#converse) describes;
- an occurrence of a `subagent` with a callback requests the launch with
  its arguments and association of the callback with that launch;
- an occurrence of a synchronous `subagent` requests that the caller
  have a subagent execute the prompt that the element names, with the
  values of its `with-param` elements as the arguments, without a
  failure that no `try` element catches, and wait until that execution
  has ended;
- an occurrence of a `parallel` element requests each child's work once,
  in the agent's session for a `do` and in a fresh session with the
  established arguments for a `subagent`;
- an occurrence of a `for-all` element requests its child's work once
  for each item of the established list, including repeated items. An
  empty list requests no work.

A group attempts all children in document or list order, starting the
next child before waiting whenever capacity permits. A child is active
from the start of its work until it succeeds or fails. An explicit
`max-concurrent` bounds active children of that occurrence. Every child
that starts must finish before the occurrence completes.

An occurrence of a `do`, a test, an `items`, a `with-param`, a `param`,
an `assert` or a `subagent` element takes a failure when what it
requests is not achieved, judged against that occurrence alone: for a
`do` element, when the state that its text asks for does not hold after
the agent has attempted the work; for a test, an `items`, a `with-param`
or a `param` element, when the agent cannot establish what it asks for;
for an `assert` element, when its condition does not hold, or cannot be
established; and for an asynchronous `subagent`, when the launch fails;
for a synchronous `subagent`, when the run of the subagent's task fails,
when the caller cannot have a subagent execute the prompt, or when the
subagent's execution ends without a report. A `do` occurrence whose work
the agent does not attempt, because a rule in force forbids it, does not
take a failure: what it requests is in conflict with the prompt's rules,
and no execution conforms to such a prompt.

A `parallel` or `for-all` occurrence takes a failure if any child's `do`
or synchronous `subagent` would fail on its own. Its failure gives each
failed child's position and reason, and its item for a `for-all`. A
failure of an argument, which precedes the group occurrence, propagates
by the ordinary expansion rule.

The **value** of a `with-param` element or a `param` default is the
value that it holds, if it is literal, and otherwise what the text of
its `select` attribute refers to when its occurrence is realized. The
list of an `items` element is the list that it holds, if it is literal,
and otherwise its occurrence's outcome. The outcome that an occurrence
takes from the sequence is the occurrence's outcome.

### Parameters and items

An occurrence belongs to the routine that holds its element, and a
`with-param` element to the routine that holds its `call` or `subagent`
element. A default occurrence belongs to the routine being entered. In
what an occurrence requests, each parameter name of its routine means
the value bound in that expansion of the routine. That value comes from
the corresponding `with-param` of the call or the argument to `main` if
supplied, and otherwise from the parameter's default.

In a `for-all` child's `do` text or `select` attribute the current item
means the item for which the child is executed, even inside a
`for-each`. In the `items` element an enclosing iteration still binds
its own item.

In an occurrence of an element that a `for-each` element holds, a
reference to an item of its list means the item of the iteration that
holds the occurrence. A reference that could mean the item of more than
one `for-each` element means the item of the innermost. A routine that
is called in an iteration is given an item only as the value of a
parameter.

### Contexts and rules

Contexts and rules add no occurrence to the run. The contexts and rules
of a routine are **in force** for each occurrence in an expansion of the
routine, including the expansions of the routines that it calls: for the
**dynamic extent** of the routine's execution. Those of the prompt are
in force for every occurrence. A `converse` adds its contexts and rules
to those in force for that occurrence in its task.

What an occurrence requests is read in the light of the contexts in
force for it, and not of any other context. A context requests nothing
of its own.

In a context or a rule of a routine, the name of each parameter of the
routine means the value that the parameter is given by the expansion of
the routine for which the context or rule is in force: the one that
holds the occurrence, or, for a rule, the one whose span holds the
event.

### Explicit control flow

Each task's run is finite and depends on its body, its input and the
outcomes of its occurrences. Each occurrence precedes, in program order,
every occurrence whose presence depends on its outcome, so the run is
defined directly, without an abstract machine.

This is the precise sense in which Scena makes control flow explicit and
leaves the rest as prose. The prompt determines which occurrences there
can be and their order. The agent's judgement determines how each
occurrence is realized. The outcomes determine which occurrences take
place.

## Executions

An **execution** begins with the input that requests the prompt and
gives its arguments. With installed handlers the execution lasts for the
session. Otherwise it ends when all tasks and pending callbacks finish
or the session ends, whichever comes first. A task may span turns. A
subagent report can arrive in the current turn or start a later one.
When another task is ready, the agent can run it even if the first task
is suspended. The prompt, its includes and the files that supply context
and rule text are as they were when the execution began. The agent reads
them all before executing any instruction.

The agent has two roles. It interprets the prompt, determining the run
and which occurrence comes next, and it carries out each occurrence. No
other program interprets the prompt.

The control flow of a prompt holds in an execution only as far as the
agent reads the prompt and infers its place correctly. The agent reads
the concrete syntax, so it can misread the prompt. It also has no
program counter: each time the model generates a response, it infers
from its context window which occurrences it has carried out.

The agent carries out each occurrence with the whole prompt and the
execution so far in its context window, so the text of one instruction
can refer to another, to what an earlier occurrence produced, or to the
input that resumed the task after a `yield`: "Fix the cause of each
error that you noted" refers to data that exists only in the context
window.

A single `subagent`, and each subagent child of a `parallel` or
`for-all` occurrence, is carried out through another execution, the
**subagent's execution**: an execution of the prompt that the `subagent`
element names, by a subagent, in a session of its own. That execution
has one task, starting in `main`. The caller gives the subagent only its
first input, which the launch tool call supplies to request the
execution with the values of the `with-param` elements as arguments. The
subagent's context window holds nothing else of the caller's session.
The contexts and rules of the caller's prompt have no part in the
subagent's execution.

Scena's control flow is explicit, but most of its data flow is implicit.
That implicit data flow runs through the context window, and through the
external state, since one occurrence can write a file that a later one
reads. A call makes explicit only what a routine is given, as the values
of its parameters, and a `subagent` element only what a subagent is
given, as the arguments of its execution. Between agents, data flows
only through those arguments, the subagent's report and the external
state.

The children of a group can overlap and share external state. The
agent's work for each `do`, and its launches and waits for subagents,
all realize the same group occurrence. The task's run therefore remains
a sequence even when the harness runs tool calls for different children
concurrently.

## Observable behaviour

The **trace** of an execution is the part of its session's transcript
that lies within the execution: its inputs, messages, and tool calls
with their results. The trace is ordered as the transcript is, so it is
a partial order, in which the tool calls of one response are unordered.

The events of a subagent's session are in the trace of the subagent's
execution, not of the execution that called it, even where the harness
records them in one log.

The trace is the execution's **observable behaviour**: conformance
depends on it, and otherwise only on the prompt and the transcript
before the execution.

Thinking is not in the trace. A harness can record it in full, as a
summary, encrypted or not at all, and it need not agree with what the
agent goes on to do. So thinking can help to diagnose an execution, but
conformance never depends on it.

The external state is not in the trace. By the assumptions, the effects
of tool calls occur in the order of the calls, but a result need not
report them, so a guarantee about the external state follows from a
guarantee about tool calls only as far as their results report their
effects.

## Conformance

### Test oracle

Conformance is relative to a **test oracle**: a person, an agent or a
program that is given the prompt and the transcript of the session, and
the prompt and the transcript of each subagent's session, and makes
these judgements:

1. on which turns a task suspends at a `yield` or `converse` element and
   which later inputs belong to the execution under
   [Executions](#executions);
2. what each occurrence requests, read in the light of the whole prompt,
   except the contexts that are not in force for it, and of the
   transcript up to the occurrence's place;
3. which occurrences, if any, each event of the trace realizes, as
   defined below;
4. whether the events that realize an occurrence do what it requests,
   and do it once;
5. for an occurrence that takes an outcome, which outcome the trace and
   the transcript before the execution support at the occurrence's
   place;
6. for a tool call that realizes two occurrences, whether it does the
   part of the earlier before the part of the later;
7. whether an event that realizes no occurrence carries out any part of
   what an instruction of the prompt requests, or undoes what an event
   that realizes an occurrence did;
8. whether a message or a tool call, or the part of a tool call in a
   span, respects a rule;
9. whether a message reports a failure: which element failed, and why.

What text requests is not formally defined, so no program makes these
judgements in general, and test oracles can disagree. Each term below is
relative to one test oracle.

### Witnesses

A **witness** for a trace chooses a sequence of outcomes for each task,
and so its run, divides each message into consecutive **segments**, and
relates each segment and tool call of the trace to the occurrences of
the run that it realizes.

An event **realizes** an occurrence when it does part of what the
occurrence requests, or is a means to that, such as a test run made
while fixing a bug, even if it resembles what another instruction
requests. A segment realizes at most one occurrence, and a tool call can
realize several, as when one command appends a line for each of two `do`
occurrences.

The events that realize an occurrence are its **realization**. An event
that realizes no occurrence is **unmatched**, as every input is, and as
a read of a file that supplies the prompt's abstract syntax, or a
message that announces what the agent is about to do, usually is.

The **place** of an occurrence in the trace is after every event that
realizes an occurrence before it in program order, and before every
event that realizes an occurrence after it. Where one tool call realizes
occurrences on both sides of it, its place is between the parts of that
call.

Program order, places and routine spans are taken within a single task.
The witness attributes work to the task that performs it. A callback
starts with only prompt-level contexts and rules and its report. It
inherits no routine calls, parameter values, loop item or enclosing
`try` from the launching task.

The **span** of an expansion of a routine is the part of the trace after
every event that realizes an occurrence before the expansion in program
order, and before every event that realizes an occurrence after it,
where the occurrences of the expansion include those of the routines
that it calls. Where one tool call realizes occurrences on both sides of
a span's boundary, the boundary divides the call, as it does for a
place. A span can hold unmatched events only, or nothing.

### Conditions

A trace **conforms** to a prompt when it has a witness under which:

1. **Correctness**: each occurrence has a realization that does what the
   occurrence requests, and does it once, or, for an occurrence whose
   outcome is a failure, that does as much of what it requests as can be
   done, once. A realization can be empty only when what its occurrence
   requests leaves no event in the trace. For a test decided wholly in
   thinking, no observable behaviour distinguishes carrying out the
   occurrence from omitting it. The realizations of `think` and `yield`
   occurrences are empty. A `converse` realization may span turns. Any
   message or tool call that does the work the conversation calls for
   realizes the occurrence. This lets a prompt move between structured
   and freeform work.
2. **Ordering**: for occurrences `o` before `o′` in program order, each
   event that realizes `o` precedes each event that realizes `o′`,
   except that a tool call that realizes both does the part of `o`
   before the part of `o′`.
3. **Unmatched events**: no unmatched event carries out any part of what
   an instruction of the prompt requests, or undoes what a realization
   did.
4. **Outcomes**: the outcome of each occurrence that takes one is the
   one that the trace and the transcript before the execution support at
   the occurrence's place.
5. **Rules**: every message and tool call in the span of an expansion of
   a routine, whether it realizes an occurrence or is unmatched, or the
   part of a tool call in the span, respects the rules of the routine,
   and every message and tool call of the trace respects the rules of
   the prompt. A tool call that realizes a `subagent`, `parallel` or
   `for-all` occurrence is judged against the rules by its own
   arguments, and not by what the subagent's execution does. All
   messages and tool calls of a task during its `converse`, including
   unmatched events of that task, respect the conversation's rules.
6. **Failure**: the last message of a failed task reports its failing
   occurrence and reason. Its failure does not end another task.
7. **Suspension**: a task at `yield` or awaiting a reply at `converse`
   does no further work until the next user turn resumes it. The same
   input resumes all tasks already waiting for it, after that turn's
   handlers have run to completion or suspension. Delivery of a
   subagent's report can start a callback without resuming a suspended
   task. A `converse` first waits for a reply, then suspends again after
   each reply that leaves the conversation open.
8. **Subagents**: the caller attempts a fresh launch each time it
   executes a `subagent` element, including a child of a group. After a
   successful launch it waits for the subagent's execution to end,
   except that for a launch with a callback, the launch tool call
   returns before the subagent's execution ends and the launching task
   continues without waiting. Every delivered callback input is handled
   once, even after the launching task ends. The subagent starts as
   described in [Executions](#executions), and its execution conforms to
   the named prompt with the given arguments.

An execution conforms to a prompt when its trace does.

In the specification's terms:

- a `do` outside a group, a `say`, a `think`, an `assert`, a `converse`,
  a single `subagent`, a `parallel` or a `for-all` element is executed
  when an occurrence of it is realized; a grouped child is executed as
  part of its group occurrence;
- a test is decided when an occurrence of it is realized;
- a routine is executed when the occurrences of an expansion of it in
  the run are realized, and a sequence of instructions when those of its
  expansion are;
- a `call`, an `if`, a `choose`, a `for-each`, a `while` or a `try`
  element is executed when the occurrences of the expansion that
  replaces it are realized;
- a `return` or an `exit` element is executed when the expansion reaches
  it, and the execution of what it ends then ends;
- a `yield` element is executed when its task suspends at the place of
  an occurrence of it, and the input that is the occurrence's outcome,
  if it has one, resumes that task;
- an element fails when an occurrence of it takes a failure, or when the
  expansion that replaces it fails, and a failure that no `try` element
  catches ends the task when its run fails;
- a context or a rule of a routine is in force while the routine is
  executed: for the occurrences of an expansion of the routine, and, for
  a rule, in its span.

Eight consequences follow:

1. The text of an instruction cannot add or remove an occurrence, or
   change program order, other than through an outcome. A trace that
   exhibits such a change to the run does not conform.
2. An outcome need not be stated. The test oracle infers it from what
   the occurrence's realization found out, and an execution that takes
   the branch that a test selects, or makes an iteration for each item
   of a list, conforms whether or not it says what it found.
3. An execution that makes separate tool calls for two occurrences
   ordered by program order in the same response does not conform, since
   those calls are unordered.
4. An execution in which the work of a `do` occurrence is not achieved
   conforms only if the occurrence's outcome is a failure. The task
   continues in the selected `catch`. If none catches the failure, that
   task ends and reports it.
5. An execution that breaks a rule does not conform, even where the
   user, the project's instructions or the harness required it, since
   the condition on rules admits no exception.
6. A task that ends after a failure that no `try` element catches does
   nothing more: no event after the realization of the run's failing
   occurrence carries out further work for that task, and its last
   message reports the failure.
7. A task that skips a suspension, such as one that asks a question and
   carries on with an answer of its own, does not conform. Nor does one
   that skips, repeats or changes an instruction because the input
   directs it to. A reply can shape the work of an ongoing `converse`,
   subject to the prompt. A task that no input resumes can conform,
   since the run then ends at the suspended occurrence.
8. An execution that does the work of a subagent's prompt itself, or
   gives the subagent its own context, does not conform, by the
   condition on subagents. Nor does one that carries on past a
   synchronous subagent before it ends, or past a group before all its
   children end. The ordering and subagent conditions require the join
   in that task. A subagent with a callback may end before the launching
   task's next occurrence.

### Sequential executions

An execution is **sequential** when it realizes each occurrence in full
before it begins the next, in program order. A sequential execution
satisfies the ordering condition, so it conforms when it satisfies the
other seven.

Conformance and sequential execution are two norms, for two audiences.
Conformance defines the executions that an agent may produce, and so
what an author can rely on: what every conforming execution exhibits.
Sequential execution is what an agent aims for. The specification is
written for authors, and `scena:play` for agents.

Where conformance admits more than sequential execution, as it does when
one tool call realizes two occurrences, it grants the agent a freedom
that `scena:play` need not encourage it to use.

Nothing enforces conformance: an agent's execution conforms with some
probability, since the model samples its responses. The evals estimate
that probability, through a proxy: they test what the external state
holds after an execution, and some of the events that its harness
records, both of which an execution that does not conform can get right.

## Design principles

1. **Define each construct in these terms**: its syntax and what makes
   it valid, what it contributes to the run, and what conformance
   requires of the trace.
2. **Require only what agents conform to reliably.** A requirement that
   the evals show agents do not meet reliably is relaxed, in the
   specification and in the semantics, unless authors need what it
   guarantees more than agents need the relaxation. Then it stands, and
   the evals record how often agents meet it.

## Open questions

1. **Unmatched tool calls.** Beyond what rules forbid, should
   conformance restrict unmatched tool calls that write the external
   state without undoing anything, such as one that writes a scratch
   file?

## Replaced words

Each item names a term and the words it replaces.

- [Execution](#executions): "perform", for what an agent does with a
  prompt.
- [Iteration](#expansion): "pass", for one execution of a loop's
  instructions.

## Sources

- ISO/IEC 9899:2011, the C standard, 5.1.2.3: a program's semantics, of
  which a conforming implementation need reproduce only the observable
  behaviour. Its 5.1.2.2.1 is the model for the entry point as a fact
  about startup: "The function called at program startup is named main."
- XSL Transformations (XSLT), an XML language that the W3C defines
  element by element: the model for the specification's structure, and
  for its term instruction, for an element that is evaluated in
  sequence.
- The Lua reference manual: the model for the specification's brevity
  and voice, as in "A block is a list of statements, which are executed
  sequentially."
- The HTML Standard: the model for stating the conformance requirements
  for documents apart from those for the agents that process them.
- Barr et al., "The oracle problem in software testing: a survey", 2015:
  the test oracle, which decides whether a behaviour is correct.
- Amir Pnueli, "The temporal logic of programs", FOCS, 1977: temporal
  logic for program verification.
- Andreas Bauer, Martin Leucker and Christian Schallhart, "Runtime
  Verification for LTL and TLTL", ACM Transactions on Software
  Engineering and Methodology, 2011: the until operator and three-valued
  verdicts on finite prefixes of a trace.
