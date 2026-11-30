# Played baseline on a mid-size model, 30 November 2026

Every earlier run used the largest model at the highest effort. This run asked
how far the results hold on a mid-size model at medium effort.

Two changes came first. `scena:play` now resolves only a path in a `from`
attribute against the file that holds it; it used to resolve every relative
path in the program that way, including a file named in a `do`, which would
have sent `log.txt` next to the program. And the harness's played mode now
writes the program and its library files to a directory beside the sandbox,
so the program's directory and the working directory differ, as in real use,
and a subagent working in the sandbox can't come across the program.

All 38 tests ran once through `scena:play`, as top-level sessions with
`claude -p`, from the sandbox directory. Every session ran on the mid-size
model, as its stream records. The effort level isn't recorded in the stream;
it was set to medium both on the command line and in the environment.

36 of 38 pass.

| Tests | Result |
| --- | --- |
| 01–16, 18–35, 37, 38 | pass |
| 17-for-each | **fail**: `item:apple`, where `item: apple` was expected |
| 36-subagent-parameter | **fail**: `LARK`, where `Lark` was expected |

## Findings

**The constructs held on the smaller model.** Guards, choices, loops, scoped
content, calls with parameters, handlers across turns, calls from files and
the played program's argument all behaved as on the larger model. The handlers
in tests 23 and 33 didn't fire on the program or on "How is it going?", and
fired once on the request to deploy.

**Every hand-off to a subagent was exact.** All five launches in tests 29, 30,
36 and 37 passed the prompt as written, with each declaration filled in and
nothing added. Two of them left out the outer `<prompt>` tags, passing what is
inside them unchanged.

**Test 17 failed on its own wording.** Its `do` reads "Append the line item:
followed by the line's text to log.txt". The agent read that literally, with
no space after the colon, and said so. The larger model has always added a
space. The test is ambiguous, not the language.

**In test 36, the caller enforced its constraint on the subagent's work after
the hand-off.** The hand-off was exact, and the subagent wrote `Lark`. The
caller then ran `tr a-z A-Z` over the whole of `log.txt`, saying that the
program requires every line added to `log.txt` to be in capitals. So the
boundary held as the work crossed, and the caller treated the result as its
own output. Nothing in the program asks for that action: the caller made it up
to satisfy an `always`. A second played run of test 36 on the same model, made
while testing the harness's `run` command, did the same. In test 37, the caller noticed that its subagents'
lines were in lowercase and left them.

**The permission check blocked a few commands.** In tests 27 and 28 the agent's
first command also read a file in the program's directory, outside the working
directory, and was blocked; the agent recovered by rewriting `log.txt` in full.
In test 18 a shell loop was blocked, and the agent ran its passes one by one.

## Limits of this run

- Each test ran once.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
