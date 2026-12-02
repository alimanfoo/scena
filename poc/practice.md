# Writing Scena

The spec says what a Scena prompt means. This guide suggests how to write one
that works well. Each suggestion comes from how agents behave, and each is open
to revision as recorded runs show more.

## Actions

**Word an action as an order, or as the state you want.** The agent follows an
order literally. It brings a state about by its own method, and does nothing
when the state already holds. Begin an action that asks for a state with words
that say so, such as "Make sure".

**When work shouldn't be repeated, ask for the state,** because an agent
carries out an order even when what it would achieve already holds. An action
that asks for a state is safe to reach twice, as in a handler that may fire
again.

```xml
<action>Make sure the question is on the campaign's pull request.</action>
```

**Give each step an action of its own.** An agent reads two actions side by
side as two steps. A state and the order after it, written in one action, read
as an end and its means.

**Say in an order what done looks like,** because the action fails when what
its order says hasn't happened. "Merge it at the head you reviewed" fails if
GitHub refuses; "run the merge command" doesn't.

**Put a fact that shapes one action in its text, after the order, and a fact
that several share in a `context` on the routine that holds them.**

```xml
<action>Assign the sub-issue to the signed-in account, then add the route's label. dreamcatcher holds an assignment until the sub-issues that block it close.</action>
```

**Put the reason for an order after it, in the same action.** A reason helps
the agent apply the order in cases the text doesn't name.

**Give an action that asks for a state a `rule` where the cheapest way to make
it true is wrong.** A state such as "notes.bak exists" could be met with an
empty file. "Never create a backup except by copying its original" closes that
route.

**Use `example` for anything concrete,** such as a command or a sample of
output, and keep the action's own text general.

**Write what the agent should tell the conversation as it works as an
`output`, and what it should say at the end in the `report` of an `end`.** An
agent says its outputs in order, and usually as it reaches each one; a report
is the whole of the last message of the turn.

**When something must be on record before the next step, write it as an
action,** such as a comment on the pull request. An agent keeps the order of
what it does, but may say an `output` after the work that follows it.

**State what the prompt assumes as an `assert`,** such as the branch it
expects to be on, so that the run fails there, where the cause is plain,
rather than later. An `assert` only checks; to make a situation hold, write an
action that asks for it.

**To check what a call achieved, put an `assert` after it,** or, when every
caller relies on the outcome, at the end of the routine itself.

```xml
<call routine="Hand the campaign to the user"/>
<assert>the campaign's pull request is ready for review</assert>
```

**Wrap an element's whole text in CDATA when it holds `<` or `&`,** as a
command or a placeholder often does, rather than escaping each character.

```xml
<example><![CDATA[gh pr list --json number && echo <N> found]]></example>
```

## Failure

**Let a failure stop the run unless you have something better to do.** An
unhandled failure stops the run and the agent reports it, so nothing runs on
top of a failure unless the prompt says so.

**To recover from a failure, or to carry on regardless, wrap the instruction in
a `try`.** Give a `catch` a `condition` for each failure you can name, and end
with one without, for the rest. A `try` with no `catch` carries on whatever
happens.

```xml
<try>
  <action>Copy notes.txt to notes.bak.</action>
  <catch>
    <condition>notes.txt doesn't exist</condition>
    <action>Report that there are no notes to back up.</action>
  </catch>
</try>
```

## Rules

**Say what to do where you can, and keep "never" for what must not happen in
any situation.** Where a rule rules something out, say what to do instead,
because a prohibition alone leaves the agent to guess the alternative.

## Routines

**Write instructions needed in one place as a routine in place.** An `if`, a
branch, a pass of a `for-each` or a `try` that needs several instructions holds a
routine without a name, which runs where it stands.

**To use instructions in more than one place, give them a routine at the root,**
and call it wherever it's needed. A routine at the root is the only part of a
prompt that has a name, so it is also the way to name instructions that are
worth naming.

**Give a routine a `param` for each thing that varies between calls,** and
refer to it in the routine's text by its name, with each hyphen read as a
space, as in "the pull request" for `pull-request`. A checker can then confirm
that every call supplies what the routine needs.

**To change how a routine works on one call, give it a `param`,** rather than
putting rules around the call, which govern everything else in the element
that holds them too.

**Put what several prompts share in a prompt of its own, and include it.**
Facts about a project, rules for working in it, routines for acting on it and
handlers for its events can all go in one file with no `main` and no params,
which each prompt that needs them, a subagent's included, names in an
`include`.

## Playing a prompt

**Give every value as `--name value`, even when the prompt has only one
param.** An agent will probably read a bare value as the value of a lone param,
but the spec defines only the keyword form.

```
/scena:play examples/big.scena.xml --parent-issue GH123
```

## Subagents

**Finish every path through a subagent's prompt with an `end` that has a
`report`,** because that report is all the calling agent receives. Say in it
what the caller needs to carry on, such as what was done and what is still
missing.

**Write a subagent's prompt to stand alone.** Give it its own working directory
and every fact and rule it needs, because nothing from the calling prompt
reaches it.

**Give a subagent's prompt a `param` for each thing that varies between
launches,** such as the item that a pass is for. Its values are the one
part of the calling context that crosses.

**Give a subagent a `callback` when nothing that follows needs its report,**
such as a review whose findings can be acted on whenever they come, and put the
work that uses the report in the callback. The agent carries on meanwhile.

**Run a subagent for each item with a `for-all`, and different subagents side
by side with a `parallel`,** and put the work that needs their reports after
it. The agent's own branches of a `parallel` run while the subagents work.

## Choices

**Give a `choose` an `otherwise` when doing nothing isn't acceptable.** A
`choose` in which no `when` holds, and that has no `otherwise`, does nothing.
To stop when the situation is not one the prompt covers, make the `otherwise`
an `end` whose `report` describes the situation.

## Loops

**Give an `until` a bound,** such as a number of passes, so that the loop ends
even if its condition never holds.

## Handlers

**State a handler's condition as something that arrives,** such as a reply
or a tool result, rather than as a state that stays true. A handler fires once
for each arrival.

**For behaviour that belongs to one phase of the work, write a rule on the
routine for that phase,** such as "Note every failing test you find in
review.md" on a review routine, rather than a handler. A rule governs the
routine and what it calls, and no further; a handler stands for the whole
session, and is for what arrives from outside.

**When only one of several handlers should run for an arrival, make them one
`whenever` with a `choose` inside,** because every handler whose condition an
arrival meets runs, in the order of the prompt.

**Describe what a message says, not who sent it.** Write "the latest message
you have received asks you to deploy", not "the user's latest message asks you
to deploy". An agent running as a subagent may not count the agent that started
it as the user.

## Placement

**Put scoped content and handlers before long routines,** because after
compaction a harness may keep only the start of an invoked prompt.
