# Changelog

Each release of Scena, newest first, with what it changed for a user.
Changes to the plugin and to `scena-lang` that are listed as unreleased
reach users in the next release. Changes to this site are already live.
The [release document](development/release.md) gives the rules for
versions.

## 0.17.0 (2026-12-23)

### Added

- The documentation site has a page for the security policy.
  ([#284](https://github.com/alimanfoo/scena/pull/284))

### Changed

- The language reference puts each term that it defines in bold, and
  defines it once. The language is unchanged. A prompt is now what its
  file holds together with what the files that it includes hold, and the
  file itself is called a prompt file. A valid prompt, a task, a group
  and a conversation have definitions for the first time. The section on
  failure lists two cases that were stated only elsewhere: a `subagent`
  with a callback whose launch fails, and a `parallel` or a `for-all`
  with a child that fails.
  ([#279](https://github.com/alimanfoo/scena/pull/279))
- The documentation site's pages for those who develop Scena have moved
  to addresses under `/development/`, where `releasing` is now
  `release`, `use-cases` is `behaviour`, and `purpose` replaces `goal`.
  The old addresses do not redirect.
  ([#284](https://github.com/alimanfoo/scena/pull/284),
  [#286](https://github.com/alimanfoo/scena/pull/286),
  [#287](https://github.com/alimanfoo/scena/pull/287))

## 0.16.0 (2026-12-19)

The `goal` element of a `converse` is now `until`, and it states the
condition that ends the conversation. The condition can be an outcome
that the agent works towards, such as "The user has approved the haiku",
or a stop condition that only the user decides, such as "The user
indicates that they are done". After each reply, the conversation ends
when its condition holds, and the `converse` fails when the reply shows
that the condition can no longer come to hold, such as when the user
declines to continue. Otherwise the agent responds and does the work
that the conversation calls for. A conversation's purpose can go in a
`context` or `rule` of the `converse`.
([#271](https://github.com/alimanfoo/scena/pull/271))

This breaks prompts that use `converse`: replace `<goal>` and `</goal>`
with `<until>` and `</until>`. The dream plugin's `dream:sift` skill
uses `converse`, so it needs dream's next release, which comes out
together with this one. Under Codex, which updates each plugin
separately, update dream alongside Scena.

## 0.15.1 (2026-12-18)

Scena is now installed from the `alimanfoo` marketplace in
[alimanfoo/marketplace](https://github.com/alimanfoo/marketplace), which
also lists dream and be, and its install ID is `scena@alimanfoo`.
Scena's own marketplace, `scena`, is gone, so `scena@scena` receives no
further releases. To move, remove the old marketplace, then add the new
one and install from it:

```sh
claude plugin marketplace remove scena
claude plugin marketplace add alimanfoo/marketplace
claude plugin install scena@alimanfoo
```

Under Codex, remove the plugin before its marketplace:

```sh
codex plugin remove scena@scena
codex plugin marketplace remove scena
codex plugin marketplace add alimanfoo/marketplace
codex plugin add scena@alimanfoo
```

The language, the skills and `scena-lang` are unchanged.
([#267](https://github.com/alimanfoo/scena/pull/267))

## 0.15.0 (2026-12-17)

This release adds four things to the language. A `think` element asks
the agent to think something through without a tool call or a message,
and it does not fail; by convention, a `do` states work whose result can
be seen, and deliberation goes in a `think`.
([#245](https://github.com/alimanfoo/scena/pull/245)) A `converse`
element holds a conversation with the user towards a `goal`, over as
many turns as it takes, with its own contexts and rules in force; it
fails if the user ends it, or the user and the agent conclude that the
goal cannot be achieved, before the goal holds.
([#254](https://github.com/alimanfoo/scena/pull/254)) A `context` or a
`rule` can take its text from a UTF-8 text file named by its `from`
attribute, resolved as an include's path is and read when the agent
reads the prompt, and the checker reports a file that it cannot use.
([#247](https://github.com/alimanfoo/scena/pull/247)) A `param` can give
a default value, as a literal or with `select`, so a request, a `call`
or a `subagent` can leave that parameter out.
([#249](https://github.com/alimanfoo/scena/pull/249))

This release also changes the language so that some prompts that were
valid are not: the prompt that a `subagent` executes, the files that it
includes and the prompts of its own subagents hold no `yield`,
`converse`, `whenever` or `callback`, since a subagent receives no input
after its first. The checker reports each one at the `subagent` element.
([#243](https://github.com/alimanfoo/scena/pull/243),
[#254](https://github.com/alimanfoo/scena/pull/254)) By convention, a
path in a prompt's text no longer needs to be a code span.
([#239](https://github.com/alimanfoo/scena/pull/239))

Under Codex, `scena:play` now closes each subagent once it has finished,
so a prompt can launch more subagents in turn than Codex allows open at
once. ([#240](https://github.com/alimanfoo/scena/pull/240)) It says
plainly that a quoted value keeps its line breaks and that `\"` and `\\`
are its only escapes, and that an `exit` in a called routine ends the
whole task. ([#242](https://github.com/alimanfoo/scena/pull/242),
[#235](https://github.com/alimanfoo/scena/pull/235)) Its guidance is
shorter, and the specification and `scena:play` use one term for each
thing. ([#252](https://github.com/alimanfoo/scena/pull/252),
[#234](https://github.com/alimanfoo/scena/pull/234),
[#235](https://github.com/alimanfoo/scena/pull/235))

The documentation site has a page for the command line and the
pre-commit hooks, which the README now points to.
([#256](https://github.com/alimanfoo/scena/pull/256)) The tutorial
teaches `think` with Holmes and Watson, and `converse` on another visit
to the cheese shop, and its examples use `do` for work.
([#228](https://github.com/alimanfoo/scena/pull/228),
[#255](https://github.com/alimanfoo/scena/pull/255))

## 0.14.0 (2026-12-16)

Scena's checker and formatter are now a Python package, `scena-lang`,
published on PyPI, so prompts can be checked and formatted in any
repository, like other code. `scena-lang check` reports each error as
`FILE:LINE: MESSAGE`, or `FILE: MESSAGE` when no line is known, and
`scena-lang format` lays out prompt files, or with `--check` or `--diff`
reports what it would change without writing. Both take files or
directories, default to the current directory, and skip what git
ignores. They exit 0 when they have nothing to report, 1 when `check`
finds errors or `format --check` or `--diff` finds changes, and 2 when
they cannot do their work. This repository also provides the pre-commit
hooks `scena-format` and `scena-check`, and the README says how to use
them and `uvx scena-lang`. The command and the hooks are now part of
Scena's interface. ([#205](https://github.com/alimanfoo/scena/pull/205))

This release changes the language: a prompt's file is encoded in UTF-8
without a byte order mark. The checker and the formatter report a file
in any other encoding as an error, and the formatter no longer keeps
other encodings. ([#205](https://github.com/alimanfoo/scena/pull/205))

The plugin now lives at the root of the repository, and `scena:check`,
`scena:format` and `scena:author` run the package from the plugin's own
copy. The checker prints each file's path normalised, so an error in a
file that several prompts include is reported once. The language
reference's page has moved from `reference` to `spec`.
([#205](https://github.com/alimanfoo/scena/pull/205))

## 0.13.0 (2026-12-15)

This release adds two skills. `scena:format` lays out a prompt file: it
indents the XML, puts a blank line between routines and handlers, and
wraps prose at 72 columns, but keeps Markdown blocks, code spans, quoted
text and literal values as written. `scena:author` formats each prompt
that it writes or changes, once it has checked and reviewed it.
`scena:check` runs the checker on a prompt and reports its diagnostics,
and changes nothing.
([#182](https://github.com/alimanfoo/scena/pull/182),
[#186](https://github.com/alimanfoo/scena/pull/186))

The language is unchanged, and existing prompts stay valid. The
specification gains three conventions. A prompt has the layout that
`scena:format` gives it. Code, such as a command or a path, is a
Markdown code span, and text whose line breaks and indentation must be
kept is a fenced code block. A `say` element is not followed in the run
by another `say` element, even across a branch: one `say` describes both
messages instead. The specification also states that an element with no
content can hold white space, and uses one term for each thing, such as
a subagent's report, a task's body and inputs within a turn.
([#169](https://github.com/alimanfoo/scena/pull/169),
[#172](https://github.com/alimanfoo/scena/pull/172),
[#177](https://github.com/alimanfoo/scena/pull/177))

`scena:play` uses the same terms. While it waits for child reports, it
never schedules a wakeup, which had kept a Claude Code session running
after its prompt had finished. Under Codex, it closes each finished
subagent of a group, where it can, so that the subagent no longer counts
against the limit on open subagents.
([#177](https://github.com/alimanfoo/scena/pull/177))

The semantics agree with the specification that a callback launch
returns before its child ends, and the tutorial states three behaviours
plainly instead of through metaphor. Vulnerabilities can be reported
privately, as the security policy describes.
([#152](https://github.com/alimanfoo/scena/pull/152),
[#156](https://github.com/alimanfoo/scena/pull/156),
[#178](https://github.com/alimanfoo/scena/pull/178))

The tests run on Linux, macOS and Windows. The eval runner records each
run as it finishes, stops when a harness's quota is spent, keeps the
session logs that explain a failing run, and summarises a release's
results. ([#160](https://github.com/alimanfoo/scena/pull/160),
[#166](https://github.com/alimanfoo/scena/pull/166),
[#183](https://github.com/alimanfoo/scena/pull/183),
[#185](https://github.com/alimanfoo/scena/pull/185))

## 0.12.0 (2026-12-14)

This release changes the language, and breaks some prompts. A
`with-param` or an `items` element now gives its value in one of two
ways. A `select` attribute describes a value, which the agent finds out
when the element is executed, as `select="the word in current.txt"`
does. Content is a literal value, which the agent uses exactly as
written, less its indentation: a `with-param` holds the value, and an
`items` element holds one `item` element for each entry of its list. A
`with-param` whose content describes its value now passes the
description itself, so move the description to `select`. An `items`
element that holds text is now an error. An argument of `main` is the
parameter's value, and a value in double quotes can span lines.
`scena:play` passes a literal value to a subagent exactly.
([#142](https://github.com/alimanfoo/scena/pull/142))

The specification gains a convention: text that the agent must write or
say exactly is in double quotes, so that it cannot be read as part of
the sentence. ([#141](https://github.com/alimanfoo/scena/pull/141))

The checker accepts valid prompts with chains of calls, includes or
subagents of any depth, where it crashed on chains deeper than about
1,000. ([#135](https://github.com/alimanfoo/scena/pull/135))

The changelog is a page of the documentation site, and Scena is
described everywhere as a scripting language for agents, with a real
session on the home page.
([#134](https://github.com/alimanfoo/scena/pull/134),
[#140](https://github.com/alimanfoo/scena/pull/140))

The evals quote the literals they check, and require no concurrency that
the specification does not guarantee. The eval runner stops commands
left running when a turn times out. Each minor or major release now
measures every criterion of the standard and records the results.
([#121](https://github.com/alimanfoo/scena/pull/121),
[#124](https://github.com/alimanfoo/scena/pull/124),
[#125](https://github.com/alimanfoo/scena/pull/125),
[#128](https://github.com/alimanfoo/scena/pull/128),
[#138](https://github.com/alimanfoo/scena/pull/138))

## 0.11.1 (2026-12-12)

`scena:author` reviews arguments for ambiguous wording, and `scena:play`
clarifies when to bind an argument's value and when to deliver a `say`
message. For grouped work, it reads files only when needed to resolve an
argument. A group containing only subagents can use either foreground or
background launches in Claude Code. The language is unchanged.
([#115](https://github.com/alimanfoo/scena/pull/115),
[#116](https://github.com/alimanfoo/scena/pull/116))

Scena has a published
[documentation site](https://alimanfoo.github.io/scena/) with
installation instructions, playable examples and the language reference.
([#108](https://github.com/alimanfoo/scena/pull/108),
[#109](https://github.com/alimanfoo/scena/pull/109),
[#110](https://github.com/alimanfoo/scena/pull/110),
[#111](https://github.com/alimanfoo/scena/pull/111))

The release evals run each case twice per harness and give longer turn
limits to cases that have timed out. The callback, parallel failure and
subagent argument evals state their expected output more precisely.
([#102](https://github.com/alimanfoo/scena/pull/102),
[#103](https://github.com/alimanfoo/scena/pull/103),
[#115](https://github.com/alimanfoo/scena/pull/115))

## 0.11.0 (2026-12-10)

`parallel` runs two or more independent children together as capacity
permits. Each child can be a `do` executed by the caller or a fresh
`subagent`. The caller waits for all started work before continuing. On
success, subagent reports follow document order. On failure, the group
identifies every failed child and its reason.
([#91](https://github.com/alimanfoo/scena/pull/91),
[#99](https://github.com/alimanfoo/scena/pull/99))

`for-all` runs a `do` or a `subagent` once per entry of a list,
including duplicates. It reads the list once and can limit active
iterations with `max-concurrent`. Reports follow list order.
([#93](https://github.com/alimanfoo/scena/pull/93),
[#99](https://github.com/alimanfoo/scena/pull/99))

A single `subagent` can have a `callback`. The caller continues after
launch, and the child's report starts the callback as a separate task,
even if the launching task has ended.
([#96](https://github.com/alimanfoo/scena/pull/96))

A top-level `whenever` installs a handler for subsequent user turns.
Matching handlers run in declaration order before the new input resumes
tasks already waiting at `yield`. Handlers remain installed after `main`
finishes. A prompt can consist entirely of handlers.
([#97](https://github.com/alimanfoo/scena/pull/97))

The release workflow reviews the candidate before running the evals for
both skills on both harnesses in parallel.
([#100](https://github.com/alimanfoo/scena/pull/100))

## 0.10.0 (2026-12-10)

The language gains `subagent` and parameters on `main`.

A `subagent` instruction names another prompt in its `from` attribute,
resolved relative to the file that holds the instruction, and supplies
one `with-param` for each parameter of that prompt's `main`. A fresh
agent executes the prompt with those arguments while the caller waits.
Only the arguments pass to the subagent. Its final message is the
instruction's result, and its `return`, `exit` or `yield` ends only its
own execution. The instruction fails if the subagent cannot launch, ends
with an uncaught failure, or produces no final message. Prompts cannot
run themselves as subagents, directly or through other prompts.
([#82](https://github.com/alimanfoo/scena/pull/82))

A prompt's `main` may declare parameters. An execution request supplies
exactly one argument for each, using `--<name> <value>` with
`scena:play`. The checker validates the prompts that subagents run,
including their arguments and cycles, and `scena:author` writes those
prompts along with the caller.
([#82](https://github.com/alimanfoo/scena/pull/82))

The repository's `$release` skill runs the release process as a Scena
prompt. The eval runner creates unique run directories and rejects
nonpositive run counts before writing records.
([#83](https://github.com/alimanfoo/scena/pull/83),
[#85](https://github.com/alimanfoo/scena/pull/85))

## 0.9.0 (2026-12-09)

The language gains `return`, `exit` and `yield`.

In the language, a `return` element ends the routine that holds it, and
the execution carries on after the `call` that called the routine; a
`return` in the routine named `main` ends the execution of the prompt.
An `exit` element ends the execution of the prompt, from any depth. No
`try` element catches either, and no instruction follows one in the same
sequence of instructions.
([#76](https://github.com/alimanfoo/scena/pull/76))

In the language, a `yield` element ends the agent's turn and suspends
the execution until the next input, such as the user's reply. That
input, whatever it says, resumes the execution after the `yield`, and
the instructions that follow can refer to it, so a `say` before a
`yield` can ask a question, and a test after it can decide whether the
reply answers it. If no input follows, the execution is not resumed, and
nothing fails. ([#78](https://github.com/alimanfoo/scena/pull/78))

The checker reports an instruction that follows a `return` or an `exit`
in the same sequence of instructions, since it is never executed.
([#76](https://github.com/alimanfoo/scena/pull/76))

`scena:play` tells the player how to execute `return`, `exit` and
`yield`. ([#76](https://github.com/alimanfoo/scena/pull/76),
[#78](https://github.com/alimanfoo/scena/pull/78))

## 0.8.0 (2026-12-09)

The language gains failure, with `try`, `catch` and `assert`.

In the language, a `do` element fails when its work is not achieved,
judged by whether the state that it asks for holds after it; a test, an
`items` or a `with-param` element fails when the agent cannot establish
what it asks for; and an `assert` element, a new instruction, fails when
its condition does not hold, or cannot be established. A failure
propagates outward, through the elements and routines that hold it,
until a `try` element catches it: a `try` holds instructions, then one
or more `catch` elements, and the first whose `test`, decided about the
failure, holds, or the catch-all, with no test, handles it. A failure
that no `try` catches ends the execution, and the agent's last message
reports it. ([#72](https://github.com/alimanfoo/scena/pull/72))

In the documents, one execution of a loop's instructions is now called
an iteration, not a pass.
([#72](https://github.com/alimanfoo/scena/pull/72))

The checker reports an `assert` that holds no text.
([#72](https://github.com/alimanfoo/scena/pull/72))

`scena:play` has the player check that the state that a `do` asks for
holds, rather than trust what a command reported, and tells it how to
handle a failure. ([#72](https://github.com/alimanfoo/scena/pull/72))

## 0.7.0 (2026-12-09)

The language gains `include`.

In the language, an `include` element, at the start of a prompt, names
another prompt's file, by a path relative to the file that holds it. The
contexts, rules and routines of the included prompt, and of the prompts
that it includes, are the including prompt's too, and a file that more
than one include names is included once. An included prompt has no
routine named `main`, and each call in a file names a routine of that
file or of the files that it includes. A prompt need no longer hold a
routine, so that a file can hold only contexts and rules for other
prompts to include. ([#65](https://github.com/alimanfoo/scena/pull/65))

In the language, a parameter named in a routine's context or rule means
the value that the routine is given, also while the context or rule is
in force in a routine that it calls.
([#66](https://github.com/alimanfoo/scena/pull/66))

The checker checks a prompt with the files that it includes, and reports
each error in the file where it is: an include of a file that cannot be
read, a cycle of includes, an included prompt with a routine named
`main`, two routines of one name in different files, and a call that
names no routine of its file or of the files that it includes.
([#65](https://github.com/alimanfoo/scena/pull/65))

`scena:play` reads the files that a prompt includes, and `scena:author`
writes them. ([#65](https://github.com/alimanfoo/scena/pull/65))

## 0.6.0 (2026-12-09)

The language gains loops, and contexts and rules.

In the language, a `for-each` element holds an `items` element, whose
text describes a list, which is found out when the `for-each` is
reached, then instructions, which are executed once for each item, in
the list's order. A `while` element holds a `test`, then instructions,
which are executed while the test holds, up to the number of times that
its required `limit` attribute gives.
([#58](https://github.com/alimanfoo/scena/pull/58))

In the language, a `context` element states information, and a `rule`
element a constraint. Either can come at the start of the prompt, where
it is in force throughout, or of a routine, after its parameters, where
it is in force while the routine is executed, including in the routines
that it calls. A context requests nothing, and a rule restricts
everything that the agent does while it is in force.
([#60](https://github.com/alimanfoo/scena/pull/60))

The checker reports an `items`, a `context` or a `rule` element that
holds no text. ([#58](https://github.com/alimanfoo/scena/pull/58),
[#60](https://github.com/alimanfoo/scena/pull/60))

`scena:play` tells the player how to execute loops, finishing each pass
before the next, and how to read contexts and rules.
([#58](https://github.com/alimanfoo/scena/pull/58),
[#60](https://github.com/alimanfoo/scena/pull/60))

## 0.5.0 (2026-12-08)

The language gains `if` and `choose`.

In the language, an `if` element holds a `test`, then a branch of one or
more instructions, which is executed if the test holds. A `choose`
element holds one or more `when` elements, each with a test and a
branch, then perhaps an `otherwise` element with a branch: the branch of
the first `when` whose test holds is executed, or, if none holds, that
of the `otherwise`. A test is decided when it is reached, by finding out
whether its condition holds, and the agent does nothing to make it hold
or not hold. ([#51](https://github.com/alimanfoo/scena/pull/51))

The checker reports a `test` that holds no text.
([#51](https://github.com/alimanfoo/scena/pull/51))

`scena:play` has the player work through the instructions one at a time,
making no tool call for an instruction until those of the instruction
before it have returned their results, and finish a branch before the
instruction after it. It has the player write a `say` element's message
in the text of its response, before any tool call of the instruction
after it. ([#48](https://github.com/alimanfoo/scena/pull/48),
[#49](https://github.com/alimanfoo/scena/pull/49),
[#51](https://github.com/alimanfoo/scena/pull/51))

## 0.4.0 (2026-12-08)

The language gains parameters.

In the language, a routine declares its parameters in `param` elements,
before its instructions, and each `call` gives each of them a value in a
`with-param` element. The text of a `with-param` gives what it refers to
when the call is executed, before any of the routine's instructions are,
read in the context of the call. The routine's text refers to the value
by the parameter's name. The routine named `main` has no parameters.
([#44](https://github.com/alimanfoo/scena/pull/44))

The checker reports two parameters of a routine, or two `with-param`
elements of a call, with the same name; a parameter of `main`; a
`with-param` with no text; a `with-param` that names no parameter of the
routine; and a parameter that a call gives no value for.
([#44](https://github.com/alimanfoo/scena/pull/44))

`scena:play` has the player work out each value before it does any of
the routine's work. ([#44](https://github.com/alimanfoo/scena/pull/44))

## 0.3.0 (2026-12-07)

The language gains `call`.

In the language, a `call` element names a routine of the prompt, whose
instructions are executed in place of the call. A routine can be called
more than once, and from a routine that is itself called, but no routine
calls itself, directly or through other routines.
([#42](https://github.com/alimanfoo/scena/pull/42))

The checker reports a call that names no routine of the prompt, and each
cycle of routines that call one another.
([#42](https://github.com/alimanfoo/scena/pull/42))

## 0.2.0 (2026-12-07)

The language gains `say`, and `action` is renamed `do`, so a prompt
written for 0.1.0 must be changed to use `do`.

In the language, a `say` element is an instruction that describes
something to say, which the agent says in a message, in order with the
instructions around it. An instruction's text is read in the context of
the whole prompt, and cannot cause an instruction to be executed,
skipped or repeated. A prompt is now said to be executed, not performed.
([#39](https://github.com/alimanfoo/scena/pull/39))

The checker reports a `do` or `say` element that holds no text.
([#39](https://github.com/alimanfoo/scena/pull/39))

## 0.1.0 (2026-12-06)

The first release. It defines prompts, routines and actions, and
provides the plugin's two skills, for Claude Code and Codex.

In the language, a prompt is an XML file, with no document type
declaration, whose root element, `prompt`, holds named routines. When a
prompt is performed, its routine named `main` is performed, and a
routine's actions are performed in order.
([#16](https://github.com/alimanfoo/scena/pull/16),
[#19](https://github.com/alimanfoo/scena/pull/19),
[#23](https://github.com/alimanfoo/scena/pull/23))

`scena:play` performs a prompt.
([#18](https://github.com/alimanfoo/scena/pull/18),
[#19](https://github.com/alimanfoo/scena/pull/19))

`scena:author` writes a prompt to the file that the user names, runs the
checker on it, and reviews it. The checker is part of the plugin, and
runs with uv. ([#26](https://github.com/alimanfoo/scena/pull/26),
[#30](https://github.com/alimanfoo/scena/pull/30))
