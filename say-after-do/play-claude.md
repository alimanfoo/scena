# say-after-do: scena:play on claude

- Date: 2026-12-12 01:04 UTC
- Commit: b677ed6
- Harness: 2.1.345 (Claude Code)
- Model: sonnet
- Effort: low
- Turn timeout: 180 seconds
- Passed: 0 of 2

## Runs

1. the harness exited with status 1; log.txt holds [], not ['one', 'two', 'three']; the session's events do not match the order [{'call': 'one'}, {'say': 'heron'}, {'call': 'two'}, {'say': 'wren'}, {'call': 'three'}]
2. the harness exited with status 1; log.txt holds [], not ['one', 'two', 'three']; the session's events do not match the order [{'call': 'one'}, {'say': 'heron'}, {'call': 'two'}, {'say': 'wren'}, {'call': 'three'}]
