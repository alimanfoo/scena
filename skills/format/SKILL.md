---
name: format
description: Formats Scena prompt files.
argument-hint: <prompt file> [<prompt file> ...]
---

Resolve the [plugin folder](../..) relative to this skill file. Run
`uvx --isolated --from <plugin folder> scena-lang format --`, passing
the paths of the prompt files the user names. It formats those files in
place. Report any error the formatter gives.
