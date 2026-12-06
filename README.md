# Scena

Scena is a language for prompts that makes their control flow explicit
and leaves the rest as prose. An agent reads and performs a Scena prompt
directly, and a checker detects errors in it before it runs.
[docs/goal.md](docs/goal.md) explains why, and the
[specification](plugins/scena/spec.md) defines the language.

```xml
<prompt>
  <routine name="main">
    <action>Run the tests, and note each one that fails.</action>
    <action>Fix the cause of each failure that you noted.</action>
  </routine>
</prompt>
```

## Install

Scena is a plugin for Claude Code and Codex. Its checker needs
[uv](https://docs.astral.sh/uv/).

```sh
claude plugin marketplace add alimanfoo/scena
claude plugin install scena@scena
```

```sh
codex plugin marketplace add alimanfoo/scena
codex plugin add scena@scena
```

## Use

To have an agent write a prompt to a file, check it and review it:

```text
/scena:author tests.scena.xml a prompt that fixes the failing tests
```

To have an agent perform a prompt:

```text
/scena:play tests.scena.xml
```

Under Codex, write `$scena:author` and `$scena:play`. In Codex's default
sandbox, the checker cannot run: uv needs network access to fetch the
checker's dependency, and write access to its cache.
