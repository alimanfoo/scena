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
  a prompt, runs the checker on it and reviews it.
- **Performer**: a coding agent running the `scena:play` skill. It
  performs a prompt.

## Have a prompt written

**Goal:** a prompt that matches the user's intent, whose instructions
they can understand, and that contains no errors.

**Preconditions:** the `scena` plugin is installed in Claude Code or
Codex, and the checker can run: uv is installed, and may reach the
network and write to its cache.

1. The user runs `scena:author`, names the prompt's file and describes
   the prompt.
2. The author writes the prompt to the file and runs the checker on it,
   fixing each error that the checker reports until it reports none.
3. The author reviews the prompt against the specification and against
   the user's description, and fixes each error it finds.
4. The user reads the prompt's file to confirm that it matches their
   intent.
5. The user asks for changes, and steps 2 to 4 repeat until the user
   accepts the prompt.

**Success guarantee:** the user has accepted the prompt, which is in the
file that they named and in which the checker finds no error.

## Play a prompt

**Goal:** an agent performs a prompt.

**Preconditions:** the `scena` plugin is installed in Claude Code or
Codex, and the checker finds no error in the prompt.

1. The user runs `scena:play` on the prompt's file.
2. The performer reads the file in full and performs the prompt.

**Extensions:**

- **2a. The prompt has no routine named `main`.** The performer performs
  nothing. It need not tell the user so: to play such a prompt is the
  user's error.

**Success guarantee:** the performer has performed the prompt, as the
specification defines.
