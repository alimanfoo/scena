# Vocabulary

This page is Scena's controlled vocabulary. It sets out the common
language in which the code, the documents, the skills and the issues
describe Scena: the language, the agents that execute it, the tools, and
the people who use them. Everything else uses these terms with these
meanings. A change that needs a new term, or a new meaning for one,
updates this page in the same pull request.

Each entry names one concept by one term, and where a field has an
established term, the entry uses it. Most of Scena's terms are defined
elsewhere, mostly in [the specification](spec.md) or
[the semantics](semantics.md), and their entries here link to the
definition, which is authoritative. A term that both define is defined
for authors in the specification, and formally in the semantics, which
interprets it. The other entries define their term here, using only
terms that come before them. A term that only one file uses can be
defined in that file alone, as the semantics defines a trace and a
witness.

[Replaced words](#replaced-words) lists the words that each term
replaces. A replaced word is not used for its term's concept.

## The harness

- **agent**, **model**, **harness**, **session**, **turn**, **input**,
  **response**, **message**, **tool call**, **result**, **subagent**,
  **caller**, **transcript**, **context window** and **external state**:
  [Execution environment](semantics.md#execution-environment). dream
  calls a harness an agent harness, and an agent a coding agent.
- **user**: [Actors](use-cases.md#actors).
- **user turn**: a turn that begins with a message from the user.
- **project's instructions**: the files of guidance that a harness gives
  an agent for the project it works in, such as `AGENTS.md`.
- **skill**: a named file of guidance that a harness adds to an agent's
  context window when the user or the agent calls for it.
- **plugin**: a set of skills, and the files they use, that a harness
  installs together.

## The language

- The specification defines each element, such as `do` or `with-param`,
  in its own section. Prose writes an element's name as code.
- **prompt**, **prompt file**, **routine named `main`** and
  **argument**: [Prompts](spec.md#prompts).
- **include**: [Includes](spec.md#includes).
- **handler** and **installed**: [Handlers](spec.md#handlers).
- **routine**: [Routines](spec.md#routines).
- **parameter** and **default**: [Parameters](spec.md#parameters).
- **instruction**: [Instructions](spec.md#instructions).
- **test**, **condition** and **decide**: [Tests](spec.md#tests).
- **truth value**: [Outcomes](semantics.md#outcomes).
- **value**, **literal value**, **`select` attribute**, **list** and
  **item**: [Values](spec.md#values), and formally
  [Syntax](semantics.md#syntax) and [Run](semantics.md#run).
- **current item** and **active**: [For-all](spec.md#for-all).
- **iteration**: [For-each](spec.md#for-each) and
  [While](spec.md#while), and formally
  [Expansion](semantics.md#expansion).
- **catch-all**: [Try](spec.md#try), and formally
  [Expansion](semantics.md#expansion).
- **context**, **rule** and **in force**:
  [Contexts and rules](spec.md#contexts-and-rules), and formally
  [Contexts and rules](semantics.md#contexts-and-rules).
- **context file** and **rule file**: the text file that a context's or
  a rule's `from` attribute names, which supplies its text.
- **caller**, **synchronous**, **report** and **non-interactive**:
  [Subagent](spec.md#subagent).
- **callback** and **asynchronous**: [Callback](spec.md#callback).
- **task** and **body**: [Callback](spec.md#callback), and formally
  [Run](semantics.md#run).
- **failure**, **fail**, **propagate** and **uncaught**:
  [Failure](spec.md#failure).
- **valid**: [Syntax](semantics.md#syntax).
- **group**: a `parallel` or a `for-all` element.
- **child**: a piece of work that a group executes: an element that a
  `parallel` holds, or a `for-all`'s `do` or `subagent` for one item of
  its list. Prose about XML says what an element holds. Code that works
  on XML can say child, as lxml does.
- **suspend** and **resume**: a task suspends at a `yield` or `converse`
  element when it stops there until a later user turn, whose input
  resumes it where it stopped.
- **reply**: the input that resumes a suspended task.
- **ready**: a task is ready when it has started and has neither ended
  nor suspended.
- **conversation**: the exchange between the user and the agent that a
  `converse` element holds, as [Converse](spec.md#converse) describes. A
  session is not a conversation.

## Executions

- **execution** and **subagent's execution**:
  [Executions](semantics.md#executions).
- **invocation**: the input that requests the execution of a prompt and
  gives its arguments.
- **launch**: the tool call by which a caller starts a subagent to
  execute a prompt.
- **run** and **program order**: [Run](semantics.md#run). Run on its own
  means the run of a task.
- **outcome**, **success** and **none**:
  [Outcomes](semantics.md#outcomes).
- **conforms**: [Conditions](semantics.md#conditions).

## The tools

- **specification** and **semantics**:
  [Specification](architecture.md#specification). The **vocabulary** is
  this page.
- **schema**: [Schema](architecture.md#schema).
- **checker** and **check**: [Checker](architecture.md#checker).
- **error**: a way in which a prompt, or a file that it depends on,
  fails a requirement that the checker checks, or cannot be read.
- **diagnostic**: the line in which the checker reports one error, in
  the form that
  [Output and exit status](command-line.md#output-and-exit-status)
  gives.
- **formatter**, **format** and **layout convention**:
  [Formatter](architecture.md#formatter).
- **`scena-lang`**:
  [Command line and pre-commit hooks](command-line.md), whose
  [hooks](command-line.md#set-up-pre-commit-hooks) are `scena-format`
  and `scena-check`.
- **plugin** `scena`, and the skills `scena:author`, `scena:check`,
  `scena:format` and `scena:play`: [Plugin](architecture.md#plugin).
- **play**: to have `scena:play` execute a prompt.
- **eval**, **eval runner** and **eval record**:
  [Tests and evals](architecture.md#tests-and-evals).
- **eval run**: one attempt at an eval, in which the eval runner has an
  agent play or check the eval's prompt, then decides whether the eval
  passes.
- **release**, **version** and **interface**: [Releasing](releasing.md)
  and [Versions](releasing.md#versions).
- The standard's terms, such as **criterion**, **measure**, **bar**,
  **check** and **review**: [Engineering standard](standard.md). There,
  a check is how a criterion is decided, not what the checker does.

## The people

- **developer**, **player**, and the use cases' **Author**:
  [Actors](use-cases.md#actors).
- **author**: whoever writes a prompt, whether a developer or an agent.
  The use cases' Author is an author that is an agent running
  `scena:author`.
- **maintainer**: the person responsible for the repository, who decides
  what it accepts and when it is released.

## Replaced words

Each item names a word, the sense in which it is replaced, and the term
that replaces it, with the release that replaced it where there was one.

- "perform", for what an agent does with a prompt or an instruction:
  execute (0.2.0).
- "pass", for one execution of a loop's instructions: iteration (0.8.0).
- "goal", for what ends a `converse`: the condition that its `until`
  states (0.16.0).
- "hub pull request": marketplace pull request (0.16.0).
- "conversation", for a session: session.
- "scoped" and "file-backed", for a context or rule with a `from`
  attribute: a context or rule with a `from` attribute, or its context
  file or rule file.
- "leads to", for a prompt that an include or a `subagent` element
  reaches: reaches.
- "unit", for a prompt and the prompts that it includes: prompt.
- "Scena XML" and "Scena XML document": prompt file.
- "render" and "show", for a diagnostic: format.
- "entry point" and "initial routine": routine named `main`.
- "child", for any subagent: subagent.
- "child order": document order or list order.
- "test", as a verb for what the agent does with a test: decide.
- "evaluate", for a value or a list: establish.
- "finding", for an error: error.
- "canonical layout": layout convention.
- "run" on its own, for an eval run: eval run.
- "outcome", for an eval run: result.
