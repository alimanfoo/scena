# Use cases

These use cases specify Scena's behaviour as the user sees it. Each one states the user's goal, its preconditions, a main success scenario in numbered steps, its extensions and its success guarantee. An extension is numbered by the step it branches from. A bug is behaviour that contradicts a use case, including its extensions.

## Actors

- **User**: the primary actor. A developer who wants a prompt for an agent, such as a skill or a task for a subagent.
- **Author**: a coding agent running the `scena:author` skill. It writes a prompt and checks it with `scena check`.
- **Performer**: a coding agent running the `scena:play` skill. It follows a prompt.

## Have a prompt written

**Goal:** a prompt for a task with conditional steps, whose control flow the user can read and trust.

**Preconditions:** the `scena` plugin is installed in Claude Code or Codex, and the `scena-cli` package is installed.

1. The user runs `/scena:author` and describes the prompt.
2. The author writes the prompt to a `.scena.xml` file and runs `scena check` on it, fixing each reported error until the check passes.
3. The author shows the user the prompt, and the user reads it.
4. The user asks for changes, and steps 2 and 3 repeat until the user accepts the prompt.

**Extensions:**

- **2a. The prompt needs a construct the language does not have.** The author tells the user which, and writes no prompt.
- **2b. `scena check` is not installed.** The author tells the user so and how to install it, and writes no prompt.

**Success guarantee:** the prompt is in a `.scena.xml` file and passes `scena check`.

## Play a prompt

**Goal:** an agent carries out the task that a prompt describes.

**Preconditions:** the `scena` plugin is installed in Claude Code or Codex, and the prompt passes `scena check`.

1. The user runs `/scena:play` on the prompt's file.
2. The performer reads the file in full and follows it.

**Success guarantee:** the performer has done what the prompt says.
