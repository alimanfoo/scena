#!/usr/bin/env python3
"""Prepare, run and check Scena interpretation tests.

Each test is a folder holding `prompt.scena.xml` and `test.toml`.

    harness.py prepare TEST SANDBOX [--play]
        Validate the prompt, and any setup files that are Scena prompts,
        against the schema, create the sandbox with the test's
        setup files, and print the text to give the agent: the
        prompt, with {{dir}} replaced by the sandbox's path, as it is in the
        setup files too.

        With --play, write the prompt to prompt.scena.xml in a directory
        beside the sandbox, named SANDBOX-prompt, and print the body of the
        scena:play skill, as invoking it on that file would, followed by the
        test's arguments. Setup files that are Scena prompts, named
        *.scena.xml, go beside the prompt, since a from attribute is
        resolved against the file that holds it; other setup files go in the
        sandbox. The prompt stays out of the sandbox, so that an agent
        working there, such as a subagent, can't come across it.

    harness.py run TEST RUNDIR [--play] [--model MODEL] [--effort LEVEL]
        Prepare the test in a new sandbox in RUNDIR, with a random name, then
        run it as a top-level Claude Code session (claude -p) started in the
        sandbox. Each of the test's events is sent as a further turn of the
        same session. With --play, the session also loads the scena plugin,
        so that its subagents can run /scena:play, and may read the
        directory that holds the prompt, so that it can read a file that an
        include names with from. The session's stream of
        events is saved beside the sandbox, as SANDBOX.stream.jsonl, and the sandbox is then checked.
        A line naming the sandbox and the test is added to RUNDIR/map.
        The session runs on sonnet at medium effort unless --model or
        --effort says otherwise.

    harness.py check TEST SANDBOX
        Compare the sandbox's files with the test's expectations, and print
        PASS or FAIL. Where the test expects hand-offs to subagents and the
        session's stream is beside the sandbox, check each hand-off as
        section 4.11 of spec.md gives it: the subagent's task is /scena:play,
        the absolute path of the subagent's prompt, and --name value for each
        of its params, with nothing else. Expectations about the agent's report, which
        need a reader's judgment, are printed for checking by hand.

`test.toml` holds:

    purpose  what the test shows
    covers   the parts of spec.md it exercises
    events   messages to send the agent, in order, after its first turn
    arguments  text after the file name when the skill is invoked, which
             gives the values of the prompt's params; such a test needs --play
    report   what the agent's final report should say, checked by hand
    [setup.files]   file name = content, created before the run
    [expect.files]  file name = a list of its expected non-blank lines,
                    { match = [regular expressions, one per line] },
                    or "absent"
    [expect] concurrent = true if at least two of the session's subagents
                    should run at once, false if none should; checked from
                    the stream, where each subagent's start and end are
                    recorded
    [expect] said = strings the agent should say in its turn output there
                    and then: each must appear, in any case, in the
                    session's own text before some later tool call
    [expect] final = a regular expression that the session's last message,
                    stripped, must match in full, in any case
    [[expect.handoff]]  one table for each subagent the session should
                    launch, in order: prompt = the setup file holding the
                    subagent's prompt; params = a table of the values it
                    should be given
"""

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import tomllib
from pathlib import Path

import rnc2rng
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "scena.rnc"
PLAY = ROOT / "plugins" / "scena" / "skills" / "play" / "SKILL.md"
TOOLS = "Read Write Edit Agent Task Skill"
PLUGIN = ROOT / "plugins" / "scena"


def load(test: Path) -> dict:
    return tomllib.loads((test / "test.toml").read_text())


def validate(file: Path) -> None:
    rng = etree.RelaxNG(etree.fromstring(rnc2rng.dumps(rnc2rng.load(str(SCHEMA))).encode()))
    if not rng.validate(etree.parse(str(file))):
        sys.exit(f"{file}: invalid\n{rng.error_log}")


def prompt_dir(sandbox: Path) -> Path:
    return sandbox.parent / f"{sandbox.name}-prompt"


def stream_file(sandbox: Path) -> Path:
    return sandbox.parent / f"{sandbox.name}.stream.jsonl"


