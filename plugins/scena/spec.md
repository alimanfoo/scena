# Scena

## Prompts

A prompt is an XML file whose name ends in `.scena.xml`, which has no
document type declaration, and whose root element is `prompt`. The
`prompt` element holds one or more routines, each with a `name`
attribute. A name is one of the letters `a` to `z` or `A` to `Z`,
followed by any number of those letters, the digits `0` to `9` and
hyphens, in any order. No two routines have the same name.

When a prompt is performed, its routine named `main` is performed. Any
other routine is performed only when an instruction calls for it. If the
prompt has no routine named `main`, nothing is performed.

## Routines

A routine is a `routine` element, which holds a sequence of one or more
instructions. The instructions of a routine are performed in order, each
one once.

## Instructions

An instruction is an element that states something for the agent to do.

### Actions

An `action` element is an instruction that holds text stating a piece of
work. When an action is performed, the agent does the work, and uses its
judgement as to how.
