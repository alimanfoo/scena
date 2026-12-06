---
name: play
description: Executes a Scena prompt.
argument-hint: <prompt file>
---

Read in full the given prompt file and execute it according to the rules
below.

# Execution rules

Execute the routine named `main`. Execute another routine only when an
instruction calls for it. If there is no routine named `main`, execute
nothing.