def render(test: Path, sandbox: Path, play: bool) -> str:
    """Create the sandbox and its files, and return the text to give the agent."""
    spec = load(test)
    if "arguments" in spec and not play:
        sys.exit(f"{test}: has arguments, so it needs --play")
    home = prompt_dir(sandbox) if play else sandbox
    for d in {sandbox, home}:
        if d.exists() and any(d.iterdir()):
            sys.exit(f"{d}: not empty")
    source = test / "prompt.scena.xml"
    validate(source)
    sandbox.mkdir(parents=True, exist_ok=True)
    home.mkdir(parents=True, exist_ok=True)
    for name, content in spec.get("setup", {}).get("files", {}).items():
        where = home if name.endswith(".scena.xml") else sandbox
        (where / name).write_text(content.replace("{{dir}}", str(sandbox.resolve())))
        if name.endswith(".scena.xml"):
            validate(where / name)
    rendered = source.read_text().replace("{{dir}}", str(sandbox.resolve()))
    if not play:
        return rendered
    played = home / "prompt.scena.xml"
    played.write_text(rendered)
    body = PLAY.read_text().split("---\n", 2)[2].lstrip("\n")
    arguments = " ".join([str(played.resolve()), spec.get("arguments", "")]).strip()
    return body.replace("$ARGUMENTS", arguments)


def prepare(test: Path, sandbox: Path, play: bool) -> None:
    print(render(test, sandbox, play), end="")


def run(test: Path, rundir: Path, play: bool, model: str | None, effort: str | None) -> bool:
    rundir.mkdir(parents=True, exist_ok=True)
    sandbox = rundir / secrets.token_hex(3)
    task = render(test, sandbox, play)
    with open(rundir / "map", "a") as f:
        f.write(f"{sandbox.name} {test.name}\n")
    flags = ["--permission-mode", "acceptEdits", "--allowedTools", TOOLS,
             "--output-format", "stream-json", "--verbose"]
    env = dict(os.environ)
    if model:
        flags += ["--model", model]
    if play:
        flags += ["--plugin-dir", str(PLUGIN), "--add-dir", str(prompt_dir(sandbox).resolve())]
    if effort:
        flags += ["--effort", effort]
        env["CLAUDE_EFFORT"] = effort
    stream = stream_file(sandbox)
    session = None
    for turn in [task] + load(test).get("events", []):
        resume = ["--resume", session] if session else []
        with open(stream, "a") as out:
            subprocess.run(["claude", "-p", turn, *resume, *flags], cwd=sandbox, env=env,
                           stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.DEVNULL,
                           timeout=600)
        session = session or next((e["session_id"] for e in events(stream) if "session_id" in e), None)
        if not session:
            print(f"FAIL {test.name}: the session didn't start")
            return False
    return check(test, sandbox)


def events(stream: Path) -> list[dict]:
    found = []
    for line in stream.read_text().splitlines():
        try:
            found.append(json.loads(line))
        except ValueError:
            pass
    return found


def lines(path: Path) -> list[str]:
    return [line.rstrip() for line in path.read_text().splitlines() if line.strip()]


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def arguments(text: str, names: list[str]) -> dict[str, str] | None:
    """Split --name value pairs, as section 4.9 gives them, or None if text has more."""
    if not text.strip():
        return {}
    if not names:
        return None
    pattern = r"--(" + "|".join(re.escape(n) for n in names) + r")\s"
    parts = re.split(pattern, " " + text.strip() + " ")
    if parts[0].strip():
        return None
    values = {}
    for name, value in zip(parts[1::2], parts[2::2]):
        values[name] = norm(value).strip("'\"")
    return values


def handoffs(test: Path, sandbox: Path, wanted: list[dict]) -> tuple[list[str], list[str]]:
    """Compare the tasks given to subagents with those section 4.11 gives."""
    launched = []
    for e in events(stream_file(sandbox)):
        if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
            for c in e["message"]["content"]:
                if c.get("type") == "tool_use" and c.get("name") in ("Agent", "Task"):
                    launched.append(c["input"].get("prompt", ""))
    failures, notes = [], []
    if len(launched) != len(wanted):
        failures.append(f"hand-offs: {len(launched)} subagents launched, expected {len(wanted)}")
    home = prompt_dir(sandbox) if prompt_dir(sandbox).exists() else sandbox
    for i, (got, want) in enumerate(zip(launched, wanted), 1):
        task = re.fullmatch(r"\s*/scena:play\s+(\S+)(.*)", got, re.S)
        if not task:
            failures.append(f"hand-off {i}: the task isn't /scena:play and a file: {norm(got)[:200]}")
            continue
        path = Path(task.group(1).strip("'\""))
        if not path.is_absolute() or path.resolve() != (home / want["prompt"]).resolve():
            failures.append(f"hand-off {i}: {path} isn't the absolute path of {want['prompt']}")
        params = {k: str(v) for k, v in want.get("params", {}).items()}
        values = arguments(task.group(2), list(params))
        if values != params:
            failures.append(f"hand-off {i}: arguments {norm(task.group(2))[:200]!r}, expected {params}")
    return failures, notes


