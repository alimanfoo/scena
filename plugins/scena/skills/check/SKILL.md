---
name: check
description: Checks a Scena prompt for errors without changing it.
argument-hint: <prompt file>
---

Run [the checker](scripts/check.py) with `uv run`, passing the path of
the prompt file the user names. Report diagnostics verbatim in a code
block. If the checker succeeds with no output, say that it found no
errors. Leave the prompt and its related files unchanged.
