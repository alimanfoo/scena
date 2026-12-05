# Use cases

These use cases specify Scena's behaviour as the user sees it. Each one
states the user's goal, its preconditions, a main success scenario in
numbered steps, its extensions and its success guarantee. An extension
is numbered by the step it branches from. A bug is behaviour that
contradicts a use case, including its extensions.

## Actors

- **User**: the primary actor. A developer who wants a prompt for an
  agent, such as a skill or a task for a subagent.
- **Author**: a coding agent running the `scena:author` skill. It writes
  a prompt, checks it with `scena check` and reviews it.
- **Performer**: a coding agent running the `scena:play` skill. It
  performs a prompt.

## Have a prompt written

**Goal:** a prompt that matches the user's intent, whose instructions
they can understand, and that contains no errors.

**Preconditions:** the `scena` plugin is installed in Claude Code or
Codex, and uv is installed.

1. The user runs `/scena:author` and describes the prompt.
2. The author writes the prompt to a `.scena.xml` file and runs
   `scena check` on it, fixing each error that `scena check` reports
   until it reports none.
3. The author reviews the prompt for errors that `scena check` cannot
   detect, and fixes each one it finds.
4. The author shows the user the prompt, and the user reads it to
   confirm that it matches their intent.
5. The user asks for changes, and steps 2 to 4 repeat until the user
   accepts the prompt.

**Extensions:**

- **2a. uv is not installed.** The author tells the user so and how to
  install it, and writes no prompt.

**Success guarantee:** the user has accepted the prompt, which is in a
`.scena.xml` file and passes `scena check`.

## Play a prompt

**Goal:** an agent performs a prompt's instructions.

**Preconditions:** the `scena` plugin is installed in Claude Code or
Codex, and the prompt passes `scena check`.

1. The user runs `/scena:play` on the prompt's file.
2. The performer reads the file in full and performs its instructions.

**Extensions:**

- **2a. The prompt has no routine named `main`.** The performer performs
  nothing. It need not tell the user so: to play such a prompt is the
  user's error.

**Success guarantee:** the performer has performed the prompt's
instructions.
