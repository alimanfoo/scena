# Vocabulary

This page is Scena's controlled vocabulary. It sets out the common
language in which the code, the documents, the skills and the issues
describe Scena: the language, the agents that execute it, the tools, and
the people who use them. Everything else uses these terms with these
meanings. A change that needs a new term, or a new meaning for one,
updates this page in the same pull request.

Each term has one entry, under its own heading. The entry's first
sentence is the term's definition, or says where the term is defined,
and any later sentences are notes. A definition says what kind of thing
the term names and what distinguishes it, can replace the term in a
sentence, and uses only terms whose entries come before it. Where a
field has an established term, the entry uses it, and a definition taken
from elsewhere names its source. A word with two senses has one entry,
which numbers them. A term's plurals, verb forms and possessives are the
same term, and there are no other admitted terms.

Where an entry says that its term is defined elsewhere, that definition
is authoritative. Most of these definitions are in
[the specification](spec.md) or [the semantics](semantics.md). Where
both define a term, the specification governs, and the semantics
interprets it formally. A term that only one file uses can be defined in
that file alone, as the semantics defines a trace and a witness.

[Deprecated terms](#deprecated-terms) lists the words that are not used
for a term's concept, each with the term to use instead.

[Sources](#sources) names the standards that this page follows.

## The harness

### agent

Defined in [Execution environment](semantics.md#execution-environment).
dream calls an agent a coding agent.

### model

Defined in [Execution environment](semantics.md#execution-environment).

### harness

Defined in [Execution environment](semantics.md#execution-environment).
dream calls a harness an agent harness.

### session

Defined in [Execution environment](semantics.md#execution-environment).

### turn

Defined in [Execution environment](semantics.md#execution-environment).

### input

Defined in [Execution environment](semantics.md#execution-environment).

### response

Defined in [Execution environment](semantics.md#execution-environment).

### message

Defined in [Execution environment](semantics.md#execution-environment).

### tool call

Defined in [Execution environment](semantics.md#execution-environment).

### result

Defined in [Execution environment](semantics.md#execution-environment).

### subagent

Defined in [Execution environment](semantics.md#execution-environment).

### caller

Defined in [Subagent](spec.md#subagent), and formally in
[Execution environment](semantics.md#execution-environment).

### transcript

Defined in [Execution environment](semantics.md#execution-environment).

### context window

Defined in [Execution environment](semantics.md#execution-environment).

### external state

Defined in [Execution environment](semantics.md#execution-environment).

### user

Defined in [Actors](use-cases.md#actors).

### user turn

A turn that begins with a message from the user.

### project's instructions

The files of guidance that a harness gives an agent for the project it
works in, such as `AGENTS.md`.

### skill

A named file of guidance that a harness adds to an agent's context
window when the user or the agent calls for it.

### plugin

A set of skills, and the files they use, that a harness installs
together.

## The language

The specification defines each element, such as `do` or `with-param`, in
its own section. Prose writes an element's name as code.

### prompt

Defined in [Prompts](spec.md#prompts).

### prompt file

Defined in [Prompts](spec.md#prompts).

### routine named `main`

Defined in [Prompts](spec.md#prompts).

### argument

Defined in [Prompts](spec.md#prompts).

### include

Defined in [Includes](spec.md#includes).

### handler

Defined in [Handlers](spec.md#handlers).

### installed

Defined in [Handlers](spec.md#handlers).

### routine

Defined in [Routines](spec.md#routines).

### parameter

Defined in [Parameters](spec.md#parameters).

### default

Defined in [Parameters](spec.md#parameters).

### instruction

Defined in [Instructions](spec.md#instructions).

### test

Defined in [Tests](spec.md#tests).

### condition

Defined in [Tests](spec.md#tests).

### decide

Defined in [Tests](spec.md#tests).

### truth value

Defined in [Outcomes](semantics.md#outcomes).

### value

Defined in [Values](spec.md#values), and formally in
[Run](semantics.md#run).

### literal value

Defined in [Values](spec.md#values), and formally in
[Syntax](semantics.md#syntax).

### `select` attribute

Defined in [Values](spec.md#values).

### list

Defined in [Values](spec.md#values), and formally in
[Outcomes](semantics.md#outcomes).

### item

Defined in [Values](spec.md#values).

### current item

Defined in [For-all](spec.md#for-all).

### active

Defined in [For-all](spec.md#for-all).

### iteration

Defined in [For-each](spec.md#for-each) and [While](spec.md#while), and
formally in [Expansion](semantics.md#expansion).

### catch-all

Defined in [Try](spec.md#try), and formally in
[Expansion](semantics.md#expansion).

### context

Defined in [Context](spec.md#context).

### rule

Defined in [Rule](spec.md#rule).

### in force

Defined in [Contexts and rules](spec.md#contexts-and-rules), and
formally in [Contexts and rules](semantics.md#contexts-and-rules).

### synchronous

Defined in [Subagent](spec.md#subagent).

### report

Defined in [Subagent](spec.md#subagent), and formally in
[Outcomes](semantics.md#outcomes).

### non-interactive

Defined in [Subagent](spec.md#subagent).

### callback

Defined in [Callback](spec.md#callback).

### asynchronous

Defined in [Callback](spec.md#callback).

### task

Defined in [Callback](spec.md#callback), and formally in
[Run](semantics.md#run).

### body

Defined in [Callback](spec.md#callback), and formally in
[Run](semantics.md#run).

### failure

Defined in [Failure](spec.md#failure).

### fail

Defined in [Failure](spec.md#failure).

### propagate

Defined in [Failure](spec.md#failure).

### uncaught

Defined in [Failure](spec.md#failure).

### valid

Defined in [Syntax](semantics.md#syntax).

### context file

The text file that a context's `from` attribute names, which supplies
the context's text.

### rule file

The text file that a rule's `from` attribute names, which supplies the
rule's text.

### document order

The order in which elements appear in a prompt file. Source: XPath 1.0,
document order.

### declaration order

The order in which a prompt declares its handlers, or a routine its
parameters, with each included file in place of the first include that
names it.

### list order

The order of the items of a list.

### establish

To find out, or take as written, the value that a `with-param` or a
`param` gives, or the list that an `items` element gives.

### group

A `parallel` or a `for-all` element.

### child

1. A piece of work that a group executes: an element that a `parallel`
   holds, or a `for-all`'s `do` or `subagent` for one item of its list.
2. An element that another element holds directly. Source: XML 1.0,
   child. Prose about a prompt says what an element holds, and keeps
   child for the first sense. Code that works on XML can use the second,
   as lxml does.

### suspend

To stop at a `yield` or `converse` element until a later user turn, as a
task does.

### resume

To make a suspended task continue from where it stopped, as the input of
a user turn does.

### reply

An input that resumes a suspended task.

### ready

Said of a task that has started and has neither ended nor suspended.

### conversation

The exchange between the user and the agent that a `converse` element
requests, as [Converse](spec.md#converse) describes. A session is not a
conversation.

## Executions

### execution

Defined in [Executions](semantics.md#executions).

### subagent's execution

Defined in [Executions](semantics.md#executions).

### run

Defined in [Run](semantics.md#run). Run on its own means the run of a
task. One attempt at an eval is an [eval run](#eval-run).

### program order

Defined in [Run](semantics.md#run).

### outcome

Defined in [Outcomes](semantics.md#outcomes).

### success

Defined in [Outcomes](semantics.md#outcomes).

### none

Defined in [Outcomes](semantics.md#outcomes).

### conforms

Defined in [Conditions](semantics.md#conditions).

### invocation

The input that requests the execution of a prompt and gives its
arguments.

### launch

The tool call by which a caller starts a subagent to execute a prompt.

## The tools

### specification

Defined in [Specification](architecture.md#specification).

### semantics

Defined in [Specification](architecture.md#specification).

### vocabulary

This page.

### schema

Defined in [Schema](architecture.md#schema).

### checker

Defined in [Checker](architecture.md#checker).

### check

1. What the checker does to a prompt. Defined in
   [Checker](architecture.md#checker).
2. How a criterion is decided. Defined in [the standard](standard.md).

### formatter

Defined in [Formatter](architecture.md#formatter).

### format

Defined in [Formatter](architecture.md#formatter).

### layout convention

Defined in [Formatter](architecture.md#formatter).

### `scena-lang`

Defined in [Command line and pre-commit hooks](command-line.md).

### `scena-format`

Defined in
[Set up pre-commit hooks](command-line.md#set-up-pre-commit-hooks).

### `scena-check`

Defined in
[Set up pre-commit hooks](command-line.md#set-up-pre-commit-hooks).

### plugin `scena`

Defined in [Plugin](architecture.md#plugin).

### `scena:author`

Defined in [Plugin](architecture.md#plugin).

### `scena:check`

Defined in [Plugin](architecture.md#plugin).

### `scena:format`

Defined in [Plugin](architecture.md#plugin).

### `scena:play`

Defined in [Plugin](architecture.md#plugin).

### eval

Defined in [Tests and evals](architecture.md#tests-and-evals).

### eval runner

Defined in [Tests and evals](architecture.md#tests-and-evals).

### eval record

Defined in [Tests and evals](architecture.md#tests-and-evals).

### release

Defined in [Releasing](releasing.md).

### version

Defined in [Versions](releasing.md#versions).

### interface

Defined in [Versions](releasing.md#versions).

### criterion

Defined in [the standard](standard.md).

### measure

Defined in [the standard](standard.md).

### bar

Defined in [the standard](standard.md).

### review

Defined in [the standard](standard.md).

### error

A way in which a prompt, or a file that it depends on, fails a
requirement that the checker checks, or cannot be read.

### diagnostic

The line in which the checker reports one error, in the form that
[Output and exit status](command-line.md#output-and-exit-status) gives.

### play

To have `scena:play` execute a prompt.

### eval run

One attempt at an eval, in which the eval runner has an agent play or
check the eval's prompt, then decides whether the eval passes.

## The people

### developer

Defined in [Actors](use-cases.md#actors).

### player

Defined in [Actors](use-cases.md#actors).

### author

Whoever writes a prompt, whether a developer or an agent. The use cases'
Author, defined in [Actors](use-cases.md#actors), is an author that is
an agent running `scena:author`.

### maintainer

The person responsible for the repository, who decides what it accepts
and when it is released.

## Deprecated terms

Each item names a word, the sense in which it is deprecated, and the
term to use instead, with the release that deprecated it where there was
one.

- "perform", for what an agent does with a prompt or an instruction:
  [execute](#execution) (0.2.0).
- "pass", for one execution of a loop's instructions:
  [iteration](#iteration) (0.8.0).
- "goal", for what ends a `converse`: the [condition](#condition) that
  its `until` states (0.16.0).
- "hub pull request": marketplace pull request (0.16.0).
- "conversation", for a session: [session](#session).
- "scoped" and "file-backed", for a context or rule with a `from`
  attribute: a context or rule with a `from` attribute, or its
  [context file](#context-file) or [rule file](#rule-file).
- "leads to", for a prompt that an include or a `subagent` element
  reaches: reaches.
- "unit", for a prompt and the prompts that it includes:
  [prompt](#prompt).
- "Scena XML" and "Scena XML document": [prompt file](#prompt-file).
- "render" and "show", for a diagnostic: [format](#format).
- "entry point" and "initial routine":
  [routine named `main`](#routine-named-main).
- "child", for any subagent: [subagent](#subagent).
- "child order": [document order](#document-order) or
  [list order](#list-order).
- "test", as a verb for what the agent does with a test:
  [decide](#decide).
- "evaluate", for a value or a list: [establish](#establish).
- "finding", for an error: [error](#error).
- "canonical layout": [layout convention](#layout-convention).
- "run" on its own, for an eval run: [eval run](#eval-run).
- "outcome", for an eval run: whether the [eval run](#eval-run) passes.

## Sources

- ISO 704:2022, _Terminology work — Principles and methods_: one term
  for each concept and one concept for each term, definitions that give
  a broader kind and what distinguishes the term from it, that can
  replace the term, that are not circular, and that use only terms
  defined before them.
- ISO 10241-1:2011, _Terminological entries in standards — Part 1:
  General requirements and examples of presentation_: an entry's parts,
  which are its term, its definition, its notes and its source, and the
  status of a term as preferred, admitted or deprecated.
- ISO 1087:2019, _Terminology work and terminology science —
  Vocabulary_: the terms that this page uses for itself, such as
  deprecated term, admitted term and homonymy.
- _Extensible Markup Language (XML) 1.0_, Fifth Edition, and _XML Path
  Language (XPath) 1.0_: the established terms for XML, among them
  element, attribute, child and document order.
- ISO/IEC/IEEE 24765:2017, _Systems and software engineering —
  Vocabulary_: the established terms of software engineering.
- ASD-STE100, _Simplified Technical English_: one meaning for each word,
  a list of the words not to use, each with the word to use instead, and
  a search for those words.
- Eric Evans, _Domain-Driven Design_, Addison-Wesley, 2003: a ubiquitous
  language, which the code shares with the documents and the
  conversations about them.
