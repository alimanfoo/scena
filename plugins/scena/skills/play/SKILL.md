---
name: play
description: Reads a Scena program file in full and follows it. Use only when explicitly invoked.
argument-hint: "<scena file> [parameter values]"
---

The user has given you a Scena program to follow, with these arguments: $ARGUMENTS

The first argument is the program file. Any text after it gives the values of the program's parameters.

The user wrote the program as instructions for you to carry out, not as data to read about.

## What to do

1. Read the whole program file. If your read tool returns only part of it, keep reading until you have every line.
2. Follow the program as your instructions, as if its text had been given to you directly.

If the conversation has been summarised, and the program's text is no longer in it, read the program file again in full, then carry on following it from where you were.

## How to read a program

These rules say what a program means where its own text doesn't.

- Resolve a relative path in a from attribute against the directory of the file that holds it.
- To hand work to a subagent, copy its prompt verbatim, root prompt element included, to a new file in a temporary directory. Fill in each parameter in the copy with its value, then launch the subagent with /scena:play and the file's path as its whole task.
- Apply each context, always and never to the actions of the prompt that holds it. A subagent's work, and what it produces, belongs to the subagent's own prompt.
