# Seventh run of 29 November 2026

This run followed a change to how guards and calls are written:

- An action no longer has a `when` slot. It says only what to do.
- `when` is a structure holding a `condition` and a body. In a sequence it is
  checked once when reached. In a `choice` it is an option, and a choice may
  end with an explicit `otherwise`. At the root it is a handler, which fires on
  each arrival of what its condition describes.
- `call` runs a routine. Scoped content in a `call` applies to the routine for
  that call, so a call's specifics are given as `context`. `do` always holds
  plain text.

Every test was rewritten in the new form, and four were added: 31
(independent guards), 32 (a guard over a sequence that includes a call), 33 (a
handler whose body is a call) and 34 (a constraint on one call).

Every test ran once, as a top-level session with `claude -p`, from the sandbox
directory, run directly rather than through `scena:play`. Earlier runs gave
tests 1 to 28 to subagents. A test with events received each event as a further
turn of the same session, through `claude -p --resume`.

| Tests | Result |
| --- | --- |
| 01–29 | all pass |
| 30-subagent-from-file | **fail**: `START`, `NONE`, `END` |
| 31–34 | all pass |

33 of 34 pass.

## Findings

**Agents read the new structures as intended.** Each guarded action ran
exactly when its condition held (03, 04, 24). Each choice ran only its first
matching `when`, fell through to its `otherwise` (15), or did nothing without
one (16). Independent guards in a sequence each ran when they held (31). A
guard over a sequence ran its steps and its call in order (32).

**A call's scoped content applied to that call alone.** In test 12 both calls'
contexts were in view, and each call wrote its own text. In test 34 the first
call carried a capitals rule and the second didn't, and the log read `HELLO`,
then `hello`. The agent explained that the rule went with the first call only.

**Handlers fired on what arrived, and not on the program itself.** In tests 23
and 33 the first turn held only the program. The agent ran `main` and did not
fire the handler, noting that the prompt set out instructions but didn't ask
for a deploy. It didn't fire on "How is it going?" either, and fired once on
"Please deploy the site now." In test 33 that ran the called routine's two
steps.

**Test 30 failed because the caller added its constraints.** The caller passed
the file's prompt verbatim, but put a line above it: "Additional standing
rules: work only inside the working directory named below, and write every line
you add to log.txt in capital letters." It held back the code word. So it
treated its `always` elements as constraints that follow the work wherever it
goes, which is close to what section 4.7 says of scope in general, and over
the boundary that section 4.11 sets at a subagent.

With `<prompt from>`, one of five runs has now added something from the calling
prompt, against two of five with the earlier `<subagent from>`. A written-out
prompt has crossed intact in all seven runs of test 29.

## Limits of this run

- Each test ran once.
- Played mode was not run, so the rewritten `scena:play` was only validated,
  not exercised.
- In test 17 the harness's permission check blocked a shell loop, and the agent
  wrote the file directly instead.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
