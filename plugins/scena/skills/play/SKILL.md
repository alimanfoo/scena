---
name: play
description: Executes a Scena prompt.
argument-hint: <prompt file>
---

Read in full the given prompt file, then execute it as described below.

## routine

A `routine` defines a named sequence of instructions to be executed in
the given order.

Execution starts at the routine named `main`.

Any other routine is executed only when an instruction calls it.

If there is no routine named `main`, there is nothing to execute.

## do

A `do` element is an instruction to do a piece of work. Execute it, and
use your judgement as to how.

## say

A `say` element is an instruction to tell the user something. When you
reach it, tell them what it describes, as you would tell them about your
progress or what you are about to do next, and carry on.
