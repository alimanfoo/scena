# Goal

Coding agents increasingly write prompts for other agents: skills,
project instructions and the tasks they delegate to subagents. A prompt
with simple control flow is usually followed as intended. As its control
flow grows more complex, it becomes harder to reason about, both for the
developer who maintains it and for the agent that follows it.

The difficulty is that such a prompt's control flow is implicit in its
prose. Its sequencing, branches, loops and error handling are spread
across sentences, often added one fix at a time. Gaps and contradictions
in the control flow are not visible, and it is unclear which sentences
are still needed.

Code is easier to keep correct because many of its errors are detected
before it runs: a parser, a type checker and tests report them, and an
agent can fix them. Errors in a prose prompt are detected only when it
runs, and only on the path that run takes.

Scena is a language for prompts that makes their control flow explicit
and leaves the rest as prose. XML elements express sequence, branching,
iteration, calls and error handling. The text inside them says what to
do, and the agent uses its judgement to do it. Scena adds structure only
where prose cannot be checked, or where agents do not follow prose
reliably.

A Scena prompt is:

- **interpreted directly**: an agent reads and follows it, with no
  compilation or rendering step;
- **readable**: a developer can read its control flow;
- **checkable**: a schema validates its syntax, and a checker detects
  errors and gaps in its control flow, such as a call to an undefined
  routine or a choice that does not cover every case, before any agent
  runs it.

An agent that writes a Scena prompt can therefore check and fix it, as
it does with code.
