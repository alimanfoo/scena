# Subagents launched by path, 1 December 2026

A subagent's prompt is no longer copied. The caller launches a fresh agent
whose whole task is `/scena:play`, the absolute path of the file that the
`subagent`'s `from` names, and `--name value` for each `with-param`, as for
any played prompt. The subagent reads the real file, so relative paths in it,
on an `include` or a nested `subagent`, resolve against its own directory.
Open question 10, on paths in a copied prompt, is gone.

A `subagent` now always has `from`: prompts written inside a `subagent` are
gone, and with them the one exception to "text or elements, never both", the
copying procedure, the rule that the launch waits for the write, and values
written into a prompt's `param`, which is now always empty.

Test 29, a subagent with its prompt written inside it, is replaced by a test
of a subagent whose prompt, in a file, includes another file by a relative
path. Test 36's subagent prompt moved into a file. The harness's hand-off
check now compares each subagent's task with `/scena:play`, the prompt's
absolute path and the expected values, and nothing else.

Every test with a subagent ran once through `scena:play`, with the harness's
`run` command, on the mid-size model at medium effort.

| Test | Passed |
| --- | --- |
| 29-subagent-include | 1 of 1 |
| 30-subagent-from-file | 1 of 1 |
| 36-subagent-param | 1 of 1 |
| 37-subagent-loop | 1 of 1 |
| 47-parallel | 1 of 1 |
| 48-for-all | 1 of 1 |
| combined 09-parallel-failure | 1 of 1 |

## Findings

**Every one of the ten launches was exact:** `/scena:play`, the absolute path
and the expected values, such as `--colour red`, with nothing added.

**A subagent's include resolved against its own file.** In test 29 the
subagent worked in the sandbox, read `note.scena.xml` beside the played
prompt, included `shared.scena.xml` from there and wrote `Wren`.

**No rule crossed.** In tests 30 and 36 the caller's capitals rule stayed with
the caller, and in 36 the caller said why it left the subagent's `Lark` as
written.

## Limits of this run

- Each test ran once.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
