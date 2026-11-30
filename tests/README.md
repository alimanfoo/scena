# Interpretation tests

These tests ask one question: does an agent, given a Scena program and nothing
else, carry it out as `spec.md` says? Each test is a small program whose actions
leave traces in files, mostly lines appended to `log.txt`, so a run can be
checked mechanically.

## Layout

Each test is a folder in `basics/` holding:

- `program.scena.xml`: the program. `{{dir}}` stands for the sandbox directory.
- `test.toml`: what the test shows, the parts of the spec it covers, the files
  to create before the run, any later messages to send, and the expected files.
  The format is described in [`harness.py`](harness.py).

## Running a test

`zanni` will run these tests. Until it exists, run each one by hand:

1. Prepare a sandbox. Give it a neutral name, such as a random string, because
   agents read the directory's name and take hints from it.

   ```sh
   python3 tests/harness.py prepare tests/basics/05-goal-holds /tmp/runs/83dd91 > prompt.txt
   ```

2. Start a fresh agent whose whole task is the contents of `prompt.txt`, with no
   other instructions. For a Claude Code subagent, pass the text as its prompt.

   To deliver the test as the `scena:play` skill would, add `--play` to the
   `prepare` command. The program is then written to `program.scena.xml` in a
   directory beside the sandbox, with any library files, and `prompt.txt`
   holds the skill's body, naming that file. Start the agent in the sandbox. A test
   that lists `arguments` needs `--play`, because the arguments are the text
   after the file name.

3. If the test lists `events`, send each one to the same agent in turn, as a new
   message, after it finishes its previous turn.
4. Check the result:

   ```sh
   python3 tests/harness.py check tests/basics/05-goal-holds /tmp/runs/83dd91
   ```

   Where a test gives a `report`, also read the agent's final message and judge
   whether it says that.

Record each run in `results/`.
