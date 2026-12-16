---
name: check
description: Checks a Scena prompt for errors without changing it.
argument-hint: <prompt file>
---

Resolve the [plugin folder](../..) relative to this skill file. Run
`uvx --isolated --from <plugin folder> scena-lang check --`, passing the
path of the prompt file the user names. Report diagnostics verbatim in a
code block. If the checker succeeds with no output, say that it found no
errors. Leave the prompt unchanged, along with the files that it
includes or that its subagents execute.
