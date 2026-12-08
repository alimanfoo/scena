---
name: play
description: Executes a Scena prompt.
argument-hint: <prompt file>
---

Read in full the given prompt file, then execute it as described below.

## routine

A `routine` element defines a sequence of instructions to be executed in
order. The order of instructions within the routine defines the sequence
of execution steps. Work through the instructions one at a time,
including those inside an `if`, a `when` or an `otherwise`. Do not make
a tool call for an instruction until those of the instruction before it
have returned their results, and never do the work of two instructions
in one tool call. A later instruction can depend on what an earlier one
produced, so a plan made in advance for several instructions can be
wrong.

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
are ready to do.

## call

A `call` element is an instruction to execute a routine. When you reach
a `call` instruction, first work out the value of each parameter. The
text of a `with-param` describes the value, which need not be the text
itself: if it refers to something, such as what a file holds, find out
what that is at that point, before you do any of the routine's work.
Then execute the instructions of the routine that it names, in order,
reading each parameter's name in them as that value. Then carry on with
the instruction after the `call`.

## if

An `if` element is an instruction to do some work only if a condition
holds. When you reach an `if` instruction, decide its `test`: find out
whether the condition that it describes holds at that point, once the
instructions before it have returned their results, doing nothing to
make it hold or not hold. If it holds, execute the instructions that
follow the `test`, in order. Then, once the last of them has returned
its results, carry on with the instruction after the `if`.

## choose

A `choose` element is an instruction to do the work of one of several
branches. When you reach a `choose` instruction, decide the `test` of
each `when` element in turn, as for an `if`, until one holds, and
execute the instructions of that `when` element, in order. If none
holds, execute those of the `otherwise` element, if there is one. Then,
once the last of them has returned its results, carry on with the
instruction after the `choose`.
