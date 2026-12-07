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

Execute the instructions one at a time, in order, and finish each before
you start the next. A `say` element is finished when you have written
its message, so write it before you make any tool call for a later
instruction, even when it is the first instruction.
