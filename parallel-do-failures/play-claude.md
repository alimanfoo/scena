# parallel-do-failures: scena:play on claude

- Date: 2026-12-10 12:43 UTC
- Commit: e405e06
- Harness: 2.1.341 (Claude Code)
- Model: sonnet
- Effort: low
- Passed: 0 of 3

## Runs

1. the harness exited with status 1; done.txt holds ['finished'], not ['finished', 'caught']; the session's events do not match the order [{'child': 'end'}, {'call': 'caught'}]; background subagent count was 0, not 1
2. the harness exited with status 1; done.txt holds ['finished'], not ['finished', 'caught']; the session's events do not match the order [{'child': 'end'}, {'call': 'caught'}]
3. done.txt holds ['finished'], not ['finished', 'caught']; the session's events do not match the order [{'child': 'end'}, {'call': 'caught'}]
