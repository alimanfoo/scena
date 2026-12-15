"""Run evals of the scena plugin's skills under Claude Code or Codex.

    uv run evals/run.py --harness claude --skill play [--runs N] [--jobs N]
        [--model M] [--effort E] [--out DIR] [EVAL...]

Each eval is a folder that holds `prompt.scena.xml`, a prompt, and
`eval.toml`, which states the eval's `purpose` and, in `[expect]`, as
`files` or the table `[expect.files]`, the lines that each file should
hold after the prompt is played. A file that does not exist holds no
lines. `eval.toml` may also give:

- `description`, a description of the prompt, as a user would give it to
  `scena:author`.
- `replies`, for a prompt that yields. The runner resumes the session
  with each reply in turn.
- `turn_timeout`, a time limit for each turn under a harness, as
  described below.

`[expect]` may also give:

- `order`, an order of events. An order is a list of items, each either
  a line that the agent says in its own messages, as `{ say = "heron" }`,
  or a word in the arguments of one of its tool calls, as
  `{ call = "one" }`, or a submission or completion of a direct child, as
  `{ child = "submit" }` or `{ child = "end" }`.
- `subagents`, the number of subagents that the playing session and its
  subagents should launch in all as `scena:play` requires. Under Claude
  Code, launches use the Agent tool with a fresh agent and a task that
  invokes `scena:play`. Under Codex, launches use `spawn_agent` with none
  of the launching agent's history. Codex encrypts a subagent's task in
  its log, so under Codex the task is not checked.
- `background_subagents`, the number of these launches that use
  background mode under Claude Code. It is not checked under Codex.
- `peak_children`, the most direct children that may be active at once,
  measured from confirmed starts to completions.
- `work`, a table that supplies the work.py fixture. Its `items` are the
  items that the fixture's local commands should complete before the
  join that the fixture records, and its optional `peak` is the most
  local commands that may be active at once.

An eval of `scena:play` plays the eval's prompt. An eval of `scena:author`
has the author write a prompt from the eval's description, checks that
the checker finds no error in it, then plays it. In each case the eval's
run passes if each of these holds, of those that the eval states:

- no step of the run failed, as described below;
- the files then hold the expected lines;
- the session that played the prompt has events that match the items of
  the order, each after the one before, with no two matched tool calls
  in one response, since a harness can run those concurrently;
- it launched `subagents` subagents, and `background_subagents` of them
  in background mode;
- every direct child that started ended, and no more than
  `peak_children` were active at once;
- the local commands completed exactly the `work` items, with none still
  active, before the join, and no more than its `peak` were active at
  once.

Codex's log records each item of a response apart, so under Codex the
check of tool calls in one response cannot fail. The events of a subagent
are not the session's, though Claude Code's output holds them. When no
eval is named, every eval of the skill is run: for `scena:author`, every
eval with a description.

Each session runs in a new folder with a random name, so that the agent
takes no hints from the name, and the harness's output is kept beside the
folder, under the same name, for inspection. The default output directory
is `$XDG_CACHE_HOME/scena-evals` or `~/.cache/scena-evals` when
`XDG_CACHE_HOME` is unset or empty. The runner leaves this directory in
place, and it can be deleted freely. A prompt is played in a
folder that holds the optional work.py fixture and the prompt files of the eval's
folder, or of the author's: each file whose name ends in `.scena.xml`, at the
same path, so that the files that the prompt includes are there. An author's run
therefore has two folders, side by side: the author's and the play's. The
skills, and the checker that the author runs, come from the plugin in this
working tree. Several runs are made at once, 8 by default. An eval's run
fails if the harness exits with an error status, if its output names no session
to resume when there is a reply, or if a turn of a session, or the
checker, exceeds its time limit. The default is 180 seconds. An eval can
set a per-turn limit for a harness, for example `turn_timeout.codex = 360`
at the top of eval.toml. The checker always has 180 seconds. A turn that
exceeds its limit is stopped, with every process that descends from its
harness, and the runner reports its last recorded tool call. An order
failure names the first unmatched item and the preceding match, or the
two tool calls matched in one response. No process the runner starts
may write a file larger than 64 MiB, so a runaway command cannot fill
the disk. Claude Code
does not update itself during the evals, since its new version would pass
that limit.

By default the agent runs at low reasoning effort, with the model `sonnet`
under Claude Code, and `gpt-6.1-terra` under Codex. The author may run the
checker with `uv run`: under Claude Code, the author may use Bash, and
under Codex, the author's sandbox allows network access and writes to uv's
cache, which `uv run` needs.

Under Codex, the plugin is installed in a temporary Codex home, from a
marketplace that holds a copy of the plugin in this working tree, since
the repository's marketplace names a release. The home holds a copy of
the user's `auth.json`, and a configuration that sets the model, the
reasoning effort and the sandbox, and is deleted after the evals. Codex's
output omits some tool calls, so each session's log, from the home, is
copied beside its folder, and events are read from the log. So is the log
of each subagent that the session launched, directly or not, with the
subagent's thread in its name.
When the runner is interrupted or terminated, it drops the runs that have
not started and starts no new session, and once the sessions under way
have ended, it deletes the Codex home.

The runner prints each run's result. It records each eval's result on the
branch `eval-results`, in `.eval-results/`, a worktree of the branch that
it adds if there is none. That folder is in the repository's main checkout,
even when the runner runs from another of its worktrees, so that every
worktree's records reach the one branch. The record is
`<eval>/<skill>-<harness>.md`, in place of the last, so that an eval can be
run, and its result recorded, apart from the others. The runner does not
commit the records. A record gives the commit that was checked out when the
runs began, and whether the working tree had changes that were not
committed. It lists each run with its problems, numbered in the order in
which the runs were made. Each entry gives the run's start time in UTC,
its duration in whole seconds and the paths of its session logs, with
Codex subagent logs listed after their session's log. An author's sessions
are labelled `write` and `play`. For an eval of `scena:author`, the prompt that
the author wrote in run n, if any, is copied beside the record, as
`<eval>/author-<harness>-<n>.scena.xml`, and each other prompt file that
the author wrote, such as one that the prompt includes, into the folder
`<eval>/author-<harness>-<n>/`, at the same path, in place of those of the
last run.
"""

