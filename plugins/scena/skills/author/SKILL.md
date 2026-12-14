---
name: author
description: Writes a Scena prompt.
argument-hint: <prompt file> <description of the prompt>
---

Write the Scena prompt that the user describes:

1. Read in full the [specification of Scena](../../spec.md).
2. Write the prompt to the file that the user names, and any file that
   it includes or that its subagents execute.
3. Run [the checker](scripts/check.py) with `uv run` on the file that
   the user names, and fix each error that it reports, until it reports
   none. The checker checks the files that the prompt includes, and
   those that its subagents execute, too.
4. Review the prompt against the specification, and fix each error that
   you find.
5. Review the prompt against the user's description, and fix each
   difference that you find.

When reviewing a `with-param`, clarify any wording that can be read as
both literal text and a description of a value. In any other element,
put literal text in double quotes, as in
`Add the heading "Release notes" to README.md.`

When the user asks for a change, make it, then repeat steps 3 to 5.
