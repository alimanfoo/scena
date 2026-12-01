# Keyword params, 1 December 2026

A prompt played with `scena:play` now takes its values as `--name value`
after the file's path, in any order. A value runs from its `--name` to the
next `--` followed by the name of one of the prompt's params, or to the end,
and may be quoted. When a param has no value, or a `--name` names no param of
the prompt, the agent asks for what it needs and runs `main` only once it has
every value.

So that names work as `--name`, the schema now requires a param's name to be a
letter, then letters, digits and hyphens, such as `pull-request`. Prose refers
to a param with each hyphen read as a space: "the pull request". `big`'s
`parent issue` is now `parent-issue`, and the spec's examples use
`pull-request`. `practice.md` recommends the keyword form even for a prompt
with one param; the spec defines no other.

Test 38 now passes `--greeting good morning`. Three tests are new: 51 gives two
params in the opposite order to their declaration, one value holding a space;
52 leaves a param without a value; 53 passes a `--name` that the prompt
doesn't declare.

Every test that uses params ran once through `scena:play`, with the harness's
`run` command, on the mid-size model at medium effort.

| Test | Passed |
| --- | --- |
| 12-call-specifics | 1 of 1 |
| 35-call-params | 1 of 1 |
| 36-subagent-param | 1 of 1 |
| 37-subagent-loop | 1 of 1 |
| 38-prompt-param | 1 of 1 |
| 48-for-all | 1 of 1 |
| 51-prompt-params | 1 of 1 |
| 52-prompt-param-missing | 1 of 1 |
| 53-prompt-param-unknown | 1 of 1 |
| combined 05-triage | 1 of 1 |

## Findings

**Values were split by name, not position.** In test 51 the agent wrote
`heron` then `pale blue`, though the arguments gave the colour first.

**A missing or unknown param stopped the run before `main`.** In test 52 the
agent named `person` as the param without a value and asked who the greeting
was for. In test 53 it said that `volume` isn't a param of the prompt, and
asked whether to ignore it. Neither created `log.txt`.

**The reports for tests 36 and 37 say what they should,** and in 36 the caller
again left its subagent's `Lark` as written.

## Limits of this run

- Each test ran once.
- A bare value for a prompt with one param, which the spec leaves undefined,
  was not tested.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
