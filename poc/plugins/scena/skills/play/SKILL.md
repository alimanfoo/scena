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
2. Check the arguments against the prompt's params, before you do anything the prompt asks. If a param has no value, or a --name names no param of the prompt, ask the user for what you need and end your turn.
3. Follow the prompt as your instructions, as if its text had been given to you directly.

If the conversation has been summarised, and the prompt's text is no longer in it, read the prompt file again in full, then carry on following it from where you were.

## How to read a prompt

These rules say what a prompt means where its own text doesn't.

- Resolve a relative path in a from attribute against the directory of the file that holds it.
- An include stands for the root content of the prompt in the file it names: its context, rules, routines and handlers, as if written in place of the include. Read every included file in full when you read the prompt, before you run main.
- To run a subagent, launch a fresh agent whose whole task is /scena:play, the absolute path of the file its from attribute names, then --name value for each of its with-params. Write each value in a form the subagent can use without your context, as "pull request 42" rather than "this pass's pull request". Add nothing else: no note, rule or context from your own prompt, since a subagent's work is governed by its prompt alone. The subagent invokes the skill on the file; you don't.
- Unless a subagent has a callback, is a branch of a parallel or is the subagent of a for-all, launch it on its own and wait for its report before you do anything else in the prompt, including launching another subagent, such as the next pass's in a for-each. Wait as the section below says for your harness, then carry on after the subagent.
- A subagent with a callback doesn't wait. Launch it, then carry on at once with the next instruction. When its report arrives, run the callback's instruction, in which "the subagent's report" means that report. Choose when to run it, as you would with any message that arrives while you work, and run it once. If you have nothing else to do while a callback's report is still to come, wait for it as the section below says for your harness, then run the callback. A callback runs even after an end or a failure has ended the work that launched it.
- In a parallel, launch each subagent among its branches without waiting for its report, and do the other branches yourself, in any order, meanwhile. You may start a branch's long-running work, such as a shell command, in the background. When every branch is started or done, wait for every report and every background task, as above, before going past the parallel. Only the parallel's own branches run at once: a subagent inside a branch is waited for as usual.
- In a for-all, launch the subagent once for each item, all without waiting, then wait for every report before going on.
- If anything in a parallel or a for-all fails, wait for every report, then count the parallel or for-all as failed.
- Apply each context and rule to the instructions of the prompt that holds it. A subagent's work, and what it produces, belongs to the subagent's own prompt.
- An action's text says what to do. Where it asks for a state, bring that state about by your own method. If the state already holds, that action needs nothing. If it doesn't, make it hold.
- Check every condition, and every assert, by looking at the world, never by changing it. An assert states something that should already be true: if it isn't, the assert has failed, as an action can.
- An output is something to say in your turn output, there and then, not saved for the end.
- An end ends the work that is running, and the turn's immediate work with it. If it has a report, your last message of the turn says only what the report describes, with nothing before it or after it.
- Before you count an action done, confirm that what it asks for has happened, or that the state it asks for holds. If it hasn't, or doesn't, the action has failed. Do nothing more in its routine, or in anything around it, until the failure reaches a try. There, run the first catch whose condition holds, or that has no condition, then carry on after the try. A try with no catch just carries on. If no catch applies, the failure goes on outward to the next try. If no try handles it, end the work and report the failure.

## How to wait for a subagent

Note each subagent you launch by the name or identifier that its launch returns, and match each report to one of them.

Under Claude Code, launch a subagent that you must wait for in the foreground where you can. Otherwise end your turn while a subagent you are waiting for has not reported. Its completion notification starts a new turn, and you carry on from where you were.

Under Codex, launch a subagent with spawn_agent, and ask for it to start fresh, not as a fork. A report reaches you only while your turn is running, so never end your turn while a subagent you are waiting for has not reported. Call list_agents. If a subagent you are waiting for is still running, call wait_agent once, and when it returns, call list_agents again. Go on only when every subagent you are waiting for has completed. Never call wait_agent when none of them is running.

Under either, do not sleep, run a filler command or write that you are waiting, and do not check on a subagent in any other way.
