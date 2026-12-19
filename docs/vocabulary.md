# Vocabulary

This page is Scena's controlled vocabulary. It sets out the common
language in which the code, the documents, the skills and the issues
describe Scena: the language, the agents that execute it, the tools, and
the people who use them. Everything else uses these terms with these
meanings. A change that needs a new term, or a new meaning for one,
updates this page in the same pull request.

Each term has one entry, and where a field has an established term, the
entry uses it. Most of Scena's terms are defined elsewhere, mostly in
[the specification](spec.md) or [the semantics](semantics.md). Each
section's table lists those terms and links each to its definition,
which is authoritative. Where the specification and the semantics both
define a term, the specification governs, and the semantics interprets
it formally. Each section then defines the terms that are defined
nowhere else, using only terms that come before them. A term that only
one file uses can be defined in that file alone, as the semantics
defines a trace and a witness.

[Replaced words](#replaced-words) lists the words that each term
replaces. A replaced word is not used for its term's concept.

## The harness

| Term           | Defined in                                                                                    |
| -------------- | --------------------------------------------------------------------------------------------- |
| agent          | [Execution environment](semantics.md#execution-environment)                                   |
| model          | [Execution environment](semantics.md#execution-environment)                                   |
| harness        | [Execution environment](semantics.md#execution-environment)                                   |
| session        | [Execution environment](semantics.md#execution-environment)                                   |
| turn           | [Execution environment](semantics.md#execution-environment)                                   |
| input          | [Execution environment](semantics.md#execution-environment)                                   |
| response       | [Execution environment](semantics.md#execution-environment)                                   |
| message        | [Execution environment](semantics.md#execution-environment)                                   |
| tool call      | [Execution environment](semantics.md#execution-environment)                                   |
| result         | [Execution environment](semantics.md#execution-environment)                                   |
| subagent       | [Execution environment](semantics.md#execution-environment)                                   |
| caller         | [Subagent](spec.md#subagent), and [Execution environment](semantics.md#execution-environment) |
| transcript     | [Execution environment](semantics.md#execution-environment)                                   |
| context window | [Execution environment](semantics.md#execution-environment)                                   |
| external state | [Execution environment](semantics.md#execution-environment)                                   |
| user           | [Actors](use-cases.md#actors)                                                                 |

dream calls a harness an agent harness, and an agent a coding agent.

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

| Term                 | Defined in                                                                                                  |
| -------------------- | ----------------------------------------------------------------------------------------------------------- |
| prompt               | [Prompts](spec.md#prompts)                                                                                  |
| prompt file          | [Prompts](spec.md#prompts)                                                                                  |
| routine named `main` | [Prompts](spec.md#prompts)                                                                                  |
| argument             | [Prompts](spec.md#prompts)                                                                                  |
| include              | [Includes](spec.md#includes)                                                                                |
| handler              | [Handlers](spec.md#handlers)                                                                                |
| installed            | [Handlers](spec.md#handlers)                                                                                |
| routine              | [Routines](spec.md#routines)                                                                                |
| parameter            | [Parameters](spec.md#parameters)                                                                            |
| default              | [Parameters](spec.md#parameters)                                                                            |
| instruction          | [Instructions](spec.md#instructions)                                                                        |
| test                 | [Tests](spec.md#tests)                                                                                      |
| condition            | [Tests](spec.md#tests)                                                                                      |
| decide               | [Tests](spec.md#tests)                                                                                      |
| truth value          | [Outcomes](semantics.md#outcomes)                                                                           |
| value                | [Values](spec.md#values), and [Run](semantics.md#run)                                                       |
| literal value        | [Values](spec.md#values), and [Syntax](semantics.md#syntax)                                                 |
| `select` attribute   | [Values](spec.md#values)                                                                                    |
| list                 | [Values](spec.md#values), and [Outcomes](semantics.md#outcomes)                                             |
| item                 | [Values](spec.md#values)                                                                                    |
| current item         | [For-all](spec.md#for-all)                                                                                  |
| active               | [For-all](spec.md#for-all)                                                                                  |
| iteration            | [For-each](spec.md#for-each) and [While](spec.md#while), and [Expansion](semantics.md#expansion)            |
| catch-all            | [Try](spec.md#try), and [Expansion](semantics.md#expansion)                                                 |
| context              | [Context](spec.md#context)                                                                                  |
| rule                 | [Rule](spec.md#rule)                                                                                        |
| in force             | [Contexts and rules](spec.md#contexts-and-rules), and [Contexts and rules](semantics.md#contexts-and-rules) |
| synchronous          | [Subagent](spec.md#subagent)                                                                                |
| report               | [Subagent](spec.md#subagent), and [Outcomes](semantics.md#outcomes)                                         |
| non-interactive      | [Subagent](spec.md#subagent)                                                                                |
| callback             | [Callback](spec.md#callback)                                                                                |
| asynchronous         | [Callback](spec.md#callback)                                                                                |
| task                 | [Callback](spec.md#callback), and [Run](semantics.md#run)                                                   |
| body                 | [Callback](spec.md#callback), and [Run](semantics.md#run)                                                   |
| failure              | [Failure](spec.md#failure)                                                                                  |
| fail                 | [Failure](spec.md#failure)                                                                                  |
| propagate            | [Failure](spec.md#failure)                                                                                  |
| uncaught             | [Failure](spec.md#failure)                                                                                  |
| valid                | [Syntax](semantics.md#syntax)                                                                               |

### context file and rule file

The text file that a context's or a rule's `from` attribute names, which
supplies its text.

### document order

The order in which elements appear in a prompt file.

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

A piece of work that a group executes: an element that a `parallel`
holds, or a `for-all`'s `do` or `subagent` for one item of its list.
Prose about XML says what an element holds. Code that works on XML can
say child, as lxml does.

### suspend and resume

A task suspends at a `yield` or `converse` element when it stops there
until a later user turn, whose input resumes it where it stopped.

### reply

An input that resumes a suspended task.

### ready

A task is ready when it has started and has neither ended nor suspended.

### conversation

The exchange between the user and the agent that a `converse` element
requests, as [Converse](spec.md#converse) describes. A session is not a
conversation.

## Executions

| Term                 | Defined in                            |
| -------------------- | ------------------------------------- |
| execution            | [Executions](semantics.md#executions) |
| subagent's execution | [Executions](semantics.md#executions) |
| run                  | [Run](semantics.md#run)               |
| program order        | [Run](semantics.md#run)               |
| outcome              | [Outcomes](semantics.md#outcomes)     |
| success              | [Outcomes](semantics.md#outcomes)     |
| none                 | [Outcomes](semantics.md#outcomes)     |
| conforms             | [Conditions](semantics.md#conditions) |

Run on its own means the run of a task. One attempt at an eval is an
[eval run](#eval-run).

### invocation

The input that requests the execution of a prompt and gives its
arguments.

### launch

The tool call by which a caller starts a subagent to execute a prompt.

## The tools

| Term                                                         | Defined in                                                         |
| ------------------------------------------------------------ | ------------------------------------------------------------------ |
| specification                                                | [Specification](architecture.md#specification)                     |
| semantics                                                    | [Specification](architecture.md#specification)                     |
| schema                                                       | [Schema](architecture.md#schema)                                   |
| checker                                                      | [Checker](architecture.md#checker)                                 |
| check                                                        | [Checker](architecture.md#checker)                                 |
| formatter                                                    | [Formatter](architecture.md#formatter)                             |
| format                                                       | [Formatter](architecture.md#formatter)                             |
| layout convention                                            | [Formatter](architecture.md#formatter)                             |
| `scena-lang`                                                 | [Command line and pre-commit hooks](command-line.md)               |
| the hooks `scena-format` and `scena-check`                   | [Set up pre-commit hooks](command-line.md#set-up-pre-commit-hooks) |
| the plugin `scena`                                           | [Plugin](architecture.md#plugin)                                   |
| `scena:author`, `scena:check`, `scena:format`, `scena:play`  | [Plugin](architecture.md#plugin)                                   |
| eval                                                         | [Tests and evals](architecture.md#tests-and-evals)                 |
| eval runner                                                  | [Tests and evals](architecture.md#tests-and-evals)                 |
| eval record                                                  | [Tests and evals](architecture.md#tests-and-evals)                 |
| release                                                      | [Releasing](releasing.md)                                          |
| version                                                      | [Versions](releasing.md#versions)                                  |
| interface                                                    | [Versions](releasing.md#versions)                                  |
| the standard's terms: criterion, measure, bar, check, review | [Engineering standard](standard.md)                                |

In the standard, a check is how a criterion is decided, not what the
checker does.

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

| Term                  | Defined in                    |
| --------------------- | ----------------------------- |
| developer             | [Actors](use-cases.md#actors) |
| player                | [Actors](use-cases.md#actors) |
| the use cases' Author | [Actors](use-cases.md#actors) |

### author

Whoever writes a prompt, whether a developer or an agent. The use cases'
Author is an author that is an agent running `scena:author`.

### maintainer

The person responsible for the repository, who decides what it accepts
and when it is released.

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
- "outcome", for an eval run: whether the eval passes.
