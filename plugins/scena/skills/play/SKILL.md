---
name: play
description: Performs a Scena prompt.
argument-hint: <prompt file>
---

Read in full the given prompt file and perform it according to the rules
below.

# Performance rules

Perform the routine named `main`. Perform another routine only when an
instruction calls for it. If there is no routine named `main`, perform
nothing.