import argparse
import json
import os
import re
import resource
import shutil
import signal
import subprocess
import tempfile
import threading
import tomllib
from collections import Counter, defaultdict
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from time import monotonic

REPOSITORY = Path(__file__).resolve().parent.parent
PLUGIN = REPOSITORY / "plugins" / "scena"
CHECKER = PLUGIN / "skills" / "author" / "scripts" / "check.py"
EVALS = REPOSITORY / "evals"
SUFFIX = ".scena.xml"
PROMPT = f"prompt{SUFFIX}"
TOML = "eval.toml"
MODELS = {"claude": "sonnet", "codex": "gpt-6.1-terra"}
# The tools that each skill uses under Claude Code.
TOOLS = {
    "play": "Read Write Edit Skill Agent",
    "author": "Read Write Edit Skill Bash",
}
TIMEOUT = 180
# The largest file that a process the runner starts may write, far beyond any
# that a session needs.
FILE_SIZE = 2**26
# Set when the runner stops, so that no new session starts after an interrupt.
STOPPED = threading.Event()


@dataclass(frozen=True)
class Eval:
    """An eval's folder, the lines it expects, its replies and its description.

    The eval expects each file to hold its lines, the session to have
    events that match the items of `order`, in order, and the session to
    launch `subagents` subagents, unless that is None. The session that
    plays the prompt is resumed once for each of `replies`. The description
    is None for an eval that has none.
    """

    folder: Path
    turn_timeout: int
    files: dict[str, list[str]]
    order: list[dict[str, str]]
    subagents: int | None
    background_subagents: int | None
    peak_children: int | None
    work: dict | None
    replies: list[str]
    description: str | None


@dataclass(frozen=True)
class RunResult:
    """One run's timing, session folders in execution order and problems."""

    started: datetime
    duration: int
    folders: list[Path]
    problems: list[str]


def claude_command(*, model: str, effort: str, skill: str, arguments: str) -> list[str]:
    """Return the command that runs a skill under Claude Code."""
    return [
        "claude",
        "-p",
        f"/scena:{skill} {arguments}",
        *claude_options(model=model, effort=effort, skill=skill),
    ]


def claude_options(*, model: str, effort: str, skill: str) -> list[str]:
    """Return the options of a turn of a session of a skill under Claude Code."""
    return [
        "--model",
        model,
        "--effort",
        effort,
        "--plugin-dir",
        str(PLUGIN),
        "--permission-mode",
        "acceptEdits",
        "--allowedTools",
        TOOLS[skill],
        "--output-format",
        "stream-json",
        "--verbose",
    ]


@cache
def uv_cache() -> str:
    """Return the path of uv's cache."""
    return subprocess.run(
        ["uv", "cache", "dir"], capture_output=True, text=True, check=True
    ).stdout.strip()


def codex_config(*, model: str, effort: str, skill: str) -> str:
    """Return the Codex configuration for sessions of a skill, as TOML.

    Codex's commands take the reasoning effort, and the sandbox of a resumed
    session, only through an option that is deprecated, so the configuration
    sets them, and the model with them.
    """
    settings = [
        f"model = {json.dumps(model)}",
        f"model_reasoning_effort = {json.dumps(effort)}",
        'sandbox_mode = "workspace-write"',
    ]
    if skill == "author":
        # uv run fetches the checker's dependency and writes to uv's cache.
        settings += [
            "[sandbox_workspace_write]",
            "network_access = true",
            f"writable_roots = [{json.dumps(uv_cache())}]",
        ]
    return "".join(f"{setting}\n" for setting in settings)


def codex_command(*, skill: str, arguments: str) -> list[str]:
    """Return the command that runs a skill under Codex."""
    return [
        "codex",
        "exec",
        "--json",
        "--skip-git-repo-check",
        f"$scena:{skill} {arguments}",
    ]


def command(*, args: argparse.Namespace, skill: str, arguments: str) -> list[str]:
    """Return the command that runs a skill under the chosen harness."""
    if args.harness == "claude":
        return claude_command(
            model=args.model, effort=args.effort, skill=skill, arguments=arguments
        )
    return codex_command(skill=skill, arguments=arguments)


def resume_command(*, args: argparse.Namespace, identity: str, reply: str) -> list[str]:
    """Return the command that resumes a session of scena:play with a reply.

    The identity is the session's, under Claude Code, or its thread's, under
    Codex.
    """
    if args.harness == "claude":
        options = claude_options(model=args.model, effort=args.effort, skill="play")
        return ["claude", "-p", reply, "--resume", identity, *options]
    return [
        "codex",
        "exec",
        "resume",
        "--json",
        "--skip-git-repo-check",
        identity,
        reply,
    ]


