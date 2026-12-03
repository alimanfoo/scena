# Goal

Coding agents now write prompts for other agents: skills, standing instructions, the tasks they hand to subagents. A short prompt usually works. As a prompt grows, with steps that depend on conditions, work that repeats and failures to handle, it becomes harder for the person who maintains it, and for the agent that follows it, to see what it is meant to do.

The trouble is that the prompt's logic is a decision tree buried in prose. What comes next, what happens when a condition fails and what happens after a failure are implied by sentences spread through the text, often added one fix at a time. Nobody can see the tree's gaps and contradictions, or tell which sentence still matters.

Agents write good code because code answers back. A parser, a type checker and tests find mistakes before the code is used, and the agent fixes them. A prompt in prose answers back only when it runs, and only on the path that the run takes.

Scena is a language for prompts that makes the decision tree explicit and leaves the rest as prose. Elements give the order of the work, its branches and loops, its calls and its handling of failure. Sentences inside them say what to do, and the agent uses its judgement to do it. Scena adds structure only where prose can't be checked or where agents go wrong without it.

A Scena prompt is:

- **followed as written**: an agent reads it and carries it out, with nothing compiled or rendered first;
- **readable**: a person can read it and see its logic;
- **checkable**: a schema checks its syntax, and a checker finds errors and gaps in its logic, such as a call to a routine that doesn't exist or a choice that leaves a case uncovered, before any agent runs it.

An agent that writes a Scena prompt can therefore check it and fix it, as it does with code.
