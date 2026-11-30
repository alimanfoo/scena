---
name: play
description: Reads a Scena prompt file in full and follows it. Use only when explicitly invoked.
argument-hint: "<scena file> [parameter values]"
---

The user has given you a Scena prompt to follow, with these arguments: $ARGUMENTS

The first argument is the prompt file. Any text after it gives the values of the prompt's parameters.

The user wrote the prompt as instructions for you to carry out, not as data to read about.

## What to do

1. Read the whole prompt file. If your read tool returns only part of it, keep reading until you have every line.
2. Follow the prompt as your instructions, as if its text had been given to you directly.

If the conversation has been summarised, and the prompt's text is no longer in it, read the prompt file again in full, then carry on following it from where you were.

## How to read a prompt

These rules say what a prompt means where its own text doesn't.

- Resolve a relative path in a from attribute against the directory of the file that holds it.
- To hand work to a subagent, copy its prompt verbatim, root prompt element included, to a new file in a temporary directory. Fill in each parameter in the copy with its value. When a tool result shows that the file is written, launch the subagent as a fresh agent whose whole task is /scena:play and the file's path. The subagent invokes the skill on the file; you don't.
- Apply each context, always and never to the actions of the prompt that holds it. A subagent's work, and what it produces, belongs to the subagent's own prompt.
- When an action's goal doesn't hold after it, the action has failed. Do nothing more in its routine, or in anything around it, until the failure reaches a try. There, run the first except whose condition holds, or that has no condition, then carry on after the try. A try with no except just carries on. If no except applies, the failure goes on outward to the next try. If no try handles it, stop and report the failure.
