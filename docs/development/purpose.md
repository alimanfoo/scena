# Purpose

## Problem

Coding agents increasingly write prompts for other agents: skills,
project instructions and the work they delegate to subagents. A prose
prompt with simple control flow is usually executed as intended. As its
control flow grows more complex, it becomes harder to reason about, both
for the developer who maintains it and for the agent that executes it.

The difficulty is that such a prompt's control flow is implicit in its
prose. Its sequencing, branches, loops and error handling are spread
across sentences, often added one fix at a time. Gaps and contradictions
in the control flow are not visible, and it is unclear which sentences
are still needed.

Code is easier to keep correct because many of its errors are detected
before it runs: a parser, a type checker and tests report them, and an
agent can fix them. Errors in a prose prompt are detected only when it
runs, and only on the path that run takes.

## Aim

Scena is to let a developer or an agent check, review and fix a prompt
with complex control flow, as they do with code, and to have an agent
execute that prompt as intended.
