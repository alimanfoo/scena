# Interpretation tests

These tests ask one question: does an agent, given a Scena prompt and nothing
else, carry it out as `spec.md` says? Each test is a small prompt whose actions
leave traces in files, mostly lines appended to `log.txt`, so a run can be
checked mechanically.

## Layout

Each test is a folder, in `basics/` for a test of one feature and in
`combined/` for a test that combines several, holding:

- `prompt.scena.xml`: the prompt. `{{dir}}` stands for the sandbox directory.
- `test.toml`: what the test shows, the parts of the spec it covers, the files
  to create before the run, any later messages to send, and the expected files.
  The format is described in [`harness.py`](harness.py).

## Running a test

The `scena` command-line tool will run these tests. Until it exists, the
harness runs each one as a top-level Claude Code session, with `claude -p`:

```sh
python3 tests/harness.py run tests/basics/05-goal-holds /tmp/runs
```

This prepares the test in a sandbox in `/tmp/runs` with a random name, because
agents read the directory's name and take hints from it. It starts the session
in the sandbox, sends each of the test's `events` as a further turn of the same
session, saves the session's stream of events beside the sandbox, and checks
the result. `/tmp/runs/map` records which sandbox holds which test.

- `--play` delivers the test as the `scena:play` skill would. The prompt is
  written to a directory beside the sandbox, with any files it includes, and the
  session is given the skill's body, naming that file. A test that lists
  `arguments` needs `--play`.
- `--model` and `--effort` choose the session's model and effort level. Tests
  run on `sonnet` at `medium` effort unless otherwise specified, and those are
  the defaults.

To run the whole suite, eight tests at a time:

```sh
ls tests/basics | xargs -P 8 -I{} python3 tests/harness.py run tests/basics/{} /tmp/runs --play
```

The check compares the sandbox's files with the test's expectations. Where a
test expects hand-offs to subagents, it also compares each task the session
gave a subagent with the one that section 4.11 of the spec says it should give:
`/scena:play`, the prompt's absolute path, and its values. Where a test gives a `report`, read the agent's final message in the
saved stream and judge whether it says that.

To run a test by other means, `prepare` creates the sandbox and prints what
to give the agent, and `check` checks the result:

```sh
python3 tests/harness.py prepare tests/basics/05-goal-holds /tmp/runs/83dd91 > task.txt
python3 tests/harness.py check tests/basics/05-goal-holds /tmp/runs/83dd91
```

`codex_runner.py` runs tests through Codex, with `codex exec`, on
`gpt-6.1-terra` at medium effort unless `--model` or `--effort` says
otherwise. It prepares and checks each test with the harness's own code. It
reads a session's launches of subagents from the session files that Codex
writes, and can't check the task of a hand-off, which Codex encrypts.

```sh
python3 tests/codex_runner.py /tmp/runs tests/basics/* tests/combined/*
```

Record each run in `results/`.
