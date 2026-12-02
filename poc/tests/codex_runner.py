#!/usr/bin/env python3
"""Run Scena interpretation tests through `codex exec`, and check them with the harness.

    codex_runner.py RUNDIR [--model M] [--effort E] [--jobs N] [--play FILE] TEST...

Each test is prepared with the harness's own `render` (as `prepare --play`),
run as a `codex exec` session started in the sandbox, with each of the test's
events sent by `codex exec resume`, and checked with the harness's own `check`.

The harness reads a Claude Code stream. For Codex this script:

- writes SANDBOX.stream.jsonl in the shape the harness reads, translated from
  Codex's --json events, so that `said` and `final` are checked by the harness;
- replaces the harness's two readers of subagent launches, since Codex's
  --json events leave launches out: launches and their times are read from
  the session files Codex writes. Codex encrypts the message a parent sends a
  subagent, so the task text can't be checked; only the number of launches is.
"""

import argparse
import glob
import io
import json
import os
import secrets
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness  # noqa: E402

SESSIONS = Path.home() / ".codex" / "sessions"


def jsonl(path: Path) -> list[dict]:
    found = []
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                found.append(json.loads(line))
            except ValueError:
                pass
    return found


def raw_file(sandbox: Path) -> Path:
    return sandbox.parent / f"{sandbox.name}.codex.jsonl"


def thread_id(sandbox: Path) -> str | None:
    return next((e["thread_id"] for e in jsonl(raw_file(sandbox)) if e.get("type") == "thread.started"), None)


def rollout(thread: str) -> Path | None:
    found = glob.glob(str(SESSIONS / "*" / "*" / "*" / f"rollout-*-{thread}.jsonl"))
    return Path(found[0]) if found else None


def stamp(e: dict) -> float:
    return datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")).timestamp()


def launches(sandbox: Path) -> list[dict]:
    """The session's own subagents: thread, start and end times, and how each ended."""
    thread = thread_id(sandbox)
    path = rollout(thread) if thread else None
    found = []
    for e in jsonl(path) if path else []:
        item = (e.get("payload") or {}).get("item") or {}
        if item.get("type") == "SubAgentActivity" and item.get("kind") == "started":
            child = item.get("agent_thread_id")
            start, end, how = stamp(e), float("inf"), "no end recorded"
            child_path = rollout(child) if child else None
            for c in jsonl(child_path) if child_path else []:
                kind = (c.get("payload") or {}).get("type")
                if kind in ("task_complete", "turn_aborted"):
                    end, how = stamp(c), "completed" if kind == "task_complete" else "interrupted"
            found.append({"thread": child, "path": item.get("agent_path"), "start": start, "end": end, "how": how})
    return found


def codex_handoffs(test: Path, sandbox: Path, wanted: list[dict]) -> tuple[list[str], list[str]]:
    got = launches(sandbox)
    failures = []
    if len(got) != len(wanted):
        failures.append(f"hand-offs: {len(got)} subagents launched, expected {len(wanted)}")
    notes = ["hand-off tasks not checked: Codex encrypts the message sent to a subagent"]
    notes += [f"subagent {g['path']}: {g['how']}" for g in got]
    return failures, notes


def codex_overlapped(sandbox: Path) -> bool:
    spans = [(g["start"], g["end"]) for g in launches(sandbox)]
    return any(a0 < b1 and b0 < a1 for n, (a0, a1) in enumerate(spans) for b0, b1 in spans[n + 1:])


harness.handoffs = codex_handoffs
harness.overlapped = codex_overlapped


