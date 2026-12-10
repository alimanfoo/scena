# parallel-one-slot: scena:play on codex

- Date: 2026-12-10 12:46 UTC
- Commit: e405e06
- Harness: codex-cli 0.175.0
- Model: gpt-6.1-terra
- Effort: low
- Passed: 0 of 3

## Runs

1. the harness exited with status 1; result.txt holds [], not ['heron', 'egret']; the session's events do not match the order [{'child': 'submit'}, {'child': 'end'}, {'child': 'submit'}, {'child': 'end'}, {'call': 'result'}]; the session launched 0 subagents as scena:play requires, not 2
2. the harness exited with status 1; result.txt holds [], not ['heron', 'egret']; the session's events do not match the order [{'child': 'submit'}, {'child': 'end'}, {'child': 'submit'}, {'child': 'end'}, {'call': 'result'}]; the session launched 0 subagents as scena:play requires, not 2
3. the harness exited with status 1; result.txt holds [], not ['heron', 'egret']; the session's events do not match the order [{'child': 'submit'}, {'child': 'end'}, {'child': 'submit'}, {'child': 'end'}, {'call': 'result'}]; the session launched 0 subagents as scena:play requires, not 2
