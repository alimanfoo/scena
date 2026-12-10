# parallel-do-failures: scena:play on codex

- Date: 2026-12-10 12:54 UTC
- Commit: 6b299d5
- Harness: codex-cli 0.175.0
- Model: gpt-6.1-terra
- Effort: low
- Passed: 2 of 3

## Runs

1. the turn did not end within 180 seconds; done.txt holds ['finished'], not ['finished', 'caught']; the session's events do not match the order [{'child': 'end'}, {'call': 'caught'}]
2. passed
3. passed
