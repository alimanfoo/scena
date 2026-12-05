---
name: author
description: Writes a Scena prompt.
argument-hint: <prompt file> <description of the prompt>
---

Write the Scena prompt that the user describes:

1. Read in full the [specification of Scena](../../spec.md).
2. Write the prompt to the file that the user names.
3. Run [the checker](scripts/check.py) on the file with `uv run`, and
   fix each error that it reports, until it reports none.
4. Review the prompt against the specification, and fix each error that
   you find.
5. Review the prompt against the user's description, and fix each
   difference that you find.

When the user asks for a change, make it, then repeat steps 3 to 5.
