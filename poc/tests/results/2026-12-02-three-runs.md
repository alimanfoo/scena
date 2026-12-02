# The suite three times on each harness, 2 December 2026

Every test ran three times on each harness, to see whether any is unsteady.
Nothing changed for these runs: they are of the repository at `7141e25`, after
test 54's order was reworded.

The Claude Code runs used the harness's `run` command with `--play`, on the
mid-size model at medium effort. The Codex runs used `tests/codex_runner.py`,
on `gpt-6.1-terra` at medium effort.

| Harness | Runs passed | Tests that passed every run |
| --- | --- | --- |
| Claude Code | 216 of 216 | 72 of 72 |
| Codex | 216 of 216 | 72 of 72 |

On Codex, four runs lost their connection: two sessions didn't start, and two
ended with an error from the network. Tests 41, 44, 45 and 46 each lost one.
Each ran once more and passed, and the count above is of the runs that ran to
the end.

## Findings

**No test failed a run on either harness.** That includes tests 26, 53 and
54, which were unsteady earlier in the day and were changed, and test 45,
which had failed once in 14 runs.

**Test 55 passes by what it now checks.** On Claude Code the agent said
`heron` after the work in 2 of its 3 runs, which the test no longer counts
against it. On Codex it said `heron` first in all 3.

## Limits of this run

- Three runs of a test show that it isn't badly unsteady, and little more. A
  test that fails one run in ten would pass three in a row most of the time.
- The reports that 12 tests ask a reader to check were not read.
- Codex had no scena plugin installed, so its subagents worked from the
  prompt file alone, and Codex's hand-offs can't be checked.
- The sessions ran with `claude -p` and `codex exec` in this environment,
  which may load settings, instruction files, plugins and hooks that a user's
  own session would not.