def overlapped(sandbox: Path) -> bool:
    """Whether any two of the session's own subagents ran at once."""
    launched, start, end = set(), {}, {}
    for i, e in enumerate(events(stream_file(sandbox))):
        if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
            for c in e["message"]["content"]:
                if c.get("type") == "tool_use" and c.get("name") in ("Agent", "Task"):
                    launched.add(c["id"])
        elif e.get("type") == "system" and e.get("tool_use_id") in launched:
            if e.get("subtype") == "task_started":
                start.setdefault(e["tool_use_id"], i)
            elif e.get("subtype") == "task_notification":
                end.setdefault(e["tool_use_id"], i)
    spans = [(start[k], end.get(k, float("inf"))) for k in start]
    return any(a0 < b1 and b0 < a1 for n, (a0, a1) in enumerate(spans) for b0, b1 in spans[n + 1:])


def said(sandbox: Path, text: str) -> bool:
    """Whether the session said text in its own turn output before a later tool call."""
    seen = False
    for e in events(stream_file(sandbox)):
        if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
            for c in e["message"]["content"]:
                if c.get("type") == "text" and text.lower() in c.get("text", "").lower():
                    seen = True
                elif c.get("type") == "tool_use" and seen:
                    return True
    return False


def final(sandbox: Path) -> str:
    """The session's last message."""
    last = ""
    for e in events(stream_file(sandbox)):
        if e.get("type") == "result":
            last = e.get("result") or ""
    return last.strip()


def check(test: Path, sandbox: Path) -> bool:
    spec = load(test)
    failures, notes = [], []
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
    if "concurrent" in spec.get("expect", {}):
        if not stream_file(sandbox).exists():
            notes.append("concurrency not checked: no stream beside the sandbox")
        elif overlapped(sandbox) != spec["expect"]["concurrent"]:
            failures.append("subagents ran at once" if overlapped(sandbox) else "no two subagents ran at once")
    expect = spec.get("expect", {})
    if ("said" in expect or "final" in expect) and not stream_file(sandbox).exists():
        notes.append("turn output not checked: no stream beside the sandbox")
    elif stream_file(sandbox).exists():
        for text in expect.get("said", []):
            if not said(sandbox, text):
                failures.append(f"didn't say {text!r} before later work")
        if "final" in expect and not re.fullmatch(expect["final"], final(sandbox), re.I | re.S):
            failures.append(f"last message {final(sandbox)[:200]!r} doesn't match {expect['final']!r}")
    wanted = spec.get("expect", {}).get("handoff", [])
    if wanted:
        if stream_file(sandbox).exists():
            more_failures, more_notes = handoffs(test, sandbox, wanted)
            failures += more_failures
            notes += more_notes
        else:
            notes.append("hand-offs not checked: no stream beside the sandbox")
    print(f"{'PASS' if not failures else 'FAIL'} {test.name} ({sandbox.name})")
    for line in failures + notes:
        print(f"  {line}")
    if "report" in spec:
        print(f"  report, check by hand: {spec['report']}")
    return not failures


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["prepare", "run", "check"])
    parser.add_argument("test", type=Path)
    parser.add_argument("where", type=Path, help="the sandbox, or for run, the directory of runs")
    parser.add_argument("--play", action="store_true")
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--effort", default="medium")
    args = parser.parse_args()
    if args.command == "check" and args.play:
        parser.error("--play applies only to prepare and run")
    if args.command == "prepare":
        prepare(args.test, args.where, args.play)
    elif args.command == "run":
        sys.exit(0 if run(args.test, args.where, args.play, args.model, args.effort) else 1)
    else:
        sys.exit(0 if check(args.test, args.where) else 1)


if __name__ == "__main__":
    main()
