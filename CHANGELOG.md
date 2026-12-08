# Changelog

Each release of Scena, newest first, with what it changed for a user.
[docs/releasing.md](docs/releasing.md) gives the rules for versions.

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
