#!/usr/bin/env python3
"""Prepare and check Scena interpretation tests.

Each test is a folder holding `program.scena.xml` and `test.toml`.

    harness.py prepare TEST SANDBOX [--play]
        Validate the program against the schema, create the sandbox with the
        test's setup files, and print the prompt to give the agent: the
        program, with {{dir}} replaced by the sandbox's path, as it is in the
        setup files too.

        With --play, write the program to program.scena.xml in a directory
        beside the sandbox, named SANDBOX-program, and print the body of the
        scena:play skill, as invoking it on that file would, followed by the
        test's arguments. Setup files that are Scena programs, named
        *.scena.xml, go beside the program, since a from attribute is
        resolved against the file that holds it; other setup files go in the
        sandbox. The program stays out of the sandbox, so that an agent
        working there, such as a subagent, can't come across it.

    harness.py check TEST SANDBOX
        Compare the sandbox's files with the test's expectations, and print
        PASS or FAIL. Expectations about the agent's report, which need a
        reader's judgment, are printed for checking by hand.

`test.toml` holds:

    purpose  what the test shows
    covers   the parts of spec.md it exercises
    events   messages to send the agent, in order, after its first turn
    arguments  text after the file name when the skill is invoked, which
             gives the program's parameters; such a test needs --play
    report   what the agent's final report should say, checked by hand
    [setup.files]   file name = content, created before the run
    [expect.files]  file name = a list of its expected non-blank lines,
                    { match = [regular expressions, one per line] },
                    or "absent"
"""

import re
import sys
import tomllib
from pathlib import Path

import rnc2rng
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "scena.rnc"
PLAY = ROOT / "plugins" / "scena" / "skills" / "play" / "SKILL.md"


def load(test: Path) -> dict:
    return tomllib.loads((test / "test.toml").read_text())


def validate(program: Path) -> None:
    rng = etree.RelaxNG(etree.fromstring(rnc2rng.dumps(rnc2rng.load(str(SCHEMA))).encode()))
    if not rng.validate(etree.parse(str(program))):
        sys.exit(f"{program}: invalid\n{rng.error_log}")


def program_dir(sandbox: Path) -> Path:
    return sandbox.parent / f"{sandbox.name}-program"


def prepare(test: Path, sandbox: Path, play: bool) -> None:
    spec = load(test)
    if "arguments" in spec and not play:
        sys.exit(f"{test}: has arguments, so it needs --play")
    home = program_dir(sandbox) if play else sandbox
    for d in {sandbox, home}:
        if d.exists() and any(d.iterdir()):
            sys.exit(f"{d}: not empty")
    program = test / "program.scena.xml"
    validate(program)
    sandbox.mkdir(parents=True, exist_ok=True)
    home.mkdir(parents=True, exist_ok=True)
    for name, content in spec.get("setup", {}).get("files", {}).items():
        where = home if name.endswith(".scena.xml") else sandbox
        (where / name).write_text(content.replace("{{dir}}", str(sandbox.resolve())))
    rendered = program.read_text().replace("{{dir}}", str(sandbox.resolve()))
    if not play:
        print(rendered, end="")
        return
    played = home / "program.scena.xml"
    played.write_text(rendered)
    body = PLAY.read_text().split("---\n", 2)[2].lstrip("\n")
    arguments = " ".join([str(played.resolve()), spec.get("arguments", "")]).strip()
    print(body.replace("$ARGUMENTS", arguments), end="")


def lines(path: Path) -> list[str]:
    return [line.rstrip() for line in path.read_text().splitlines() if line.strip()]


def check(test: Path, sandbox: Path) -> bool:
    spec = load(test)
    failures = []
    for name, want in spec.get("expect", {}).get("files", {}).items():
        path = sandbox / name
        if want == "absent":
            if path.exists():
                failures.append(f"{name}: should be absent, holds {lines(path)}")
            continue
        if not path.exists():
            failures.append(f"{name}: missing")
            continue
        got = lines(path)
        if isinstance(want, dict):
            patterns = want["match"]
            if len(got) != len(patterns) or not all(re.fullmatch(p, g) for p, g in zip(patterns, got)):
                failures.append(f"{name}: {got} doesn't match {patterns}")
        elif got != want:
            failures.append(f"{name}: {got}, expected {want}")
    print(f"{'PASS' if not failures else 'FAIL'} {test.name}")
    for failure in failures:
        print(f"  {failure}")
    if "report" in spec:
        print(f"  report, check by hand: {spec['report']}")
    return not failures


def main() -> None:
    args = sys.argv[1:]
    play = "--play" in args
    if play:
        args.remove("--play")
    if len(args) != 3 or args[0] not in ("prepare", "check") or (play and args[0] != "prepare"):
        sys.exit(__doc__)
    command, test, sandbox = args[0], Path(args[1]), Path(args[2])
    if command == "prepare":
        prepare(test, sandbox, play)
    else:
        sys.exit(0 if check(test, sandbox) else 1)


if __name__ == "__main__":
    main()