def identity(*, output: Path) -> str | None:
    """Return the identity of the session whose output a file holds, if it names one.

    Claude Code's output names the session, and Codex's names its thread.
    """
    for line in output.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "thread.started":
            return event["thread_id"]
        if "session_id" in event:
            return event["session_id"]
    return None


@contextmanager
def codex_home(*, config: str) -> Generator[dict[str, str]]:
    """Yield an environment whose Codex home has the working tree's plugin installed.

    The home's configuration holds the given TOML, to which installing the
    plugin adds.
    """
    user_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    with tempfile.TemporaryDirectory() as home:
        shutil.copy(user_home / "auth.json", home)
        (Path(home) / "config.toml").write_text(config, encoding="utf-8")
        marketplace = Path(home) / "marketplace"
        shutil.copytree(
            PLUGIN,
            marketplace / "plugins" / "scena",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        manifest = json.loads(
            (REPOSITORY / ".claude-plugin" / "marketplace.json").read_text(
                encoding="utf-8"
            )
        )
        for entry in manifest["plugins"]:
            entry["source"] = "./plugins/scena"
        (marketplace / ".claude-plugin").mkdir()
        (marketplace / ".claude-plugin" / "marketplace.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        env = {**os.environ, "CODEX_HOME": home}
        for step in (
            ["marketplace", "add", str(marketplace)],
            ["add", "scena@scena"],
        ):
            subprocess.run(
                ["codex", "plugin", *step],
                env=env,
                check=True,
                capture_output=True,
            )
        yield env


@contextmanager
def harness_env(*, args: argparse.Namespace) -> Generator[dict[str, str]]:
    """Yield the environment in which the chosen harness runs the chosen skill."""
    if args.harness == "codex":
        config = codex_config(model=args.model, effort=args.effort, skill=args.skill)
        with codex_home(config=config) as env:
            yield env
    else:
        yield {**os.environ, "DISABLE_AUTOUPDATER": "1"}


def differences(*, expected: dict[str, list[str]], folder: Path) -> list[str]:
    """Return how the files in a folder differ from the expected lines."""
    problems = []
    for name, lines in expected.items():
        path = folder / name
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if (found := text.splitlines()) != lines:
            problems.append(f"{name} holds {found}, not {lines}")
    return problems


@dataclass(frozen=True)
class Event:
    """A message line, tool call, or direct child submission or completion.

    The text is the line, or the tool call's arguments as JSON. The response
    identifies the response, or the child notification for a completion.
    """

    kind: str
    text: str
    response: str
    child: str | None = None
    tool: str | None = None


def lines(*, text: str, response: str) -> list[Event]:
    """Return the lines of a message as events."""
    return [
        Event(kind="say", text=line.strip(), response=response)
        for line in text.splitlines()
    ]


def claude_events(*, event: dict, children: set[str]) -> list[Event]:
    """Return the events in one of Claude Code's output events.

    Children holds the IDs of the parent's Agent calls awaiting completion.
    Claude Code also reports progress of other tools and of nested agents.
    """
    if event.get("parent_tool_use_id"):
        return []
    child = event.get("tool_use_id")
    if child in children:
        if event.get("subtype") == "task_started":
            return [Event(kind="child", text="start", response=child, child=child)]
        if event.get("subtype") == "task_notification" and event.get("status") in (
            "completed",
            "failed",
            "stopped",
        ):
            children.remove(child)
            return [Event(kind="child", text="end", response=child, child=child)]
    if event.get("type") != "assistant":
        return []
    return claude_response(message=event["message"], children=children)


def claude_response(*, message: dict, children: set[str]) -> list[Event]:
    """Read a response and remember the tools that submit children."""
    response = message["id"]
    found = []
    for block in message["content"]:
        if block["type"] == "text":
            found += lines(text=block["text"], response=response)
        elif block["type"] == "tool_use":
            if block["name"] == "Agent":
                children.add(block["id"])
                found.append(Event(kind="child", text="submit", response=response))
            found.append(
                Event(
                    kind="call",
                    text=json.dumps(block["input"]),
                    response=response,
                    tool=block["name"],
                )
            )
    return found


def codex_child_start(*, output: object, response: str) -> list[Event]:
    """Read the task name from a successful spawn result."""
    if not isinstance(output, str):
        return []
    try:
        result = json.loads(output)
    except json.JSONDecodeError:
        return []
    if isinstance(result, dict) and isinstance(child := result.get("task_name"), str):
        return [Event(kind="child", text="start", response=response, child=child)]
    return []


def codex_events(*, entry: dict, response: str, spawns: set[str]) -> list[Event]:
    """Return the events in one entry of Codex's session log.

    The log records each item of a response apart, so each item is a
    response of its own.
    """
    if entry.get("type") != "response_item":
        return []
    item = entry["payload"]
    if item["type"] == "function_call_output" and item.get("call_id") in spawns:
        spawns.remove(item["call_id"])
        return codex_child_start(output=item["output"], response=response)
    if item["type"] == "message" and item["role"] == "assistant":
        text = "".join(part.get("text", "") for part in item["content"])
        return lines(text=text, response=response)
    if item["type"] == "agent_message" and any(
        part.get("text", "").startswith("Message Type: FINAL_ANSWER\n")
        for part in item["content"]
    ):
        return [
            Event(kind="child", text="end", response=response, child=item.get("author"))
        ]
    if item["type"].endswith("_call"):
        call = Event(
            kind="call",
            text=json.dumps(item),
            response=response,
            tool=item.get("name", item["type"]),
        )
        found = [call]
        if item.get("name") == "spawn_agent":
            spawns.add(item["call_id"])
            found.insert(0, Event(kind="child", text="submit", response=response))
        return found
    return []


def events(*, stream: Path, offset: int = 0) -> list[Event]:
    """Return the lines of the agent's messages and its tool calls, in order.

    The stream is Claude Code's output, or Codex's session log. Thinking is
    not an event. Lines that are not JSON, such as warnings, are skipped.
    """
    found = []
    children: set[str] = set()
    spawns: set[str] = set()
    with stream.open(encoding="utf-8", errors="replace") as lines:
        lines.seek(offset)
        for number, line in enumerate(lines):
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(entry, dict):
                found += claude_events(event=entry, children=children) + codex_events(
                    entry=entry, response=str(number), spawns=spawns
                )
    return found


def claude_handoffs(*, event: dict, background: bool) -> int:
    """Return the number of subagents that one of Claude Code's output events launches.

    A subagent counts if an agent of the session, its own or a subagent,
    launched it with the Agent tool, in the requested mode, and not as a fork,
    which would have the launching agent's conversation, with a task that
    invokes scena:play.
    """
    if event.get("type") != "assistant":
        return 0
    return sum(
        block["type"] == "tool_use"
        and block["name"] == "Agent"
        and bool(block["input"].get("run_in_background")) == background
        and block["input"].get("subagent_type") != "fork"
        and "scena:play" in block["input"].get("prompt", "")
        for block in event["message"]["content"]
    )


def codex_handoffs(*, entry: dict) -> int:
    """Return the number of subagents that one entry of Codex's session log launches.

    A subagent counts if spawn_agent launched it with none of the launching
    agent's history.
    """
    item = entry.get("payload", {}) if entry.get("type") == "response_item" else {}
    if item.get("type") != "function_call" or item.get("name") != "spawn_agent":
        return 0
    try:
        arguments = json.loads(item.get("arguments", ""))
    except json.JSONDecodeError:
        return 0
    return int(isinstance(arguments, dict) and arguments.get("fork_turns") == "none")


def handoff_problems(
    *, expected: int | None, folder: Path, background: int | None = None
) -> list[str]:
    """Return a problem if a folder's session did not launch the expected subagents.

    The subagents are those that the session and its subagents launched,
    which Claude Code's output records, and, under Codex, the session's log
    and the logs of its subagents, kept beside the folder. There is no
    problem if neither count is expected. The Claude Code background count
    is checked when the eval specifies it.
    """
    if expected is None and background is None:
        return []
    streams = [trace(folder=folder), *child_logs(folder=folder)]
    found = 0
    background_count = 0
    for line in (
        line
        for stream in streams
        for line in stream.read_text(encoding="utf-8").splitlines()
    ):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        found += claude_handoffs(event=event, background=False) + codex_handoffs(
            entry=event
        )
        background_count += claude_handoffs(event=event, background=True)
    if (
        background is not None
        and not folder.with_suffix(".log.jsonl").exists()
        and background_count != background
    ):
        return [f"background subagent count was {background_count}, not {background}"]
    found += background_count
    if expected is None or found == expected:
        return []
    return [
        f"the session launched {found} subagents as scena:play requires, not {expected}"
    ]


def matches(*, item: dict[str, str], event: Event) -> bool:
    """Return whether an event matches an item of an eval's order."""
    if "call" not in item:
        return item.get(event.kind) == event.text
    pattern = rf"\b{re.escape(item['call'])}\b"
    return event.kind == "call" and re.search(pattern, event.text) is not None


def work_problems(*, folder: Path, expected: dict | None) -> list[str]:
    """Check the local commands' lifetimes up to the recorded join."""
    if expected is None:
        return []
    path = folder / "work.log"
    events = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    if not events or events.pop() != "joined":
        return ["local work did not finish before the join"]
    active: Counter[str] = Counter()
    completed: Counter[str] = Counter()
    peak = 0
    for event in events:
        action, _, item = event.partition(" ")
        if action == "start":
            active[item] += 1
            peak = max(peak, active.total())
        elif action == "end" and active[item] > 0:
            active[item] -= 1
            completed[item] += 1
        else:
            return [f"unexpected local work event {event!r}"]
    if active.total() or completed != Counter(expected["items"]):
        return [f"local work finished {dict(completed)} with {active.total()} active"]
    if "peak" in expected and peak > expected["peak"]:
        return [f"peak active local commands was {peak}, more than {expected['peak']}"]
    return []


def peak_problems(*, expected: int | None, trace_events: list[Event]) -> list[str]:
    """Check that no more direct children were active at once than expected."""
    if expected is None:
        return []
    active: set[str] = set()
    peak = 0
    for event in trace_events:
        if event.child is None:
            continue
        if event.text == "start" and event.child not in active:
            active.add(event.child)
            peak = max(peak, len(active))
        elif event.text == "end" and event.child in active:
            active.remove(event.child)
        else:
            return [f"unmatched child {event.text} for {event.child}"]
    if active:
        return [f"children with no recorded completion: {', '.join(sorted(active))}"]
    if peak > expected:
        return [f"peak active children was {peak}, more than {expected}"]
    return []


def disorder(*, order: list[dict[str, str]], trace_events: list[Event]) -> list[str]:
    """Return a problem if the session's events do not match the order.

    Each item is matched by the first event that matches it after the event
    that matched the item before. No two matched tool calls may be in one
    response.
    """
    remaining = iter(trace_events)
    calls: dict[str, str] = {}
    previous = "the start of the session"
    batched = None
    for item in order:
        kind, text = next(iter(item.items()))
        expected = f"{kind} {text!r}"
        event = next(
            (event for event in remaining if matches(item=item, event=event)), None
        )
        if event is None:
            return [f"no event matched {expected} after {previous}"]
        previous = expected
        if event.kind == "call":
            if (first := calls.get(event.response)) is not None and batched is None:
                batched = f"{first} and {expected} are in one response"
            calls.setdefault(event.response, expected)
            if event.tool:
                previous = f"{expected} ({event.tool})"
    return [batched] if batched else []


def checker_errors(*, folder: Path) -> list[str]:
    """Return the errors that the checker reports in the prompt in a folder."""
    try:
        result = subprocess.run(
            ["uv", "run", "--quiet", str(CHECKER), PROMPT],
            cwd=folder,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return [f"the checker did not end within {TIMEOUT} seconds"]
    if not result.returncode:
        return []
    output = (result.stdout + result.stderr).splitlines()
    return output or [f"the checker exited with status {result.returncode}"]


def expected_count(*, expected: dict, name: str, path: Path) -> int | None:
    """Read an optional nonnegative count from the eval expectations."""
    count = expected.get(name)
    if count is not None and (type(count) is not int or count < 0):
        raise ValueError(f"{path} must give {name} as a number of zero or more")
    return count


def turn_timeout(*, fields: dict, harness: str, path: Path) -> int:
    """Read the turn limit in seconds for this eval and harness."""
    limits = fields.get("turn_timeout", {})
    if not isinstance(limits, dict) or any(
        name not in MODELS or type(seconds) is not int or seconds < 1
        for name, seconds in limits.items()
    ):
        raise ValueError(
            f"{path} must give turn_timeout in positive seconds per harness"
        )
    return limits.get(harness, TIMEOUT)


def expected_order(*, expected: dict, path: Path) -> list[dict[str, str]]:
    """Read the expected order of messages, calls and child events."""
    order = expected.get("order", [])
    if not all(
        isinstance(item, dict)
        and len(item) == 1
        and (
            next(iter(item)) in ("say", "call")
            or item.get("child") in ("submit", "end")
        )
        and isinstance(next(iter(item.values())), str)
        for item in order
    ):
        raise ValueError(
            f"{path} must give each item of the order as say, call or child"
        )
    return order


def load(*, folder: Path, harness: str) -> Eval:
    """Return the eval in a folder.

    Raise ValueError if the folder is not an eval.
    """
    if not (folder / PROMPT).is_file():
        raise ValueError(f"{folder} is not an eval: it holds no {PROMPT}")
    path = folder / TOML
    try:
        fields = tomllib.loads(path.read_text(encoding="utf-8"))
        expected = fields["expect"]
        files = expected["files"]
    except (OSError, tomllib.TOMLDecodeError, KeyError) as error:
        raise ValueError(f"{path} does not state [expect.files]") from error
    if not all(isinstance(lines, list) for lines in files.values()):
        raise ValueError(f"{path} must give each file's lines as a list")
    order = expected_order(expected=expected, path=path)
    replies = fields.get("replies", [])
    # A reply that begins with a hyphen would be read as an option.
    if not isinstance(replies, list) or not all(
        isinstance(reply, str) and not reply.startswith("-") for reply in replies
    ):
        raise ValueError(
            f"{path} must give its replies as a list of strings, none of which "
            "begins with a hyphen"
        )
    description = fields.get("description")
    if description is not None and not isinstance(description, str):
        raise ValueError(f"{path} must give its description as a string")
    work = expected.get("work")
    if work is not None and not (
        isinstance(work, dict)
        and isinstance(work.get("items"), list)
        and all(isinstance(item, str) for item in work["items"])
        and ("peak" not in work or (type(work["peak"]) is int and work["peak"] >= 0))
    ):
        raise ValueError(
            f"{path} must give expect.work an item list, and any peak as a whole number"
        )
    return Eval(
        work=work,
        turn_timeout=turn_timeout(fields=fields, harness=harness, path=path),
        folder=folder,
        files=files,
        order=order,
        subagents=expected_count(expected=expected, name="subagents", path=path),
        background_subagents=expected_count(
            expected=expected, name="background_subagents", path=path
        ),
        peak_children=expected_count(
            expected=expected, name="peak_children", path=path
        ),
        replies=replies,
        description=description,
    )


def keep_codex_log(*, folder: Path, env: dict[str, str]) -> None:
    """Copy Codex's session log for the session in a folder beside the folder.

    Codex's output names the session's thread, and its log, under the Codex
    home, is named after the thread. A session that wrote no log is skipped.
    The log of each subagent that the session launched, directly or not,
    names the session's thread in its first entry, and is copied beside the
    folder too, with the subagent's thread in its name.
    """
    thread = identity(output=folder.with_suffix(".jsonl"))
    if not thread:
        return
    for log in codex_logs(env=env):
        if log.name.endswith(f"{thread}.jsonl"):
            shutil.copy(log, folder.with_suffix(".log.jsonl"))
            continue
        with log.open(encoding="utf-8") as lines:
            first = lines.readline()
        try:
            entry = json.loads(first)
        except json.JSONDecodeError:
            continue
        meta = entry.get("payload", {}) if isinstance(entry, dict) else {}
        if (
            isinstance(meta, dict)
            and meta.get("session_id") == thread
            and meta.get("id")
        ):
            shutil.copy(log, folder.parent / f"{folder.name}.{meta['id']}.log.jsonl")


def codex_logs(*, env: dict[str, str]) -> Generator[Path]:
    """Find the session logs in the runner's Codex home."""
    yield from Path(env["CODEX_HOME"]).glob("sessions/**/rollout-*.jsonl")


def trace(*, folder: Path) -> Path:
    """Return the file that records the events of the session in a folder.

    Under Codex it is the session log, since Codex's output omits some tool
    calls, and under Claude Code it is the harness's output.
    """
    log = folder.with_suffix(".log.jsonl")
    return log if log.exists() else folder.with_suffix(".jsonl")


def child_logs(*, folder: Path) -> list[Path]:
    """Return the retained Codex subagent logs for a session's folder."""
    return sorted(folder.parent.glob(f"{folder.name}.*.log.jsonl"))


def turn_log_offset(
    *, harness: str, output: Path, env: dict[str, str], thread: str | None
) -> int:
    """Find where a turn will start appending to its session log."""
    if harness == "claude":
        return output.stat().st_size
    if thread is not None:
        for log in codex_logs(env=env):
            if log.name.endswith(f"{thread}.jsonl"):
                return log.stat().st_size
    return 0


def timeout_problem(*, timeout: int, stream: Path, offset: int) -> str:
    """Describe the timeout and the timed-out turn's last tool call."""
    problem = f"the turn did not end within {timeout} seconds"
    for event in reversed(events(stream=stream, offset=offset)):
        if event.tool is not None:
            return f"{problem}; last call: {event.tool}"
    return f"{problem}; no tool call recorded"


def session(
    *,
    args: argparse.Namespace,
    evaluation: Eval,
    folder: Path,
    env: dict[str, str],
    skill: str,
) -> list[str]:
    """Run a harness session in a folder, and return its problems.

    A play session is resumed once for each reply in the eval. Each turn's
    output is kept beside the folder, as is the Codex session log.
    """
    output = folder.with_suffix(".jsonl")
    output.write_text("", encoding="utf-8")

    work_fixture = (folder / "work.py").exists()

    offset = 0

    def run_turn(*, command: list[str], thread: str | None = None) -> list[str]:
        nonlocal offset
        offset = turn_log_offset(
            harness=args.harness, output=output, env=env, thread=thread
        )
        if args.harness == "claude" and work_fixture:
            options = command.index("--allowedTools") + 1
            command[options] += " Bash(./work.py:*)"
        return turn(
            command=command, folder=folder, env=env, timeout=evaluation.turn_timeout
        )

    try:
        try:
            arguments = (
                PROMPT if skill == "play" else f"{PROMPT} {evaluation.description}"
            )
            problems = run_turn(
                command=command(args=args, skill=skill, arguments=arguments)
            )
            replies = evaluation.replies if skill == "play" else []
            for reply in replies:
                if problems:
                    break
                found = identity(output=output)
                if found is None:
                    problems = ["the harness's output names no session to resume"]
                    break
                problems = run_turn(
                    command=resume_command(args=args, identity=found, reply=reply),
                    thread=found,
                )
            return problems
        finally:
            if args.harness == "codex":
                keep_codex_log(folder=folder, env=env)
    except subprocess.TimeoutExpired:
        return [
            timeout_problem(
                timeout=evaluation.turn_timeout,
                stream=trace(folder=folder),
                offset=offset,
            )
        ]


def turn(
    *, command: list[str], folder: Path, env: dict[str, str], timeout: int
) -> list[str]:
    """Run a turn of a harness session in a folder, and return its problems.

    Append the harness's output beside the folder. Raise TimeoutExpired
    after killing a turn that exceeds its limit.
    """
    if STOPPED.is_set():
        return ["the runner was interrupted"]
    with (
        folder.with_suffix(".jsonl").open("a", encoding="utf-8") as output,
        subprocess.Popen(
            command,
            cwd=folder,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
        ) as harness,
    ):
        try:
            status = harness.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            kill_tree(pid=harness.pid)
            raise
    return [f"the harness exited with status {status}"] if status else []


def kill_tree(*, pid: int) -> None:
    """Kill a process and every process that descends from it.

    A harness can run an agent's command in a process group of its own, as
    Claude Code does, out of reach of a signal to the harness's group, so
    the processes are found by their parents, before any is killed.
    """
    listing = subprocess.run(
        ["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True, check=True
    ).stdout
    children = defaultdict(list)
    for line in listing.splitlines():
        child, parent = map(int, line.split())
        children[parent].append(child)
    tree = []
    pending = [pid]
    while pending:
        process = pending.pop()
        tree.append(process)
        pending.extend(children[process])
    for process in tree:
        with suppress(ProcessLookupError):
            os.kill(process, signal.SIGKILL)


def limit_file_size() -> None:
    """Limit the size of each file that the runner, or any process it starts, writes.

    Every process that descends from the runner inherits the limit, in
    whatever process group it runs, so a runaway command fails at the limit
    rather than fill the disk.
    """
    _, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
    soft = FILE_SIZE if hard == resource.RLIM_INFINITY else min(FILE_SIZE, hard)
    resource.setrlimit(resource.RLIMIT_FSIZE, (soft, hard))


def new_folder(*, parent: Path) -> Path:
    """Make a folder with a random name in the parent, and return it."""
    parent.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(dir=parent, prefix=""))


def copy_prompts(*, source: Path, folder: Path) -> None:
    """Copy each prompt file in a folder into another, at the same path.

    A prompt file is one whose name ends in `.scena.xml`.
    """
    for file in source.rglob(f"*{SUFFIX}"):
        target = folder / file.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(file, target)


def play_once(
    *,
    source: Path,
    evaluation: Eval,
    out: Path,
    args: argparse.Namespace,
    env: dict[str, str],
) -> tuple[Path, list[str]]:
    """Play the prompt in a folder once, and return the run's folder and its problems.

    The prompt's files are copied from the source folder.
    """
    folder = new_folder(parent=out)
    copy_prompts(source=source, folder=folder)
    if evaluation.work is not None:
        shutil.copy(EVALS / "fixtures" / "work.py", folder)

    problems = session(
        args=args,
        skill="play",
        folder=folder,
        env=env,
        evaluation=evaluation,
    )
    trace_events = events(stream=trace(folder=folder))
    return folder, [
        *problems,
        *differences(expected=evaluation.files, folder=folder),
        *disorder(order=evaluation.order, trace_events=trace_events),
        *work_problems(folder=folder, expected=evaluation.work),
        *peak_problems(expected=evaluation.peak_children, trace_events=trace_events),
        *handoff_problems(
            expected=evaluation.subagents,
            background=evaluation.background_subagents,
            folder=folder,
        ),
    ]


def author_once(
    *, evaluation: Eval, out: Path, args: argparse.Namespace, env: dict[str, str]
) -> tuple[list[Path], list[str]]:
    """Have the author write the eval's prompt once, then check it and play it.

    Return the run's folders and its problems, each labelled with its step.
    """
    folder = new_folder(parent=out)
    problems = session(
        args=args,
        skill="author",
        folder=folder,
        env=env,
        evaluation=evaluation,
    )
    if not problems and not (folder / PROMPT).is_file():
        problems = [f"the author wrote no {PROMPT}"]
    if problems:
        return [folder], [f"writing: {problem}" for problem in problems]
    if errors := checker_errors(folder=folder):
        return [folder], [f"checking: {error}" for error in errors]
    played, problems = play_once(
        source=folder, evaluation=evaluation, out=out, args=args, env=env
    )
    return [folder, played], [f"playing: {problem}" for problem in problems]


def run_once(
    *, evaluation: Eval, out: Path, args: argparse.Namespace, env: dict[str, str]
) -> RunResult:
    """Run the eval once and measure its duration from when the worker starts."""
    started = datetime.now(UTC)
    before = monotonic()
    if args.skill == "author":
        folders, problems = author_once(
            evaluation=evaluation, out=out, args=args, env=env
        )
    else:
        folder, problems = play_once(
            source=evaluation.folder, evaluation=evaluation, out=out, args=args, env=env
        )
        folders = [folder]
    return RunResult(
        started=started,
        duration=round(monotonic() - before),
        folders=folders,
        problems=problems,
    )


@cache
def version(*, harness: str) -> str:
    """Return the harness's version, as it reports it."""
    return subprocess.run(
        [harness, "--version"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def commit() -> str:
    """Return the commit that is checked out, and whether it has changes."""
    head = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    changes = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return f"{head}, with uncommitted changes" if changes else head


@cache
def records(*, checkout: Path) -> Path:
    """Return the folder of the records: .eval-results in the main checkout.

    The checkout is any worktree of the repository. Its common Git directory
    is the main checkout's .git, whatever worktree it is. The answer is kept,
    so that once the runner has found the folder, before the runs, writing
    the records after them asks Git nothing.
    """
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=checkout,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return Path(common).parent / ".eval-results"


def add_worktree() -> None:
    """Add the worktree of the branch eval-results, if there is none."""
    folder = records(checkout=REPOSITORY)
    if not folder.is_dir():
        subprocess.run(
            ["git", "worktree", "add", "--quiet", str(folder), "eval-results"],
            cwd=REPOSITORY,
            check=True,
        )


def display_path(*, path: Path) -> str:
    """Write an absolute log path, using ~ for the user's home."""
    absolute = path.resolve()
    if absolute.is_relative_to(Path.home()):
        return f"~/{absolute.relative_to(Path.home())}"
    return str(absolute)


def run_lines(*, number: int, result: RunResult, skill: str) -> list[str]:
    """Write one numbered run result with its timing and logs."""
    marker = f"{number}. "
    indent = " " * len(marker)
    started = f"{result.started:%Y-%m-%d %H:%M:%S} UTC"
    lines = [
        marker + ("; ".join(result.problems) or "passed"),
        f"{indent}- started {started}, {result.duration} s",
    ]
    labels = ("write", "play") if skill == "author" else ("play",)
    for label, folder in zip(labels, result.folders, strict=False):
        path = display_path(path=trace(folder=folder))
        lines.append(f"{indent}- {label}: `{path}`")
        lines.extend(
            f"{indent}  - subagent: `{display_path(path=log)}`"
            for log in child_logs(folder=folder)
        )
    return lines


def record(
    *,
    args: argparse.Namespace,
    checkout: str,
    evaluation: Eval,
    run_results: list[RunResult],
    when: datetime,
) -> Path:
    """Write the eval's record, and return its path.

    The run results are those of the eval's runs, in order, and the prompt of
    each is copied beside the record, with the other prompt files that its
    author wrote in a folder of their own.
    """
    path = (
        records(checkout=REPOSITORY)
        / evaluation.folder.name
        / f"{args.skill}-{args.harness}.md"
    )
    passed = sum(not run_result.problems for run_result in run_results)
    lines = [
        f"# {evaluation.folder.name}: scena:{args.skill} on {args.harness}",
        "",
        f"- Date: {when:%Y-%m-%d %H:%M} UTC",
        f"- Commit: {checkout}",
        f"- Harness: {version(harness=args.harness)}",
        f"- Model: {args.model}",
        f"- Effort: {args.effort}",
        f"- Turn timeout: {evaluation.turn_timeout} seconds",
        f"- Passed: {passed} of {len(run_results)}",
        "",
        "## Runs",
        "",
    ]
    path.parent.mkdir(exist_ok=True)
    for copy in path.parent.glob(f"{path.stem}-*"):
        if copy.is_dir():
            shutil.rmtree(copy)
        else:
            copy.unlink()
    for number, run_result in enumerate(run_results, start=1):
        lines.extend(run_lines(number=number, result=run_result, skill=args.skill))
        prompt = run_result.folders[0] / PROMPT
        if args.skill == "author" and prompt.is_file():
            shutil.copy(prompt, path.parent / f"{path.stem}-{number}{SUFFIX}")
            others = path.parent / f"{path.stem}-{number}"
            copy_prompts(source=prompt.parent, folder=others)
            (others / PROMPT).unlink()
            if not any(others.iterdir()):
                others.rmdir()
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def selected(*, args: argparse.Namespace, named: bool) -> list[Eval]:
    """Return the evals to run for the chosen skill.

    Raise ValueError if a folder is not an eval, if two evals have the same
    name, or if an eval named for scena:author has no description.
    """
    evals = [load(folder=folder, harness=args.harness) for folder in args.evals]
    if len({evaluation.folder.name for evaluation in evals}) < len(evals):
        raise ValueError("two of the evals have the same name")
    if args.skill == "play":
        return evals
    undescribed = [
        evaluation.folder.name for evaluation in evals if evaluation.description is None
    ]
    if named and undescribed:
        raise ValueError(f"no description of the prompt in {', '.join(undescribed)}")
    return [evaluation for evaluation in evals if evaluation.description is not None]


def parse_args() -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--harness", choices=["claude", "codex"], required=True)
    parser.add_argument("--skill", choices=["play", "author"], required=True)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--model", help="default: sonnet or gpt-6.1-terra")
    parser.add_argument("--effort", default="low")
    parser.add_argument(
        "--out",
        type=Path,
        help="default: $XDG_CACHE_HOME/scena-evals or ~/.cache/scena-evals",
    )
    parser.add_argument(
        "evals", type=Path, nargs="*", help="default: every eval of the skill"
    )
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    args.model = args.model or MODELS[args.harness]
    if args.out is None:
        cache_home = os.environ.get("XDG_CACHE_HOME")
        args.out = (
            Path(cache_home) if cache_home else Path.home() / ".cache"
        ) / "scena-evals"
    named = bool(args.evals)
    args.evals = [path.resolve() for path in args.evals] or sorted(
        path.parent for path in EVALS.glob(f"*/{PROMPT}")
    )
    try:
        args.evals = selected(args=args, named=named)
    except ValueError as error:
        parser.error(str(error))
    return args


def main() -> None:
    """Run each eval the given number of times, and record the results."""
    args = parse_args()
    limit_file_size()
    checkout = commit()
    add_worktree()
    run_results = {evaluation.folder.name: [] for evaluation in args.evals}
    # Termination is handled as an interrupt is, so that the harness's
    # environment is removed.
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    pool = ThreadPoolExecutor(max_workers=args.jobs)
    with harness_env(args=args) as env:
        try:
            runs = [
                (
                    evaluation.folder.name,
                    pool.submit(
                        run_once,
                        evaluation=evaluation,
                        out=args.out,
                        args=args,
                        env=env,
                    ),
                )
                for evaluation in args.evals
                for _ in range(args.runs)
            ]
            for name, run in runs:
                result = run.result()
                verdict = "FAIL" if result.problems else "PASS"
                print(
                    " ".join([verdict, name, *map(str, result.folders)]),
                    *result.problems,
                    sep="\n  ",
                )
                run_results[name].append(result)
        finally:
            # The runs that have not started are dropped, no new session
            # starts, and those under way end before the environment is
            # removed.
            STOPPED.set()
            pool.shutdown(cancel_futures=True)
    when = datetime.now(UTC)
    records = [
        record(
            args=args,
            checkout=checkout,
            evaluation=evaluation,
            run_results=run_results[evaluation.folder.name],
            when=when,
        )
        for evaluation in args.evals
    ]
    print("Recorded in", *records, sep="\n  ")


if __name__ == "__main__":
    main()
