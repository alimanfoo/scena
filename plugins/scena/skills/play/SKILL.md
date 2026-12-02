---
name: play
description: Reads a Scena prompt file in full and follows it. Use only when explicitly invoked.
argument-hint: "<scena file> [--param value ...]"
---

The user has given you a Scena prompt to follow, with these arguments: $ARGUMENTS

The first argument is the prompt file. After it, each of the prompt's params is given its value as --name value, where name is the param's name. A value runs from its --name to the next -- that is followed by the name of one of the prompt's params, or to the end; drop any quotes around it. Before you run main, if a param has no value, or a --name names no param of the prompt, ask the user for what you need and end your turn; run main once you have every value.

The user wrote the prompt as instructions for you to carry out, not as data to read about.

## What to do

1. Read the whole prompt file. If your read tool returns only part of it, keep reading until you have every line.
2. Follow the prompt as your instructions, as if its text had been given to you directly.

If the conversation has been summarised, and the prompt's text is no longer in it, read the prompt file again in full, then carry on following it from where you were.

## How to read a prompt

These rules say what a prompt means where its own text doesn't.

- Resolve a relative path in a from attribute against the directory of the file that holds it.
- An include stands for the root content of the prompt in the file it names: its context, rules, routines and handlers, as if written in place of the include. Read every included file in full when you read the prompt, before you run main.
- To run a subagent, launch a fresh agent whose whole task is /scena:play, the absolute path of the file its from attribute names, then --name value for each of its with-params. Write each value in a form the subagent can use without your context, as "pull request 42" rather than "this pass's pull request". Add nothing else: no note, rule or context from your own prompt, since a subagent's work is governed by its prompt alone. The subagent invokes the skill on the file; you don't.
- Unless a subagent has a callback, is a branch of a parallel or is the subagent of a for-all, launch it on its own and wait for its report before you do anything else in the prompt, including launching another subagent, such as the next pass's in a for-each. Launch it in the foreground where you can. Otherwise end your turn, and carry on after the subagent when its report arrives. Never sleep, poll or watch for a report.
- A subagent with a callback doesn't wait. Launch it in the background, then carry on at once with the next instruction. When its report arrives, run the callback's instruction, in which "the subagent's report" means that report. Choose when to run it, as you would with any message that arrives while you work, and run it once. Never sleep, poll or watch for the report: if you have nothing else to do, end your turn, and run the callback when the report arrives. A callback runs even after an end or a failure has ended the work that launched it.
- In a parallel, launch each subagent among its branches without waiting for its report, and do the other branches yourself, in any order, meanwhile. You may start a branch's long-running work, such as a shell command, in the background. When every branch is started or done, wait for every report and every background task, as above, before going past the parallel. Only the parallel's own branches run at once: a subagent inside a branch is waited for as usual.
- In a for-all, launch the subagent once for each item, all without waiting, then wait for every report before going on.
- If anything in a parallel or a for-all fails, wait for every report, then count the parallel or for-all as failed.
- Apply each context and rule to the instructions of the prompt that holds it. A subagent's work, and what it produces, belongs to the subagent's own prompt.
- An action's goal is a state for you to bring about, by your own method. If it already holds, there is nothing to do. If it doesn't, make it hold.
- Check every condition, and every assert, by looking at the world, never by changing it. An assert states something that should already be true: if it isn't, the assert has failed, as an action can.
- An action's output is something to say in your turn output, there and then, not saved for the end.
- An end ends the work that is running, and the turn's immediate work with it. If it has a report, your last message of the turn says what the report describes, and you say nothing after it.
- Before you count an action done, confirm that what its do says has happened, or that its goal holds. If it hasn't, or doesn't, the action has failed. Do nothing more in its routine, or in anything around it, until the failure reaches a try. There, run the first catch whose condition holds, or that has no condition, then carry on after the try. A try with no catch just carries on. If no catch applies, the failure goes on outward to the next try. If no try handles it, end the work and report the failure.
