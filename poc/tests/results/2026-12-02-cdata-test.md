# Test 54's order, 2 December 2026

Test 54 was unsteady: with nothing else changed, it passed 4 of 6 runs on
Claude Code. Its second action asked for "a line in the form of the example,
counting up to 3", beside the example `<1> & <2>`. The test expects
`<1> & <2> & <3>`, but an agent also wrote the two lines `<1> & <2>` and
`<2> & <3>`, or the example alone, and said that the order could be read more
than one way.

The order now asks for "one line in the form of the example, with 7 and 8 in
place of 1 and 2", and the test expects `<7> & <8>`. It still shows what the
test is for: that an example in a CDATA section is read as plain text.

The test ran through `scena:play` on Claude Code on the mid-size model, and
on Codex on `gpt-6.1-terra`, at medium effort.

| Test | Claude Code | Codex |
| --- | --- | --- |
| 54-cdata | 10 of 10 | 4 of 4 |

## Limits of this run

- The runs are few.
- The sessions ran with `claude -p` and `codex exec` in this environment,
  which may load settings, instruction files, plugins and hooks that a user's
  own session would not.
