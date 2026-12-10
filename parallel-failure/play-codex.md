# parallel-failure: scena:play on codex

- Date: 2026-12-10 12:46 UTC
- Commit: e405e06
- Harness: codex-cli 0.175.0
- Model: gpt-6.1-terra
- Effort: low
- Passed: 0 of 3

## Runs

1. the harness exited with status 1; first.txt holds [], not ['done', 'caught']; third.txt holds [], not ['done', 'caught']; the session's events do not match the order [{'child': 'end'}, {'child': 'end'}, {'child': 'end'}, {'call': 'first'}]; the session launched 0 subagents as scena:play requires, not 3
2. the harness exited with status 1; first.txt holds [], not ['done', 'caught']; third.txt holds [], not ['done', 'caught']; the session's events do not match the order [{'child': 'end'}, {'child': 'end'}, {'child': 'end'}, {'call': 'first'}]; the session launched 0 subagents as scena:play requires, not 3
3. the harness exited with status 1; first.txt holds [], not ['done', 'caught']; third.txt holds [], not ['done', 'caught']; the session's events do not match the order [{'child': 'end'}, {'child': 'end'}, {'child': 'end'}, {'call': 'first'}]; the session launched 0 subagents as scena:play requires, not 3
