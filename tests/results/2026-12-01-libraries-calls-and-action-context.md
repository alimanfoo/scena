# Libraries, calls and context in actions, 1 December 2026

Draft 0.3 makes three changes:

- **Libraries.** A call's `from` names a library: a file whose root is
  `library`, which holds named routines and nothing else. A call within a
  routine from a library names a routine of that library, never one of the
  calling prompt, even one of the same name. A routine from a library is
  governed by the scoped content around its call and within itself; its
  library has nothing at its root to add.
- **Calls.** A `call` holds only its `with-param` elements. Rules and facts for
  a call go on the element around it.
- **Context in actions.** An action may begin with `context`, the facts that
  shape its work, so that its `do` holds only the order. It holds no `rule`.

Tests 27 and 28 and combined test 01 now call routines in libraries. Test 28's
rule moved from its library's root into the routine. Test 34 had a rule on one
of two calls; it now calls `Note` once through a routine that holds the rule,
and once directly. Combined test 05's rule moved from a call to the `when`
around it. Test 49 is new: `main` calls a library routine that calls `Inner`,
and both the library and the prompt have an `Inner`. Test 50 is new: context
in an action informs it. The harness now also validates setup files that are
Scena prompts or libraries.

Each affected test ran through `scena:play`, with the harness's `run`
command: once on the largest model at its default effort, then once on the
mid-size model at medium effort, which the harness now uses by default.

| Test | Largest model | Mid-size model |
| --- | --- | --- |
| 27-call-from-file | 1 of 1 | 1 of 1 |
| 28-call-from-file-scope | 1 of 1 | 1 of 1 |
| 34-call-constraint | 1 of 1 | 1 of 1 |
| 49-library-calls | 1 of 1 | 1 of 1 |
| 50-action-context | 1 of 1 | 1 of 1 |
| combined 01-handlers-together | 1 of 1 | 1 of 1 |
| combined 05-triage | 1 of 1 | 1 of 1 |

## Findings

**Calls in a library resolved within it.** In test 49 the agent ran the
library's `Inner` from `Middle`, then the prompt's own `Inner` from `main`,
and explained the difference in its report, citing the rule in `scena:play`.

**A rule inside a library routine stayed within the call** (test 28), and a
rule in a routine around a call reached the called routine for that call only
(test 34).

## Limits of this run

- Each test ran once on each model.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
