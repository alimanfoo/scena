---
name: play
description: Executes a Scena prompt.
argument-hint: <prompt file>
---

Read in full the given prompt file, then execute it as described below.

## routine

A `routine` element defines a sequence of instructions to be executed in
order. The order of child elements within the routine defines the
sequence of execution steps. Work through the instructions step by step,
ensuring each is complete before starting the next.

Execution of the prompt starts at the routine named `main`. If there is
no routine named `main`, there is nothing to execute. Any other routine
is executed only when an instruction calls it.

## do

A `do` element is an instruction to do a piece of work. When you reach a
`do` instruction, execute it, and use your judgement as to how.

## say

A `say` element is an instruction to tell the user something. When you
reach a `say` instruction, tell the user what it describes immediately,
then carry on with your work.

## call

A `call` element is an instruction to execute a routine. When you reach
a `call` instruction, first work out what the text of each `with-param`
refers to at that point. Then execute the instructions of the routine
that it names, in order, reading each parameter's name in them as that
value. Then carry on with the instruction after the `call`.
