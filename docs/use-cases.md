# Use cases

These use cases specify Scena's behaviour as the user sees it. Each one
states the user's goal, its preconditions, a main success scenario in
numbered steps, any extensions, and its success guarantee. An extension
is numbered by the step it branches from. A bug is behaviour that
contradicts a use case, including its extensions.

## Actors

- **User**: the primary actor. A developer who wants a prompt for an
  agent, such as a skill or a task for a subagent.
- **Author**: a coding agent running the `scena:author` skill. It writes
  a prompt, then checks, reviews and formats it.
- **Player**: a coding agent running the `scena:play` skill. It executes
  a prompt.

## Have a prompt written

**Goal:** a prompt that matches the user's intent, whose instructions
they can understand, and that contains no errors.

**Preconditions:** the `scena` plugin is installed in Claude Code or
Codex. The checker and formatter need uv and a writable cache, and may
need network access.

1. The user runs `scena:author`, names the prompt's file and describes
   the prompt.
2. The author writes the prompt to the file, and any file that it
   includes or that its subagents execute, and runs the checker on it,
   fixing each error that the checker reports until it reports none.
3. The author reviews the prompt against the specification and against
   the user's description, fixes each error it finds and checks its
   changes. After a successful check and review, the author formats the
   files it wrote or changed.
4. The user reads the prompt's file, and the files that it includes or
   that its subagents execute, to confirm that it matches their intent.
5. The user asks for changes, and steps 2 to 4 repeat until the user
   accepts the prompt.

**Success guarantee:** the user has accepted the prompt, which is in the
file that they named and the files that it includes or that its
subagents execute. The checker finds no error, and the files the author
wrote or changed follow the layout convention.

## Check a prompt

**Goal:** find errors in an existing prompt while preserving its files.

**Preconditions:** the `scena` plugin is installed in Claude Code or
Codex. The checker needs uv and a writable cache, and may need network
access.

1. The user runs `scena:check` with the path of the prompt.
2. The skill runs the checker on that path.
3. The skill reports each diagnostic verbatim, or confirms that the
   checker found no errors.

**Success guarantee:** the user receives the check result, and the
prompt and the files that it includes or that its subagents execute are
unchanged.

## Format a prompt

**Goal:** the named prompts follow Scena's layout convention.

**Preconditions:** the `scena` plugin is installed in Claude Code or
Codex. The formatter needs uv and a writable cache, and may need network
access.

1. The user runs `scena:format` with the paths of the files to format.
2. The skill runs the formatter on those files.

**Extensions:**

- **2a. A file cannot be formatted.** The skill reports the error and
  leaves that file as it was.

**Success guarantee:** the named files follow the layout convention and
retain the same instructions and literal values.

## Format and check prompts on commit

**Goal:** keep a Git repository's Scena prompts formatted and valid.

**Preconditions:** the user has pre-commit and Python 3.12 or later. The
first hook run may need network access to install the hook environment.

1. The user configures `scena-format` and `scena-check` from a Scena
   release tag and installs the pre-commit hook in their repository.
2. The user stages changes to `.scena.xml` files and attempts a commit.
3. `scena-format` formats the staged prompts in place. `scena-check`
   checks the prompts and the files that they include or that their
   subagents execute.
4. The commit proceeds when the files need no formatting and the checker
   reports no errors.

**Extensions:**

- **3a. The formatter rewrites a file or a hook reports an error.**
  Pre-commit stops the commit and reports the changes or errors. The
  user reviews the changes, fixes any errors, stages the files again and
  retries.

**Success guarantee:** the prompts processed by the hooks follow the
layout convention and pass the checker. This use case requires no agent
or Scena plugin.

## Format or check prompts from the command line

**Goal:** format prompts or find their errors from a terminal.

**Preconditions:** the user can run `scena-lang`.

1. The user runs `scena-lang format` or `scena-lang check` with the
   paths to process, or omits the paths to search the working directory.
2. The formatter applies Scena's layout convention, or the checker
   checks the prompts and the files that they include or that their
   subagents execute.

**Success guarantee:** the user receives the check or format result.
Checking preserves the files, and formatting preserves their
instructions and literal values.

## Play a prompt

**Goal:** an agent executes a prompt.

**Preconditions:** the `scena` plugin is installed in Claude Code or
Codex, and the checker finds no error in the prompt.

1. The user runs `scena:play` on the prompt's file, with an argument for
   each parameter of its routine named `main`.
2. The player reads the file in full, and each file that it includes,
   and executes the prompt.

**Extensions:**

- **2a. The prompt has no routine named `main`.** The player installs
  any handlers. There is no initial routine to execute.
- **2b. An element fails, and no `try` catches the failure.** The player
  ends the failing task and reports which element failed and why.
- **2c. The player reaches a `yield`.** The player suspends the current
  task. When the user replies, whatever the reply says, the player
  carries on after the `yield`, and the instructions that follow can
  refer to the reply. If the user does not reply, the player has
  executed the prompt as far as the `yield`.
- **2d. The player reaches a synchronous `subagent`.** The player
  launches a subagent, which starts with none of the player's
  conversation, to play the prompt that the `subagent` names, with the
  arguments that it gives, and waits until the subagent has finished.
  The instructions that follow can refer to the subagent's report.
- **2e. An argument is missing for a parameter of `main`, or names
  none.** The player says so, and executes nothing.
- **2f. The player reaches a `parallel`.** It establishes the arguments
  of all subagents before starting any work. It performs each `do`
  itself and launches each subagent as capacity permits, waiting for all
  started work. Later instructions can refer to subagent reports in
  document order. If one or more children fail, the group reports their
  failures together after the others end.
- **2g. The player reaches a `for-all`.** It establishes the list once
  and gives one child for each item, including repeated items. The
  current item means that item in the `do` or in the `select` of each
  subagent argument. It starts children as capacity permits, respecting
  `max-concurrent` if it is given, and waits for all that started.
  Reports follow list order and failures identify the affected children
  and their items.
- **2h. The subagent has a callback.** After launch the player carries
  on. It executes that launch's callback once when the subagent
  finishes, even after the initial task has ended.
- **2i. A user message begins a later turn.** The player tests the
  installed handlers in order and starts a task for each match. It then
  resumes the tasks already waiting for this input, each in its own
  calls. A handler can itself yield and resume on a later turn.

**Success guarantee:** the player has executed the prompt, as the
specification defines, which includes reporting each uncaught task
failure.

## Sources

- Alistair Cockburn, _Writing Effective Use Cases_, Addison-Wesley,
  2001: the form of each use case, from his fully dressed template, with
  its primary actor, goal, preconditions, main success scenario,
  extensions numbered by the step they branch from, and success
  guarantee.
