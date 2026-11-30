# Writing Scena

The spec says what a Scena prompt means. This guide suggests how to write one
that works well. Each suggestion comes from how agents behave, and each is open
to revision as recorded runs show more.

## Actions

**Write an action with a `do` or with a `goal`.** A `do` makes the action an
order, which the agent follows literally. A `goal` alone makes it a task,
which the agent achieves by its own method. Give an action both only when
stating the outcome helps the agent check or adapt its method.

**When an action shouldn't repeat work that's already done, guard it with a
`when` that says so,** because an agent carries out a `do` even when its goal
already holds.

```xml
<when>
  <condition>done.txt doesn't exist yet</condition>
  <action>
    <do>Create the file done.txt.</do>
  </action>
</when>
```

**Put the reason for an instruction after it, in the same `do`.** A reason
helps the agent apply the instruction in cases the text doesn't name.

**Give an action a `goal` when its failure matters.** Only a goal can fail,
and a failure stops the run unless a `try` handles it, so nothing runs on top
of a failure unless the prompt says so.

**To recover from a failure, or to carry on regardless, wrap the instruction in
a `try`.** Give an `except` a `condition` for each failure you can name, and end
with one without, for the rest. A `try` with no `except` carries on whatever
happens.

```xml
<try>
  <action>
    <do>Copy notes.txt to notes.bak.</do>
    <goal>notes.bak exists.</goal>
  </action>
  <except>
    <condition>notes.txt doesn't exist</condition>
    <action>
      <do>Report that there are no notes to back up.</do>
    </action>
  </except>
</try>
```

## Constraints

**Say what to do with `always` where you can, and keep `never` for what must
not happen in any situation.** Where a `never` rules something out, say what to
do instead, because a prohibition alone leaves the agent to guess the
alternative.

**When a `never` forbids a tool call, such as pushing to the default branch,
consider enforcing it with a hook as well.** A hook fires deterministically,
where a constraint in the prompt depends on the agent's attention.

## Routines

**Write instructions needed in one place as a routine in place.** A guard, a
branch or a loop's pass that needs several instructions holds a routine without
a name, which runs where it stands.

**To use instructions in more than one place, give them a routine at the root,**
and call it wherever it's needed. A routine at the root is the only part of a
prompt that has a name, so it is also the way to name instructions that are
worth naming.

**Give a routine a parameter for each thing that varies between calls,** and
refer to it in the routine's text by its name, as in "the question". A checker
can then confirm that every call supplies what the routine needs.

**Put routines that only some runs need in another file, and call them with
`from`.** Their text then costs nothing until a call reaches them.

## Subagents

**Say in a subagent's prompt what its final report should contain,** because
that report is all the calling agent receives.

**Write a subagent's prompt to stand alone.** Give it its own working directory
and every fact and constraint it needs, because nothing from the calling prompt
reaches it.

**Give a subagent's prompt a parameter for each thing that varies between
launches,** such as the item that a loop's pass is for. Its values are the one
part of the calling context that crosses.

## Choices

**Give a `choice` an `otherwise` when doing nothing isn't acceptable.** A
`choice` in which no `when` holds, and that has no `otherwise`, does nothing. To
stop when the situation is not one the prompt covers, make the `otherwise`
report the situation, then `stop`.

## Loops

**Give an `until` a bound,** such as a number of passes, so that the loop ends
even if its condition never holds.

## Handlers

**State a handler's condition as something that arrives,** such as a reply
or a tool result, rather than as a state that stays true. A handler fires once
for each arrival.

**Describe what a message says, not who sent it.** Write "the latest message
you have received asks you to deploy", not "the user's latest message asks you
to deploy". An agent running as a subagent may not count the agent that started
it as the user.

## Placement

**Put scoped content and handlers before long routines,** because after
compaction a harness may keep only the start of an invoked prompt. Put content
meant to last a whole session in an instruction file or a hook.
