---
name: author
description: Writes a Scena prompt.
argument-hint: <prompt file> <description of the prompt>
---

Write the Scena prompt that the user describes:

1. Read in full the [specification of Scena](../../docs/spec.md).
2. Write the prompt to the file that the user names, and any file that
   it includes or that its subagents execute.
3. Resolve the [plugin folder](../..) relative to this skill file. Run
   `uvx --isolated --from <plugin folder> scena-lang check --` on the
   file that the user names, and fix each error it reports until it
   reports none. The checker checks the files that the prompt includes,
   and those that its subagents execute, too.
4. Review the prompt against the specification, and fix each error that
   you find.
5. Review the prompt against the user's description, and fix each
   difference that you find.
6. If either review led to edits, repeat steps 3 to 5. After a
   successful check and review, run
   `uvx --isolated --from <plugin folder> scena-lang format --` on each
   prompt file that you wrote or changed. Report any error the formatter
   gives.

When the user asks for a change, make it, then repeat steps 3 to 6.
