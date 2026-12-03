# Stories

This page says what the user does with Scena, why, and what they see. It is an enduring part of the project.

## How Scena is used

The user is a developer who wants a prompt for an agent, such as a skill or a task for a subagent. They don't write it themselves. A coding agent, the author, writes it under `scena:author`, and another, the performer, follows it under `scena:play`. In between, `scena check` checks the prompt, so the author finds the errors in its logic before any agent runs it.

Each story is told from the user's seat, in the order things happen, and says who acts at each step. A bug is behaviour that contradicts a story, including the handling that a user error or expected fault story promises.

## Happy path

### The user has a prompt written and plays it

The user has work they want an agent to do the same way every time, with steps that depend on what it finds. They want a prompt for it whose logic they can read and trust.

1. The user installs the `scena` plugin in Claude Code or Codex, and the `scena-cli` package.
2. The user runs `/scena:author` and says what the prompt should do.
3. The author reads the spec and the practice guide, and asks the user about anything the request leaves open.
4. The author writes the prompt to a `.scena.xml` file and runs `scena check` on it. It fixes each error the checker reports, until the prompt passes.
5. The author shows the user the prompt. The user reads it and sees its logic.
6. The user asks for changes, and steps 4 and 5 repeat until they are satisfied.
7. The user runs `/scena:play` on the file. The performer reads it in full and does what it says.

The user has a prompt that passes `scena check`, whose logic they can read, and that an agent follows as written.

## User errors

### A prompt edited by hand that breaks the schema or a rule

The user edits a prompt and runs `scena check` on it. The checker lists each error with its line and what is wrong, and exits with status `1`. The user fixes the prompt, or asks the author to.

## Expected faults

### `scena check` is not installed

The author can't run `scena check`. It tells the user that the checker isn't installed and how to install it, and stops without showing the user a prompt. The user installs it and runs `/scena:author` again.
