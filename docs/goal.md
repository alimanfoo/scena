# Goal

More and more, coding agents write prompts for other agents: skills, project instructions, the tasks they hand to subagents. Short prompts mostly work fine. But once a prompt has steps that only apply in some cases, work that repeats, and things to do when something goes wrong, it gets hard to tell what it's actually meant to do, both for you and for the agent following it.

The problem is that the logic is buried in the prose. There's a decision tree in there (what happens next, what happens if a check fails, what happens after an error), but it's spread across sentences that were usually added one fix at a time. You can't see where it has gaps or contradicts itself, and you can't tell which sentences still matter.

Code doesn't have this problem, because code answers back. The parser, the type checker and the tests catch mistakes before anything ships, and an agent can fix them. That's a big part of why agents write good code. A prose prompt only answers back when you run it, and only on whichever path that run happens to take.

Scena is a language that pulls the decision tree out into structure and leaves everything else as prose. Elements say what order things happen in, where the work branches and loops, what calls what, and how failures are handled. The sentences inside them say what to actually do, and the agent uses its judgement for that part. We add structure only where prose can't be checked, or where agents get it wrong without it.

So a Scena prompt is:

- **followed as written**: an agent reads it and does it, with nothing compiled or rendered first;
- **readable**: you can read it and see its logic;
- **checkable**: a schema checks the syntax, and a checker finds errors and gaps in the logic, like a call to a routine that doesn't exist or a choice that doesn't cover every case, before any agent runs it.

That means an agent that writes a Scena prompt can check it and fix it, the same way it does with code.
