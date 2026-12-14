# Goal

Coding agents increasingly write prompts for other agents: skills,
project instructions and the tasks they delegate to subagents. A prompt
with simple control flow is usually executed as intended. As its control
flow grows more complex, it becomes harder to reason about, both for the
developer who maintains it and for the agent that executes it.

The difficulty is that such a prompt's control flow is implicit in its
prose. Its sequencing, branches, loops and error handling are spread
across sentences, often added one fix at a time. Gaps and contradictions
in the control flow are not visible, and it is unclear which sentences
are still needed.

Code is easier to keep correct because many of its errors are detected
before it runs: a parser, a type checker and tests report them, and an
agent can fix them. Errors in a prose prompt are detected only when it
runs, and only on the path that run takes.

Scena is a scripting language for agents. It makes the control flow of a
prompt explicit and leaves the rest as prose. XML elements express
sequence, branching, iteration, calls, early return, error handling,
suspension until the next input, handlers for new user turns, delegation
to subagents and parallel execution. The text inside them says what to
do, and the agent uses its judgement to do it. Scena adds structure only
where prose cannot be checked, or where agents do not follow prose
reliably.

A Scena prompt is:

- **interpreted directly**: an agent reads and executes it, with no
  compilation or rendering step, and with as little instruction beyond
  the prompt itself as possible;
- **readable**: a developer or an agent can read its control flow, so a
  review can find errors that a checker cannot detect;
- **checkable**: a schema validates its syntax, and a checker detects
  errors that can be found without running it.

An agent that writes a Scena prompt can therefore check it, review it
and fix it, as it does with code.
