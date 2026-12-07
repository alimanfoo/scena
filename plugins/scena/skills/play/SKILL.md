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

A `do` element is an instruction to do a piece of work. When you reach a
`do` instruction, execute it, and use your judgement as to how.

## say

A `say` element is an instruction to tell the user something. When you
reach a `say` instruction, tell the user what it describes, as you would
normally talk to them about your progress or what you are about to do
next, then carry on with your work.
