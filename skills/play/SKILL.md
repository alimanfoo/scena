---
name: play
description: Executes a Scena prompt.
argument-hint: <prompt file> [--<name> <value>]...
---

Before any instruction, read the prompt, its includes and every file
named by a context or rule, even in a routine. Read them in full. Keep
the startup text throughout the execution, even if a file changes.

## routine

Execute each task's instructions one at a time in program order,
including inside branches and loops. Wait for an instruction's tool
results before starting its successor. Never do two instructions' work
in one tool call.

The arguments after the file, `--<name> <value>`, bind the parameters of
`main`. A quoted value keeps its line breaks. Its only escapes are `\"`
and `\\`. If any are missing or extra, say so and execute nothing.
Otherwise install the handlers, then execute `main` if present. Other
routines run only when called.

## whenever

Keep top-level handlers for later user turns, even after `main` ends.
The invocation, tool results, subagent reports and inputs within a turn
do not trigger them. At the start of each user turn, remember which
tasks are already at yield. Test each handler once in declaration order,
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

## think

At a `think`, think about what its text states without calling a tool or
sending a message. Then continue with the next instruction.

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
a value that a `select` describes in a form the subagent can read in a
fresh session. Quote each value as for `main`. Launch a fresh subagent
solely to play the named prompt. Give it no further input. Its last
message is its report. Resolve `from` relative to the file that holds
it. Under Claude Code use a general-purpose Agent, never a fork, with
`/scena:play <absolute path> --<name> "<value>"`. Under Codex use
`spawn_agent` with `fork_turns` set to `none` and
`$scena:play <absolute path> --<name> "<value>"`. Use `wait_agent` when
waiting. As each Codex subagent finishes, save its report or failure,
then close it with `close_agent` if available to free capacity.

A subagent without a callback is synchronous. Outside a group, wait for
it to finish, using a foreground Agent under Claude Code.

## callback

With a callback, use a background Agent under Claude Code. Associate the
launch with its callback and carry on immediately. When the subagent
finishes, execute its callback once in your session with its report,
even a failure report. If it ends without a report, use notice of the
missing report. A failed launch starts no callback and fails at the
launch site.

A callback is a separate task with its own calls. Only prompt-level
contexts and rules carry over. Return, exit or uncaught failure ends
only the current task. Report that failure and finish other work. With
only outstanding reports left, let Claude Code deliver them on a later
turn, or wait on Codex. Never sleep, poll or schedule a wakeup.

## parallel and for-all

Establish the `for-all` list once, as for `for-each`. Each item,
including repeated items, gives one child. Bind the current item in its
`do` or selects. Before starting any child, bind every `with-param` in
the group in order. Propagate any argument failure. Start each child
once in list or document order.

Do local work yourself, concurrently as capacity permits. For concurrent
Claude Code Bash calls use `run_in_background: true` and wait for
notices. A child stays active, and counts towards `max-concurrent`,
until its work finishes.

For mixed groups in Claude Code, use `run_in_background: true` on Agent
calls and continue local work. For groups of only subagents, use
foreground Agent calls in batches of no more children than may be active
at once, or use background Agent calls and wait for notices.

Attempt every child even after a failure. Wait for all started work
before a catch or the next instruction. Propagate one failure with each
failed child's position and reason (also its item for `for-all`).
Otherwise the group produces the subagent reports in child order.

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

## for-each

Take the list that `items` gives: its `item` elements, each a literal
value, or what its `select` describes at this point, as for a test. Keep
that list for all iterations. For each item in list order, execute the
instructions after `items` with that item as the current item. Finish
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

At `return`, end the innermost routine call and continue after that
`call`. In the task's body, where no call is active, `return` ends the
task. A `try` does not catch it.

## exit

At `exit`, end the current task, including every routine call that led
to it. Skip the remaining instructions in the task, including those
after those calls. A `try` does not catch it.

## yield

At `yield`, suspend the current task. End your turn if no other work is
ready. Resume after the `yield` on the next user turn, keeping the
task's calls and iteration. The user's reply means that input, whatever
it says. A subagent report can start its associated callback while the
task stays suspended.

## failure

A `do` fails when its work is not achieved, and a `test` or a `select`
fails when you cannot establish what it asks for: do not guess. A
synchronous `subagent` fails when its subagent cannot be launched, ends
without a report, or reports that its execution failed. Do not count
work that a `rule` forbids as failed: do not do it, and say so. When a
child of a group fails, finish the group as above. When a failure
propagates, do nothing more of the instructions that hold it, and
propagate the failure outward, through the routines that called its
routine, to the nearest `try` whose instructions before its `catch`
elements hold it. If no `try` catches it, end that task, and say which
element failed, and why.

## context

A `context` states information and requests nothing. Read the prompt in
the light of the contexts in force, and of no other. A prompt's contexts
are in force throughout. A routine's contexts are in force while it
runs, including in its calls.

A `context` or `rule` with `from` takes its text from that UTF-8 file.
Resolve its path as for an `include`. Use the saved text.

## rule

A `rule` states a constraint. Obey it in everything you do while it is
in force, including work outside instructions. It is in force as a
`context` is.

## include

An `include` element names another prompt's file, by its path, which is
relative to the directory of the file that holds the `include` unless it
is absolute. The contexts, rules, routines and handlers of that file,
and of the files that it includes, are the including prompt's too.
