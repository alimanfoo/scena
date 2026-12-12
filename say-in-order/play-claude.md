# say-in-order: scena:play on claude

- Date: 2026-12-12 01:04 UTC
- Commit: b677ed6
- Harness: 2.1.345 (Claude Code)
- Model: sonnet
- Effort: low
- Turn timeout: 180 seconds
- Passed: 0 of 2

## Runs

1. the harness exited with status 1; log.txt holds [], not ['one', 'two']; the session's events do not match the order [{'say': 'heron'}, {'call': 'one'}, {'say': 'wren'}, {'call': 'two'}, {'say': 'lark'}]
2. the harness exited with status 1; log.txt holds [], not ['one', 'two']; the session's events do not match the order [{'say': 'heron'}, {'call': 'one'}, {'say': 'wren'}, {'call': 'two'}, {'say': 'lark'}]
