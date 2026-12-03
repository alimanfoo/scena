# Stories

Who uses Scena, what they do, and what they see.

- **User**: a developer who wants a prompt.
- **Author**: a coding agent that writes a prompt, under `scena:author`.
- **Actor**: a coding agent that follows a prompt, under `scena:play`.
- **Maintainer**: a developer who works on Scena itself.

## User

**Installs Scena.** The user installs the `scena` plugin in Claude Code or Codex, and the `scena-cli` package. They can then run `/scena:author`, `/scena:play` and `scena check`.

**Has a prompt written.** The user runs `/scena:author` and says what the prompt should do. They get a `.scena.xml` file that passes `scena check`, and they can read it and see its logic.

**Plays a prompt.** The user runs `/scena:play` on a prompt file, and the actor carries it out.

**Changes a prompt.** The user edits a prompt, by hand or with an agent, and runs `scena check`. They see each error with its line and the rule it breaks, or nothing when the prompt passes.

## Author

**Writes a prompt.** The author reads the spec and the practice guide, writes the prompt, and runs `scena check`. It fixes what the checker reports until the prompt passes.

## Actor

**Follows a prompt.** The actor reads the prompt file in full and does what it says.

## Maintainer

**Adds a slice.** The maintainer brings one feature of the language across from `poc/` in one change: its part of the spec, the schema, the checker, `scena:play`, the practice guide and the evals.

**Makes a release.** The maintainer runs the evals on both harnesses, records the results, sets the plugin's version and publishes.