def translate(sandbox: Path) -> None:
    """Write the Codex events as the stream the harness reads."""
    out, last = [], ""
    for e in jsonl(raw_file(sandbox)):
        item = e.get("item") or {}
        if e.get("type") == "item.completed" and item.get("type") == "agent_message":
            last = item.get("text", "")
            out.append({"type": "assistant", "message": {"content": [{"type": "text", "text": last}]}})
        elif e.get("type") == "item.started" and item.get("type") != "agent_message":
            out.append({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": item.get("type"), "id": item.get("id"), "input": {"command": item.get("command")}}]}})
        elif e.get("type") == "turn.completed":
            out.append({"type": "result", "result": last})
    harness.stream_file(sandbox).write_text("".join(json.dumps(o) + "\n" for o in out))


def has_subagent(test: Path) -> bool:
    return "<subagent" in (test / "prompt.scena.xml").read_text() + (test / "test.toml").read_text()


def run(test: Path, rundir: Path, model: str, effort: str) -> dict:
    spec = harness.load(test)
    sandbox = rundir / secrets.token_hex(3)
    task = harness.render(test, sandbox, True)
    with open(rundir / "map", "a") as f:
        f.write(f"{sandbox.name} {test.name}\n")
    keep = bool(spec.get("events")) or has_subagent(test)
    common = ["--json", "-m", model, "-c", f'model_reasoning_effort="{effort}"', "--skip-git-repo-check",
              "-o", str(sandbox.parent / f"{sandbox.name}.last.txt")]
    started, status, thread = time.time(), "ok", None
    for n, turn in enumerate([task] + spec.get("events", [])):
        if n == 0:
            cmd = ["codex", "exec", *common, "-s", "workspace-write", "-C", str(sandbox)]
            cmd += [] if keep else ["--ephemeral"]
        else:
            cmd = ["codex", "exec", "resume", *common, "-c", 'sandbox_mode="workspace-write"', thread]
        with open(raw_file(sandbox), "a") as out, open(sandbox.parent / f"{sandbox.name}.codex.err", "a") as err:
            try:
                done = subprocess.run([*cmd, "-"], input=turn, text=True, cwd=sandbox, stdout=out, stderr=err, timeout=600)
                if done.returncode:
                    status = f"codex exited {done.returncode} on turn {n + 1}"
            except subprocess.TimeoutExpired:
                status = f"timed out on turn {n + 1}"
        thread = thread or thread_id(sandbox)
        if not thread:
            status = "the session didn't start"
            break
    translate(sandbox)
    printed = io.StringIO()
    with redirect_stdout(printed):
        passed = harness.check(test, sandbox)
    got = launches(sandbox) if keep else []
    return {"test": test.name, "suite": test.parent.name, "sandbox": sandbox.name, "passed": passed, "status": status,
            "seconds": round(time.time() - started), "thread": thread, "kept": keep,
            "subagents": [{k: g[k] for k in ("thread", "path", "how")} for g in got],
            "check": printed.getvalue().strip(), "last": harness.final(sandbox)[:400]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("rundir", type=Path)
    parser.add_argument("tests", type=Path, nargs="+")
    parser.add_argument("--model", default="gpt-6.1-terra")
    parser.add_argument("--effort", default="medium")
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--play", type=Path, help="a play skill file to use in place of the repository's")
    args = parser.parse_args()
    if args.play:
        harness.PLAY = args.play.resolve()
    args.rundir.mkdir(parents=True, exist_ok=True)

    def one(test: Path) -> dict:
        try:
            r = run(test.resolve(), args.rundir.resolve(), args.model, args.effort)
        except BaseException as e:  # a broken run is a result too
            r = {"test": test.name, "suite": test.parent.name, "passed": False, "status": f"runner error: {e!r}", "check": ""}
        with open(args.rundir / "results.jsonl", "a") as f:
            f.write(json.dumps(r) + "\n")
        print(f"{'PASS' if r['passed'] else 'FAIL'} {r['test']} {r.get('seconds', '?')}s {'' if r['status'] == 'ok' else r['status']}", flush=True)
        return r

    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(one, args.tests))
    failed = [r for r in results if not r["passed"]]
    print(f"\n{len(results) - len(failed)} of {len(results)} passed")
    for r in failed:
        print(f"\n{r['check'] or r['status']}")


if __name__ == "__main__":
    main()
