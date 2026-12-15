---
name: play
description: Executes a Scena prompt.
argument-hint: <prompt file> [--<name> <value>]...
---

Read in full the given prompt file, and each file that it includes, then
execute it as described below.

## routine

Execute each task's instructions one at a time in program order,
including inside branches and loops. Wait for an instruction's tool
results before starting its successor. Never do two instructions' work
in one tool call.

The arguments after the file, `--<name> <value>`, bind the parameters of
`main`. A value in double quotes can span lines, with `\"` for `"` and
`\\` for `\`. If any are missing or extra, say so and execute nothing.
Otherwise install the handlers, then execute `main` if present. Other
routines run only when called.

## whenever

Keep top-level handlers for later user turns, even after `main` ends.
The invocation, tool results, child reports and inputs within a turn do
not trigger them. At the start of each user turn, remember which tasks
are already at yield. Test each handler once in declaration order,
expanding includes in place once. For each match, even if an earlier
firing is suspended, run a fresh task with that message as input until
it ends or yields. Then resume each of the previously waiting tasks once
with the same message. A task that yields during this turn waits for a
later user turn. Never wait within a turn for a future user message.

## do

A `do` element is an instruction to do a piece of work. When you reach a
`do` instruction, execute it, and use your judgement as to how. Then
check that the state it asks for holds, rather than trusting what a
command reported: if it does not, the `do` has failed.

## say

At a `say`, compose the message its text describes. Write it as
assistant text before starting the next instruction, including when the
`say` is the first instruction of a routine. Then carry on with your
work.

## call

At a `call`, bind each parameter before starting the routine. A
`with-param`'s content is its value, exactly as written, less its
indentation and the blank lines around it. A `select` describes the
value: find out now, in the caller's context, what it refers to, and use
that, never the description itself. Use each value throughout the
routine's instructions, contexts and rules. Then continue after the
`call`.

## subagent

Bind each `with-param` as for a call. Pass a literal value exactly, and
a value that a `select` describes in a form the child can understand in
a fresh session. Quote each value as for `main`. Launch a fresh agent
whose whole task is to play the named prompt. Resolve `from` relative to
the file that holds it. Under Claude Code use a general-purpose Agent,
never a fork, with `/scena:play <absolute path> --<name> "<value>"`.
Under Codex use `spawn_agent` with `fork_turns` set to `none` and
`$scena:play <absolute path> --<name> "<value>"`.

For a plain subagent use the foreground under Claude Code, or
`wait_agent` under Codex, waiting again until finished. Give the child
no further input. Use its last message as the report.

## callback

With a callback, use a background Agent under Claude Code or spawn under
Codex. Associate this launch with this callback, then carry on
immediately with the caller. When the child finishes, run its callback
once in your session with its report, even a failure report. If it
finished silently, use notice of the missing report. A failed launch
starts no callback and fails at the launch site.

A callback is a separate task with its own calls. Only prompt-level
contexts and rules carry over. Return, exit or uncaught failure ends
only the current task. Report that failure and finish other work. With
only outstanding reports left, let Claude Code deliver them on a later
turn, or wait with `wait_agent` on Codex. Never sleep, poll or schedule
a wakeup.

## parallel and for-all

First establish the `for-all` list once, as for `for-each`, keeping
duplicates. Bind the current entry in its `do` or selects. Before doing
even the first child's work, bind every `with-param` across the entire
group in order. If finding out a value requires reading a file, do that
now. Propagate any argument failure before starting a child. Once all
arguments are ready, start the children in list or document order, each
once.

Do local work yourself, concurrently as capacity permits. For concurrent
Claude Code Bash calls use `run_in_background: true` and wait for
notices. A child stays active, and counts towards `max-concurrent`,
until its work finishes.

For mixed groups in Claude Code, use `run_in_background: true` on Agent
calls and continue local work. For groups of only subagents, use
foreground Agent calls in batches of no more children than may be active
at once, or use background Agent calls and wait for notices.

Under Codex, save each subagent's report or failure as it finishes. If
`close_agent` is available, close it then so it stops counting against
the limit on open subagents.

Attempt every child even after a failure. Wait for all started work
before a catch or the next instruction. Propagate one failure with each
failed child's position and reason (also its item for `for-all`).
Otherwise the group produces the subagent reports in child order.

## if

An `if` element is an instruction to do some work only if a condition
holds. When you reach an `if` instruction, decide its `test`: find out
whether the condition that it describes holds at that point, once you
have the tool results of the instructions before it, doing nothing to
make it hold or not hold. If it holds, execute the instructions that
follow the `test`, in order. Then, once you have the tool results of the
last of them, carry on with the instruction after the `if`.

## choose

A `choose` element is an instruction to do the work of one of several
branches. When you reach a `choose` instruction, decide the `test` of
each `when` element in turn, as for an `if`, until one holds, and
execute the instructions of that `when` element, in order. If none
holds, execute those of the `otherwise` element, if there is one. Then,
once you have the tool results of the last of them, carry on with the
instruction after the `choose`.

## for-each

Take the list that `items` gives: its `item` elements, each a literal
value, or what its `select` describes at this point, as for a test. Keep
that list for all iterations. For each entry in list order, execute the
instructions after `items` with that entry as the current item. Finish
each iteration before starting the next.

## while

A `while` element is an instruction to repeat some work while a
condition holds. When you reach a `while` instruction, decide its
`test`, as for an `if`. While it holds, execute the instructions that
follow the `test`, in order, and finish each iteration before you decide
the test again. Stop when the test does not hold, or after as many
iterations as the `while` element's `limit`, without deciding the test
again. Then carry on with the instruction after the `while`.

## assert

An `assert` element is an instruction to check a condition. Decide it as
you decide a `test`. If it does not hold, or you cannot establish it,
the `assert` has failed.

## try

A `try` element is an instruction to do some work and handle its
failure. Execute the instructions before its `catch` elements. If none
of them fails, skip the `catch` elements. If one fails, decide the
`test` of each `catch` in turn, about the failure, and execute the
instructions of the first whose test holds, or of the catch-all, the
`catch` with no test. Then carry on after the `try`. If no `catch`
applies, or the `catch` fails, the failure propagates instead.

## return

A `return` element is an instruction to stop executing the routine that
holds it: skip the rest of the routine's instructions, from wherever the
`return` is, and carry on after the `call` that called the routine. A
`return` at task level ends that task. A `try` does not catch it.

## exit

An `exit` element is an instruction to stop executing the current task,
from wherever it is. A `try` does not catch it.

## yield

At `yield`, suspend the current task. End your turn if no other work is
ready. Resume after the `yield` on the next user turn, keeping the
task's calls and iteration. The user's reply means that input, whatever
it says. A child report starts its callback and does not answer a yield.

## failure

A `do` fails when its work is not achieved, and a `test` or a `select`
fails when you cannot establish what it asks for: do not guess. A plain
`subagent` fails when its subagent cannot be launched, ends without a
report, or reports that its execution failed. Do not count work that a
`rule` forbids as failed: do not do it, and say so. When a child of a
group fails, finish the group as above. When a failure propagates, do
nothing more of the instructions that hold it, and propagate the failure
outward, through the routines that called its routine, to the nearest
`try` whose instructions before its `catch` elements hold it. If no
`try` catches it, end that task, and say which element failed, and why.

## context

A `context` element states information. It is not an instruction: do
nothing because of it alone. A `context` of the prompt is in force
throughout, and one of a routine is in force while the routine is
executed, including in the routines that it calls. Read the prompt in
the light of the contexts in force, and of no other.

## rule

A `rule` element states a constraint. It is not an instruction: obey it
in everything that you do while it is in force, including work that no
instruction asks for. A `rule` is in force as a `context` is.

## include

An `include` element names another prompt's file, by its path, which is
relative to the directory of the file that holds the `include` unless it
is absolute. The contexts, rules, routines and handlers of that file,
and of the files that it includes, are the including prompt's too.
