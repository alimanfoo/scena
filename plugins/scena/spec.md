# Scena

## Prompts

A prompt is an XML file whose name ends in `.scena.xml` and whose root
element is `prompt`. The `prompt` element holds one or more routines,
each with a `name` attribute. A name is a letter, then letters, digits
and hyphens, and no two routines have the same name.

To perform a prompt, perform its routine named `main`. Perform another
routine only when an instruction says to. If the prompt has no routine
named `main`, perform nothing.

## Routines

A routine is a sequence of one or more instructions, held by a `routine`
element.

To perform a routine, perform its instructions in order.

## Instructions

An instruction is an element that tells the agent what to do.

### Actions

An `action` element is an instruction that holds text stating a piece of
work. To perform an action, do the work.
