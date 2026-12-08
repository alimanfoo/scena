# Scena

## Prompts

A prompt is an XML file, which has no document type declaration, and
whose root element is `prompt`. The `prompt` element holds one or more
routines, each with a `name` attribute. A name is one of the letters `a`
to `z` or `A` to `Z`, followed by any number of those letters, the
digits `0` to `9` and hyphens, in any order. No two routines have the
same name. By convention, a prompt's file name ends in `.scena.xml`.

When a prompt is executed, its routine named `main` is executed. Any
other routine is executed only when it is called. If the prompt has no
routine named `main`, nothing is executed.

## Routines

A routine is a `routine` element, which holds zero or more parameters,
then a sequence of one or more instructions. Each time a routine is
executed, its instructions are executed in order, each one once.

## Parameters

A parameter is a `param` element, which holds no content, and whose
`name` attribute is a name, as a routine's is. No two parameters of a
routine have the same name, and the routine named `main` has none. Each
time a routine is executed, each of its parameters has a value, and the
parameter's name, in the text of the routine's instructions, means that
value.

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
thinking or in a tool call.

### Call

A `call` element is an instruction whose `routine` attribute names a
routine of the prompt, and which holds one `with-param` element for each
parameter of that routine, and nothing else. A `with-param` element's
`name` attribute names one of the routine's parameters, and it holds
text, which gives the parameter's value: what the text refers to when
the call is executed, before any of the routine's instructions are, read
in the context of the call. When a `call` element is executed, the
instructions of the routine that it names are executed in place of the
call, with those values. No routine calls itself, either directly or
through the routines that it calls.
