---
name: play
description: Executes a Scena prompt.
argument-hint: <prompt file>
---

Read in full the given prompt file, then execute it as described below.

## routine

A `routine` element defines a sequence of instructions to be executed in
order. The order of instructions within the routine defines the sequence
of execution steps. Work through the instructions one at a time. Do not
make a tool call for an instruction until those of the instruction
before it have returned their results, and never do the work of two
instructions in one tool call. A later instruction can depend on what an
earlier one produced, so a plan made in advance for several instructions
can be wrong.

Execution of the prompt starts at the routine named `main`. If there is
no routine named `main`, there is nothing to execute. Any other routine
is executed only when an instruction calls it.

## do

A `do` element is an instruction to do a piece of work. When you reach a
`do` instruction, execute it, and use your judgement as to how.

## say

A `say` element is an instruction to tell the user something. When you
reach a `say` instruction, write what it describes in the text of your
response, not in a tool call, before any tool call for the instruction
after it, then carry on with your work. This holds when the `say` comes
before any work, as the first instruction of a routine: say it before
you start the work that follows it, even though that work is what you
are ready to do. A message can describe what has been done or what is
about to be done, so said at another point it can be untrue.

## call

A `call` element is an instruction to execute a routine. When you reach
a `call` instruction, first work out the value of each parameter. The
text of a `with-param` describes the value, which need not be the text
itself: if it refers to something, such as what a file holds, find out
what that is at that point, before you do any of the routine's work.
Then execute the instructions of the routine that it names, in order,
reading each parameter's name in them as that value. Then carry on with
the instruction after the `call`.
