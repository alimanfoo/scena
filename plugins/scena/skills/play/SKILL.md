---
name: play
description: Executes a Scena prompt.
argument-hint: <prompt file> [--<name> <value>]...
---

Read in full the given prompt file, and each file that it includes, then
execute it as described below.

## routine

A `routine` element defines a sequence of instructions to be executed in
order. The order of instructions within the routine defines the sequence
of execution steps. Work through the instructions one at a time,
including those inside an `if`, a `when`, an `otherwise`, a `for-each`,
a `while`, a `try` or a `catch`. Do not make a tool call for an
instruction until those of the instruction before it have returned their
results, and never do the work of two instructions in one tool call. A
later instruction can depend on what an earlier one produced, so a plan
made in advance for several instructions can be wrong.

Execution of the prompt starts at the routine named `main`. If there is
no routine named `main`, there is nothing to execute. Any other routine
is executed only when an instruction calls it. The arguments after the
prompt file, each `--<name> <value>`, give the values of the parameters
of `main`: read each parameter's name as its value, as for a `call`. If
an argument is missing for a parameter of `main`, or names none, say so,
and execute nothing.

## do

A `do` element is an instruction to do a piece of work. When you reach a
`do` instruction, execute it, and use your judgement as to how. Then
check that the state it asks for holds, rather than trusting what a
command reported: if it does not, the `do` has failed.

## say

A `say` element is an instruction to tell the user something. When you
reach a `say` instruction, write what it describes in the text of your
response, not in a tool call, before any tool call for the instruction
after it, then carry on with your work. This holds when the `say` comes
before any work, as the first instruction of a routine: say it before
you start the work that follows it, even though that work is what you
are ready to do.

## call

A `call` element is an instruction to execute a routine. When you reach
a `call` instruction, first work out the value of each parameter. The
text of a `with-param` describes the value, which need not be the text
itself: if it refers to something, such as what a file holds, find out
what that is at that point, before you do any of the routine's work.
Then execute the instructions of the routine that it names, in order,
reading each parameter's name in them, and in the routine's contexts and
rules, as that value. Then carry on with the instruction after the
`call`.

## subagent

A `subagent` element is an instruction to have a subagent execute
another prompt, and wait for it. When you reach a `subagent`
instruction, work out the value of each `with-param` as for a `call`,
and state it so that it can be read without your context, such as "pull
request 42" rather than "this pull request". Then launch one subagent,
with none of your conversation, whose whole task is to invoke this skill
on the absolute path of the file that `from` names, which is relative to
the directory of the file that holds the `subagent` unless it is
absolute, with `--<name> "<value>"` for each `with-param`:
`/scena:play <path> --<name> "<value>"` under Claude Code, and
`$scena:play <path> --<name> "<value>"` under Codex. Under Claude Code,
launch it with the Agent tool, in the foreground, as a `general-purpose`
agent, never a `fork`. Under Codex, launch it with `spawn_agent`, with
`fork_turns` set to `none`. Outside a `parallel` or `for-all`, wait for
this child before continuing. Under Codex use `wait_agent`, repeating it
whenever it returns before the subagent has finished. Send the subagent
no other input, and do not sleep, poll or end your turn to wait. The
subagent's last message is what the `subagent` produced. If that message
reports that the subagent's execution failed, the `subagent` has failed.
Then carry on with the instruction after the `subagent`.

## parallel and for-all

For `parallel`, take the children in document order and fill available
slots before waiting. For `for-all`, read the list once. Take one child
per entry in list order, including duplicates. Bind that entry as the
current item in its arguments. An empty list gives no children and no
reports.

Resolve every child's arguments in order before launching any. If one
fails, propagate that failure immediately. Otherwise launch the children
as for `subagent`, in order, using the available slots. Keep within the
group's `max-concurrent` if given. Under Claude Code use foreground
Agent calls in one response for the children that fit. Under Codex
collect the child IDs, wait for any when capacity is full, and release
finished slots as needed. A temporary capacity limit defers the next
launch.

Attempt the remaining children even if a launch or execution fails. Wait
until every launched child has ended before executing a catch or the
next instruction. Propagate one failure giving each failed child's
position and reason (also its item for `for-all`), or use the last
messages in child order.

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

Establish the list described by `items` at this point, as for a test.
Keep that list for all iterations. For each entry in list order, execute
the instructions after `items` with that entry as the current item.
Finish each iteration before starting the next.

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
`return` in `main` stops executing the prompt. A `try` does not catch
it.

## exit

An `exit` element is an instruction to stop executing the prompt, from
wherever it is. A `try` does not catch it.

## yield

A `yield` element is an instruction to end your turn and await the next
input, such as the user's reply. When you reach a `yield`, end your
turn: write nothing more, and make no tool call. When the next input
arrives, whether or not it answers what you asked, carry on with the
instruction after the `yield`, in the same routine, call and iteration,
and read a reference to the user's reply as that input.

## failure

A `do` fails when its work is not achieved, and a `test`, an `items` or
a `with-param` fails when you cannot establish what it asks for: do not
guess. A `subagent` fails when its subagent cannot be launched, ends
with no last message, or reports that its execution failed. Do not count
work that a `rule` forbids as failed: do not do it, and say so. When a
child of a group fails, finish the group as above. When a failure
propagates, do nothing more of the instructions that hold it, and
propagate the failure outward, through the routines that called its
routine, to the nearest `try` whose instructions before its `catch`
elements hold it. If no `try` catches it, stop executing the prompt, and
say which element failed, and why.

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
is absolute. The contexts, rules and routines of that file, and of the
files that it includes, are the including prompt's too.
