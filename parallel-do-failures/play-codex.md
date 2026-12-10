# parallel-do-failures: scena:play on codex

- Date: 2026-12-10 12:46 UTC
- Commit: e405e06
- Harness: codex-cli 0.175.0
- Model: gpt-6.1-terra
- Effort: low
- Passed: 0 of 3

## Runs

1. the turn did not end within 180 seconds; done.txt holds [], not ['finished', 'caught']; the session's events do not match the order [{'child': 'end'}, {'call': 'caught'}]; the session launched 0 subagents as scena:play requires, not 1
2. the turn did not end within 180 seconds; done.txt holds [], not ['finished', 'caught']; the session's events do not match the order [{'child': 'end'}, {'call': 'caught'}]; the session launched 0 subagents as scena:play requires, not 1
3. the turn did not end within 180 seconds; done.txt holds ['finished'], not ['finished', 'caught']; the session's events do not match the order [{'child': 'end'}, {'call': 'caught'}]
