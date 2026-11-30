# Launching after the write, 30 November 2026

In two of nine runs of the subagent tests earlier today, the caller sent the
command that writes its copy and the launch of its subagent in one response.
The write failed, the subagent found no file, and the caller had to write the
copy again and launch a second subagent. The rule in `scena:play` said to copy,
fill in, "then launch", which didn't stop the two going out together.

This experiment tried two wordings that make the launch wait for the write.
Each ran through `scena:play` on the mid-size model at medium effort, with the
harness's `run` command: the four subagent tests, three times each.

The first wording changed only the last sentence of the rule:

> Fill in each parameter in the copy with its value. When a tool result shows
> that the file is written, launch the subagent with /scena:play and the file's
> path as its whole task.

The second also says what launching means, and who invokes the skill:

> Fill in each parameter in the copy with its value. When a tool result shows
> that the file is written, launch the subagent as a fresh agent whose whole
> task is /scena:play and the file's path. The subagent invokes the skill on
> the file; you don't.

| | Earlier rule | First wording | Second wording |
| --- | --- | --- | --- |
| Sessions | 9 | 12 | 12 |
| Launched beside another tool call | 3 | 0 | 0 |
| Launched a second subagent after a failed write | 2 | 0 | 0 |
| Caller invoked `scena:play` on the copy itself | 0 | 6 | 0 |
| Caller launched no subagent | 0 | 3 | 0 |
| Passed on files | 9 | 12 | 12 |
| Passed with the hand-off check | 7 | 8 | 10 |

## Findings

**Both wordings made the launch wait.** No caller in either set of twelve
sent its launch in a response with another tool call. Several had a write fail
on the same parser error as before; each saw the failure, wrote the copy again
and only then went on.

**The first wording led half the callers to play the copy themselves.** Six of
twelve invoked `scena:play` on the copy in their own session, which no caller
had done in any earlier run. Three of them then launched a subagent as well.
The other three launched none, and did the subagent's work themselves, in
tests 29, 30 and 36. Each wrote the subagent's line as the subagent would
have, so the files passed, but the work ran in the caller's context: the
boundary that a subagent exists to give was gone. With the launch in a response
of its own, "launch the subagent with /scena:play" was read as an instruction
to invoke the skill.

**The second wording stopped that.** No caller invoked the skill itself, and
every session launched exactly the subagents its test expects, fifteen in all.

**The three remaining failures of the hand-off check are XML declarations.**
In one run of test 36 under the first wording and two under the second, the
copy begins with `<?xml version="1.0" encoding="UTF-8"?>` and is otherwise
exact. The same happened once in the run before. The check compares text, so
it fails a copy that is the same document.

**One caller made its temporary directory inside its working directory.** In
a run of test 36 under the second wording, the copy went to `tmp/` in the
sandbox, where the subagent works.

## Limits of this experiment

- Each wording ran twelve sessions, and the earlier rule's nine come from three
  runs made for other purposes.
- The parser error that fails the write comes from the permission check in
  this environment, so the earlier failure may be rarer elsewhere.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
