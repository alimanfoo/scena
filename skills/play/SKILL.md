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

Pass `main` arguments as `--<name> <value>` after the file. A quoted
value keeps its line breaks. Its only escapes are `\"` and `\\`. If a
name is unknown or repeated, or a parameter without a default has no
argument, say so and execute nothing. Otherwise install handlers and
execute `main` if present.

On entering any routine, use supplied values first. For each omitted
parameter, bind its default in declaration order before the first
instruction, with the routine's contexts and rules in force. A `param`
with nonblank text or a `select` gives its default as a `with-param`
gives a value. Propagate a failed default from the routine.

## whenever

Keep top-level handlers for later user turns, even after `main` ends.
The invocation, tool results, subagent reports and inputs within a turn
do not trigger them. At the start of each user turn, remember which
tasks are already waiting at `yield` or `converse`. Test each handler
once in declaration order, expanding includes in place once. For each
match, even if an earlier firing is suspended, run a fresh task with
that message as input until it ends or suspends. Then resume each of the
previously waiting tasks once with the same message. A task that
suspends during this turn waits for a later user turn. Never wait within
a turn for a future user message.

## do

At a `do`, use your judgement to do the work. Then check that the state
it asks for holds, whatever a command reported. If it does not, the `do`
fails.

## say

At a `say`, compose the message its text describes. Write it as
assistant text before starting the next instruction, including when the
`say` is the first instruction of a routine. Then carry on with your
work.

## think

At a `think`, think about what its text states without calling a tool or
sending a message. Then continue with the next instruction.

## call

At a `call`, evaluate its `with-param` elements in order in the caller's
scope, then enter the routine. Take literal content as written less its
indentation and surrounding blank lines. For a `select`, establish the
value it describes. Use the bound values in the routine's instructions,
contexts and rules. Then continue after the `call`.

## subagent

Bind each `with-param` as for a call. Pass only supplied values, with
literals exact and selected values readable in a fresh session. Quote
each value as for `main`. Launch a fresh subagent to play the named
prompt and bind its own defaults. Give it no further input. Its last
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

At an `if`, decide its `test` at that point without changing whether the
condition holds. If it holds, execute the instructions after the `test`
in order. Then continue after the `if`.

## choose

At a `choose`, decide each `when` test in order, as for an `if`, until
one holds. Execute that `when`'s instructions. If none holds, execute
the `otherwise` instructions, if present.

## for-each

Take the list that `items` gives: its `item` elements, each a literal
value, or what its `select` describes at this point, as for a test. Keep
that list for all iterations. For each item in list order, execute the
instructions after `items` with that item as the current item. Finish
each iteration before starting the next.

## while

At a `while`, decide its `test` as for an `if`. While it holds, execute
the instructions after it and finish the iteration before testing again.
Stop after `limit` iterations without testing again.

## assert

Decide an `assert` as a `test`. It fails if the condition does not hold
or you cannot establish it.

## try

At a `try`, execute the instructions before its `catch` elements. On
failure, decide the `catch` tests in order about the failure until one
holds. Execute that `catch`'s instructions, or the catch-all's (the
`catch` with no test) if none holds. If no `catch` applies or a `catch`
test or instruction fails, propagate the failure.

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

## converse

At `converse`, first suspend as at `yield`. On each reply, continue
after `converse` if its `until` condition holds. If the user ends the
conversation early or you both conclude the condition cannot be
achieved, fail the `converse`. Otherwise respond and do the work needed
to move towards the condition, then suspend again. Keep the
conversation's contexts and rules in force for its work. A missing reply
leaves the task suspended.

## failure

A `test` or a `select` fails when you cannot establish what it asks for.
Do not guess. A synchronous `subagent` fails when its subagent cannot be
launched, ends without a report, or reports that its execution failed.
Do not count work that a `rule` forbids as failed: do not do it, and say
so. When a child of a group fails, finish the group as above. When a
failure propagates, do nothing more of the instructions that hold it,
and propagate the failure outward, through the routines that called its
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

Resolve `include` paths relative to the directory of the file holding
the `include` unless absolute. The included files' contexts, rules,
routines and handlers are part of the prompt, including through nested
includes.
