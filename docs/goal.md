# Goal

Scena is a language for prompts that agents follow, made for agents that write prompts for other agents. A Scena prompt makes its logic and control flow explicit, so that they can be checked rather than inferred from prose.

A Scena prompt is:

- **interpreted directly by an agent**, with nothing compiled or rendered first;
- **readable by a person**, who can see its logic;
- **checkable for syntax**, against a schema;
- **checkable for logic**, so that a tool can find errors and gaps in its control flow, such as a call to a routine that doesn't exist or a choice that leaves a case uncovered, before any agent runs it.
