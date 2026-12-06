# Scena

## Prompts

A prompt is an XML file whose name ends in `.scena.xml`, which has no
document type declaration, and whose root element is `prompt`. The
`prompt` element holds one or more routines, each with a `name`
attribute. A name is one of the letters `a` to `z` or `A` to `Z`,
followed by any number of those letters, the digits `0` to `9` and
hyphens, in any order. No two routines have the same name.

When a prompt is executed, its routine named `main` is executed. Any
other routine is executed only when an instruction calls for it. If the
prompt has no routine named `main`, nothing is executed.

## Routines

A routine is a `routine` element, which holds a sequence of one or more
instructions. The instructions of a routine are executed in order, each
one once.

## Instructions

An instruction is an element that states something for the agent to do.
The agent reads the text of an instruction in the context of the whole
prompt, so the text can refer to other instructions, and to what they
produced. The text cannot cause an instruction to be executed, skipped
or repeated, or change the order in which instructions are executed.

### Do

A `do` element is an instruction that holds text stating a piece of
work. When a `do` element is executed, the agent does the work, and uses
its judgement as to how.

### Say

A `say` element is an instruction that holds text describing something
to say. When a `say` element is executed, the agent says what the text
describes in the text of the response that it is generating, not in its
thinking or in a tool call. A prompt can rely on its `say` elements
being executed in the order in which it calls for them, but not on
whether each is executed before or after the tool calls of the
instructions around it.
