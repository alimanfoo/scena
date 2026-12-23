"""Run evals of the scena plugin's skills under Claude Code or Codex.

    uv run evals/run.py --harness claude --skill play [--runs N] [--jobs N]
        [--model M] [--effort E] [--out DIR] [EVAL...]
    uv run evals/run.py --harness claude --skill check evals/check-invalid-prompt

    uv run evals/run.py --show LOG
    uv run evals/run.py --report

Each eval is a folder that holds `prompt.scena.xml`, a prompt, and
`eval.toml`, which states the eval's `purpose` and, in `[expect]`, as
`files` or the table `[expect.files]`, the lines that each file should
hold after the prompt is played. A file that does not exist holds no
lines. `eval.toml` may also give:

- `description`, a description of the prompt, as a user would give it to
  `scena:author`.
- `replies`, the later user turns that the runner sends in order.

`[expect]` may also give:

- `diagnostic`, the expected checker diagnostic with a relative file path.
  An eval with a diagnostic applies only to `scena:check`. The agent must
  say the diagnostic, with its path spelled any way.
- `order`, an order of events. An order is a list of items, each either
  a line that the agent says in its own messages, as `{ say = "heron" }`,
  or a word in the arguments of one of its tool calls, as
  `{ call = "one" }`, or a launch request or completion of a direct child, as
  `{ child = "launch" }` or `{ child = "end" }`.
- `subagents`, the number of confirmed launches by the session that
  played or checked the prompt and its subagents at every depth.
- `background_subagents`, the number of these children that start in
  background mode under Claude Code. It is not checked under Codex.
- `peak_children`, the most direct children that may be active at once,
  measured from confirmed starts to completions.
- `work`, a table that supplies the work.py fixture. Its `items` are the
  items that the fixture's local commands should complete before the
  join that the fixture records, and its optional `peak` is the most
  local commands that may be active at once.

An eval of `scena:play` plays the eval's prompt. An eval of `scena:author`
has the author write a prompt from the eval's description, checks that
the checker finds no error in it, then plays it. An eval of `scena:check`
checks the eval's prompt and requires its bytes to be unchanged. In each
case the eval's run passes if each of these holds, of those that the
eval states:

- no step of the run failed, as described below;
- the files then hold the expected lines;
- the session that played or checked the prompt has events that match the
  items of the order, each after the one before. Consecutive call items can match
  words in one call, but distinct matched calls cannot be in one
  response, since a harness can run those concurrently;
- the session that played or checked the prompt and its subagents account for
  `subagents` confirmed launches, with `background_subagents` in background
  mode under Claude Code;
- every direct child that started ended, and no more than
  `peak_children` were active at once;
- the local commands completed exactly the `work` items, with none still
  active, before the join, and no more than its `peak` were active at
  once.

The runner measures a launch with readable initial input when that input
names one of the prompt files copied into the run. For encrypted Codex v2
launches, the session log holds ciphertext in place of the initial input,
so the runner cannot match it to a copied prompt. It still
counts those launches and checks their `fork_turns`. The fresh-session
check applies to each confirmed launch, regardless of expected counts.

Codex's log records each item of a response apart, so under Codex the
check of tool calls in one response cannot fail. The events of a subagent
are not the session's, though Claude Code's output holds them. When no
eval is named, `scena:check` runs every check-only eval, `scena:play` runs
the other evals, and `scena:author` runs the play evals with a description.

Each session runs in a new folder with a random name, so that the agent
takes no hints from the name, and the harness's output is kept beside the
folder, under the same name, for inspection. The default output directory
is `$XDG_CACHE_HOME/scena-evals` or `~/.cache/scena-evals` when
`XDG_CACHE_HOME` is unset or empty. The runner leaves this directory in
place, and it can be deleted freely. A play or check run copies the
prompt files and the local text files they name at the same paths.
It can also receive the optional work.py fixture. An author's run has two
folders, side by side: the author's and the play's. The
skills, and the checker that the author runs, come from the plugin in this
working tree. Several runs are made at once, 8 by default. An eval's run
fails if the harness exits with an error status, if its output names no session
to resume when there is a reply, or if a turn of a session, or the
checker, exceeds its time limit. Each turn has 360 seconds, and the checker
has 180 seconds. A turn that exceeds its limit is stopped, with every process
that descends from its
harness, and the runner reports its last recorded tool call. An order
failure names the first unmatched item and the preceding match, or the
two tool calls matched in one response. No process the runner starts
may write a file larger than 64 MiB, so a runaway command cannot fill
the disk. Claude Code
does not update itself during the evals, since its new version would pass
that limit.

By default the agent runs at low reasoning effort, with the model `sonnet`
under Claude Code, and `gpt-6.1-terra` under Codex. The check and author
skills may use Bash under Claude Code. Under Codex their sandbox allows
network access and writes to uv's cache.

Under Codex, the plugin is installed in a temporary Codex home, from a
marketplace named `scena` that the runner writes there, since Codex
installs a plugin only from a marketplace. The marketplace holds a copy
of the plugin in this working tree. The home holds a copy of
the user's `auth.json`, and a configuration that sets the model, the
reasoning effort and the sandbox, and is deleted after the evals. Codex's
output omits some tool calls, so each session's log, from the home, is
copied beside its folder, and events are read from the log. So is the log
of each subagent that the session launched, directly or not, with the
subagent's thread in its name.
When the runner is interrupted or terminated, it starts no more runs or
turns. It waits for turns already under way, records the evals whose runs
all finished, deletes the Codex home and exits nonzero.

When a Claude Code or Codex turn reports a usage quota rejection, the
runner starts no more runs and lets those under way finish. It reports
the rejection and the reset time when supplied, and exits nonzero. An
eval with a quota-blocked or unfinished run gets no new record. After
the reset, use `--report` to find missing records and rerun those evals.

The runner prints each run's result as it finishes, with counts of
finished, passed and failed runs. It records an eval as soon as all its
runs finish, in `.eval-results/`, a worktree of the `eval-results` branch that
it adds if there is none. That folder is in the repository's main checkout,
even when the runner runs from another of its worktrees, so that every
worktree's records reach the one branch. The record is
`<eval>/<skill>-<harness>.md`, in place of the last, so that an eval can be
run, and its result recorded, apart from the others. The runner does not
commit the records. A record gives the commit that was checked out when the
runs began, and whether the working tree had changes that were not
committed. It names the exact model that the session logs give, since the
model that a name such as `sonnet` means can change. It lists each run with
its problems, numbered in scheduling order. Each entry gives the run's start
time in UTC, its duration in whole seconds and the paths of its session logs,
with Codex subagent logs listed after their session's log. An author's sessions
are labelled `write` and `play`. For an eval of `scena:author`, the prompt that
the author wrote in run n, if any, is copied beside the record, as
`<eval>/author-<harness>-<n>.scena.xml`, and each other prompt or referenced
text file that the author wrote into the folder
`<eval>/author-<harness>-<n>/`, at the same path, in place of those of the
last run.

`--show LOG` prints agent messages, tool inputs and shortened results
from a Claude Code stream or a Codex session log. It also reads Codex CLI
output when the session log is unavailable. Claude Code's embedded subagent
activity and Codex's child logs and reports carry subagent labels. Open a
Codex subagent's own log to read its tool activity.

`--report` summarizes the records for HEAD of this checkout, across the
whole suite for all applicable skills and harnesses. It lists failed runs and their
recorded reasons. A missing, unreadable or mismatched record, or one made
with uncommitted changes, makes the report incomplete and the exit status
nonzero. A complete report exits zero even when it lists failed runs.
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
import tomllib
from collections import Counter, defaultdict
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cache
from itertools import product
from pathlib import Path
from queue import SimpleQueue
from threading import Event as ThreadEvent
from time import monotonic
from typing import ClassVar

from session_log import (
    SessionEvent,
    SubagentLaunch,
    iter_json_entries,
    read_quota_rejection,
    read_session_log,
    read_session_logs,
    read_session_models,
    show_session_log,
)

from scena_lang import check

REPOSITORY = Path(__file__).resolve().parent.parent
CHECKER = ("uv", "run", "--quiet", "--project", str(REPOSITORY), "scena-lang", "check")
EVALS = REPOSITORY / "evals"
SUFFIX = ".scena.xml"
PROMPT = f"prompt{SUFFIX}"
TOML = "eval.toml"
MODELS = {"claude": "sonnet", "codex": "gpt-6.1-terra"}
# The tools that each skill uses under Claude Code.
TOOLS = {
    "play": "Read Write Edit Skill Agent",
    "author": "Read Write Edit Skill Bash",
    "check": "Read Skill Bash",
}
TURN_TIMEOUT = 360
CHECKER_TIMEOUT = 180
# The largest file that a process the runner starts may write, far beyond any
# that a session needs.
FILE_SIZE = 2**26
interrupted_by: int | None = None
QUOTA_REACHED = ThreadEvent()
UNCOMMITTED = ", with uncommitted changes"


@dataclass(frozen=True)
class Eval:
    """An eval's prompt folder, inputs and expected results."""

    folder: Path
    files: dict[str, list[str]]
    order: list[dict[str, str]]
    subagents: int | None
    background_subagents: int | None
    peak_children: int | None
    work: dict | None
    replies: list[str]
    description: str | None
    diagnostic: str | None


@dataclass(frozen=True)
class EvalRunResult:
    """One run's timing, session folders by role and problems."""

    started: datetime
    duration: int
    sessions: dict[str, Path]
    problems: list[str]


class RunCancelledError(Exception):
    """A run could not start or continue because the runner was stopping."""


class QuotaRejectedError(Exception):
    """A harness rejected a turn because its usage quota was exhausted."""


def build_claude_command(
    *, model: str, effort: str, skill: str, arguments: str
) -> list[str]:
    """Return the command that runs a skill under Claude Code."""
    return [
        "claude",
        "-p",
        f"/scena:{skill} {arguments}",
        *build_claude_options(model=model, effort=effort, skill=skill),
    ]


def build_claude_options(*, model: str, effort: str, skill: str) -> list[str]:
    """Return the options of a turn of a session of a skill under Claude Code."""
    return [
        "--model",
        model,
        "--effort",
        effort,
        "--plugin-dir",
        str(REPOSITORY),
        "--permission-mode",
        "acceptEdits",
        "--allowedTools",
        TOOLS[skill],
        "--output-format",
        "stream-json",
        "--verbose",
    ]


@cache
def find_uv_cache() -> str:
    """Return the path of uv's cache."""
    return subprocess.run(
        ["uv", "cache", "dir"], capture_output=True, text=True, check=True
    ).stdout.strip()


def build_codex_config(*, model: str, effort: str, skill: str) -> str:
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
    if skill in ("author", "check"):
        # uvx fetches the package's dependencies and writes to uv's cache.
        settings += [
            "[sandbox_workspace_write]",
            "network_access = true",
            f"writable_roots = [{json.dumps(find_uv_cache())}]",
        ]
    return "".join(f"{setting}\n" for setting in settings)


def build_codex_command(*, skill: str, arguments: str) -> list[str]:
    """Return the command that runs a skill under Codex."""
    return [
        "codex",
        "exec",
        "--json",
        "--skip-git-repo-check",
        f"$scena:{skill} {arguments}",
    ]


def build_harness_command(
    *, args: argparse.Namespace, skill: str, arguments: str
) -> list[str]:
    """Return the command that runs a skill under the chosen harness."""
    if args.harness == "claude":
        return build_claude_command(
            model=args.model, effort=args.effort, skill=skill, arguments=arguments
        )
    return build_codex_command(skill=skill, arguments=arguments)


def build_resume_command(
    *, args: argparse.Namespace, identity: str, reply: str
) -> list[str]:
    """Return the command that resumes a session of scena:play with a reply.

    The identity is the session's, under Claude Code, or its thread's, under
    Codex.
    """
    if args.harness == "claude":
        options = build_claude_options(
            model=args.model, effort=args.effort, skill="play"
        )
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


def read_session_id(*, output: Path) -> str | None:
    """Return the identity of the session whose output a file holds, if it names one.

    Claude Code's output names the session, and Codex's names its thread.
    """
    for event in iter_json_entries(stream=output):
        if event.get("type") == "thread.started":
            return event["thread_id"]
        if "session_id" in event:
            return event["session_id"]
    return None


@contextmanager
def install_codex_plugin(*, config: str) -> Generator[dict[str, str]]:
    """Yield an environment whose Codex home has the working tree's plugin installed.

    The home's configuration holds the given TOML, to which installing the
    plugin adds.
    """
    user_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    with tempfile.TemporaryDirectory() as home:
        shutil.copy(user_home / "auth.json", home)
        (Path(home) / "config.toml").write_text(config, encoding="utf-8")
        marketplace = Path(home) / "marketplace"
        for relative in (
            ".claude-plugin/plugin.json",
            "docs/spec.md",
            "pyproject.toml",
            "README.md",
            "LICENSE",
        ):
            destination = marketplace / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPOSITORY / relative, destination)
        for relative in ("skills", "src"):
            shutil.copytree(
                REPOSITORY / relative,
                marketplace / relative,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        manifest = {"name": "scena", "plugins": [{"name": "scena", "source": "./"}]}
        (marketplace / ".claude-plugin/marketplace.json").write_text(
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
def prepare_harness_environment(
    *, args: argparse.Namespace
) -> Generator[dict[str, str]]:
    """Yield the environment in which the chosen harness runs the chosen skill."""
    if args.harness == "codex":
        config = build_codex_config(
            model=args.model, effort=args.effort, skill=args.skill
        )
        with install_codex_plugin(config=config) as env:
            yield env
    else:
        yield {**os.environ, "DISABLE_AUTOUPDATER": "1"}


def compare_output_files(*, expected: dict[str, list[str]], folder: Path) -> list[str]:
    """Return how the files in a folder differ from the expected lines."""
    problems = []
    for name, lines in expected.items():
        path = folder / name
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if (found := text.splitlines()) != lines:
            problems.append(f"{name} holds {found}, not {lines}")
    return problems


def check_subagent_launches(
    *, launches: list[SubagentLaunch], expected: int | None, background: int | None
) -> list[str]:
    """Check launch modes and any expected counts across all depths."""
    confirmed = [launch for launch in launches if launch.child is not None]
    problems = [
        f"subagent launch {launch.child}: {launch.mode_problem}"
        for launch in confirmed
        if launch.mode_problem
    ]
    if expected is not None and len(confirmed) != expected:
        problems.append(
            f"subagent launch count across all sessions was {len(confirmed)}, "
            f"expected {expected}"
        )
    background_count = sum(launch.is_background for launch in confirmed)
    if background is not None and background_count != background:
        problems.append(
            f"background subagent count was {background_count}, not {background}"
        )
    return problems


def does_event_match(*, item: dict[str, str], event: SessionEvent) -> bool:
    """Return whether an event matches an item of an eval's order."""
    if "call" not in item:
        return item.get(event.kind) == event.text
    pattern = rf"\b{re.escape(item['call'])}\b"
    return event.kind == "call" and re.search(pattern, event.text) is not None


def check_local_work(*, folder: Path, expected: dict | None) -> list[str]:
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


def check_peak_children(
    *, expected: int | None, launches: list[SubagentLaunch]
) -> list[str]:
    """Check how many direct children were active at once."""
    if expected is None:
        return []
    direct = [
        (child, launch)
        for launch in launches
        if launch.caller is None and (child := launch.child) is not None
    ]
    starts_missing = sorted(child for child, launch in direct if launch.started is None)
    if starts_missing:
        return [f"children with no recorded start time: {', '.join(starts_missing)}"]
    ends_missing = sorted(child for child, launch in direct if launch.ended is None)
    if ends_missing:
        return [f"children with no recorded completion: {', '.join(ends_missing)}"]

    timeline = [
        (position, is_completion)
        for _, launch in direct
        for position, is_completion in ((launch.started, False), (launch.ended, True))
        if position is not None
    ]
    active = peak = 0
    for _, is_completion in sorted(timeline):
        active += -1 if is_completion else 1
        peak = max(peak, active)
    if peak > expected:
        return [f"peak active children was {peak}, more than {expected}"]
    return []


def match_order_events(
    *, order: list[dict[str, str]], session_events: list[SessionEvent]
) -> Generator[tuple[dict[str, str], SessionEvent | None, bool]]:
    """Yield each item with its first match and whether it reused a call."""
    remaining = iter(session_events)
    event = None
    for item in order:
        has_reused_call = (
            event is not None
            and event.kind == "call"
            and does_event_match(item=item, event=event)
        )
        if not has_reused_call:
            event = next(
                (
                    event
                    for event in remaining
                    if does_event_match(item=item, event=event)
                ),
                None,
            )
        yield item, event, has_reused_call


def check_event_order(
    *, order: list[dict[str, str]], session_events: list[SessionEvent]
) -> list[str]:
    """Return a problem if the session's events do not match the order.

    Each item matches the first event after the preceding match, or, for
    consecutive call items, a word in the same call. Distinct matched
    tool calls may not be in one response.
    """
    calls: dict[str, str] = {}
    previous = "the start of the session"
    batched = None
    for item, event, has_reused_call in match_order_events(
        order=order, session_events=session_events
    ):
        kind, text = next(iter(item.items()))
        expected = f"{kind} {text!r}"
        if event is None:
            return [f"no event matched {expected} after {previous}"]
        previous = expected
        if event.kind == "call" and not has_reused_call:
            if (first := calls.get(event.response)) is not None and batched is None:
                batched = f"{first} and {expected} are in one response"
            calls.setdefault(event.response, expected)
        if event.kind == "call" and event.tool:
            previous = f"{expected} ({event.tool})"
    return [batched] if batched else []


def run_prompt_checker(*, folder: Path) -> list[str]:
    """Return the errors that the checker reports in the prompt in a folder."""
    try:
        result = subprocess.run(
            [*CHECKER, PROMPT],
            cwd=folder,
            capture_output=True,
            text=True,
            timeout=CHECKER_TIMEOUT,
            check=False,
            start_new_session=True,
        )
    except subprocess.TimeoutExpired:
        return [f"the checker did not end within {CHECKER_TIMEOUT} seconds"]
    if not result.returncode:
        return []
    output = (result.stdout + result.stderr).splitlines()
    return output or [f"the checker exited with status {result.returncode}"]


def read_expected_count(*, expected: dict, name: str, path: Path) -> int | None:
    """Read an optional nonnegative count from the eval expectations."""
    count = expected.get(name)
    if count is not None and (type(count) is not int or count < 0):
        raise ValueError(f"{path} must give {name} as a number of zero or more")
    return count


def read_expected_order(*, expected: dict, path: Path) -> list[dict[str, str]]:
    """Read the expected order of messages, calls and child events."""
    order = expected.get("order", [])
    if not all(
        isinstance(item, dict)
        and len(item) == 1
        and (
            next(iter(item)) in ("say", "call")
            or item.get("child") in ("launch", "end")
        )
        and isinstance(next(iter(item.values())), str)
        for item in order
    ):
        raise ValueError(
            f"{path} must give each item of the order as say, call or child"
        )
    return order


def load_eval(*, folder: Path) -> Eval:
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
    order = read_expected_order(expected=expected, path=path)
    diagnostic = expected.get("diagnostic")
    if diagnostic is not None and not isinstance(diagnostic, str):
        raise ValueError(f"{path} must give its diagnostic as a string")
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
        folder=folder,
        files=files,
        order=order,
        subagents=read_expected_count(expected=expected, name="subagents", path=path),
        background_subagents=read_expected_count(
            expected=expected, name="background_subagents", path=path
        ),
        peak_children=read_expected_count(
            expected=expected, name="peak_children", path=path
        ),
        replies=replies,
        description=description,
        diagnostic=diagnostic,
    )


def retain_codex_session_logs(*, folder: Path, env: dict[str, str]) -> None:
    """Copy Codex's session log for the session in a folder beside the folder.

    Codex's output names the session's thread, and its log, under the Codex
    home, is named after the thread. A session that wrote no log is skipped.
    The log of each subagent that the session launched, directly or not,
    names the session's thread in its first entry, and is copied beside the
    folder too, with the subagent's thread in its name.
    """
    thread = read_session_id(output=folder.with_suffix(".jsonl"))
    if not thread:
        return
    for log in iter_codex_session_logs(env=env):
        if log.name.endswith(f"{thread}.jsonl"):
            shutil.copy(log, folder.with_suffix(".log.jsonl"))
            continue
        meta = next(iter_json_entries(stream=log), {}).get("payload", {})
        if (
            isinstance(meta, dict)
            and meta.get("session_id") == thread
            and meta.get("id")
        ):
            shutil.copy(log, folder.parent / f"{folder.name}.{meta['id']}.log.jsonl")


def iter_codex_session_logs(*, env: dict[str, str]) -> Generator[Path]:
    """Find the session logs in the runner's Codex home."""
    yield from Path(env["CODEX_HOME"]).glob("sessions/**/rollout-*.jsonl")


def find_session_log(*, folder: Path) -> Path:
    """Return the file that records the events of the session in a folder.

    Prefer the retained Codex session log when available. The Claude Code
    stream and the Codex CLI fallback are kept at the output path.
    """
    log = folder.with_suffix(".log.jsonl")
    return log if log.exists() else folder.with_suffix(".jsonl")


def find_subagent_session_logs(*, folder: Path) -> list[Path]:
    """Return the retained Codex subagent logs for a session's folder."""
    return sorted(folder.parent.glob(f"{folder.name}.*.log.jsonl"))


def find_codex_log_offset(
    *, env: dict[str, str], thread: str | None, harness: str
) -> int:
    """Find where a resumed turn will start appending to its Codex log."""
    if harness != "codex" or thread is None:
        return 0
    for log in iter_codex_session_logs(env=env):
        if log.name.endswith(f"{thread}.jsonl"):
            return log.stat().st_size
    return 0


def describe_turn_timeout(*, timeout: int, stream: Path, offset: int) -> str:
    """Describe the timeout and the timed-out turn's last tool call."""
    problem = f"the turn did not end within {timeout} seconds"
    log = read_session_log(stream=stream, offset=offset, should_include_codex_cli=True)
    for event in reversed(log.events):
        if event.kind == "call" and event.subagent is None:
            return f"{problem}; last call: {event.tool}"
    return f"{problem}; no tool call recorded"


def check_quota(*, output: Path, offset: int, harness: str) -> None:
    """Stop a run as soon as its harness rejects a turn for its usage quota."""
    if rejection := read_quota_rejection(stream=output, offset=offset, harness=harness):
        QUOTA_REACHED.set()
        raise QuotaRejectedError(f"{rejection} ({output})")


def run_session(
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

    has_work_fixture = (folder / "work.py").exists()

    log_offset = output_offset = 0

    def run_turn(*, command: list[str], thread: str | None = None) -> list[str]:
        nonlocal log_offset, output_offset
        output_offset = output.stat().st_size
        log_offset = find_codex_log_offset(env=env, thread=thread, harness=args.harness)
        if args.harness == "claude" and has_work_fixture:
            options = command.index("--allowedTools") + 1
            command[options] += " Bash(./work.py:*)"
        problems = run_session_turn(
            command=command, folder=folder, env=env, timeout=TURN_TIMEOUT
        )
        check_quota(output=output, offset=output_offset, harness=args.harness)
        return problems

    try:
        try:
            arguments = (
                f"{PROMPT} {evaluation.description}" if skill == "author" else PROMPT
            )
            problems = run_turn(
                command=build_harness_command(
                    args=args, skill=skill, arguments=arguments
                )
            )
            replies = evaluation.replies if skill == "play" else []
            for reply in replies:
                if problems:
                    break
                found = read_session_id(output=output)
                if found is None:
                    problems = ["the harness's output names no session to resume"]
                    break
                problems = run_turn(
                    command=build_resume_command(
                        args=args, identity=found, reply=reply
                    ),
                    thread=found,
                )
            return problems
        finally:
            if args.harness == "codex":
                retain_codex_session_logs(folder=folder, env=env)
    except subprocess.TimeoutExpired:
        stream = find_session_log(folder=folder)
        return [
            describe_turn_timeout(
                timeout=TURN_TIMEOUT,
                stream=stream,
                offset=output_offset if stream == output else log_offset,
            )
        ]


def run_session_turn(
    *, command: list[str], folder: Path, env: dict[str, str], timeout: int
) -> list[str]:
    """Run a turn of a harness session in a folder, and return its problems.

    Append the harness's output beside the folder. Raise TimeoutExpired
    after killing a turn that exceeds its limit.
    """
    if interrupted_by is not None:
        raise RunCancelledError
    with (
        folder.with_suffix(".jsonl").open("a", encoding="utf-8") as output,
        subprocess.Popen(
            command,
            cwd=folder,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        ) as harness,
    ):
        try:
            status = harness.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            kill_process_tree(pid=harness.pid)
            raise
    return [f"the harness exited with status {status}"] if status else []


def kill_process_tree(*, pid: int) -> None:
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


def create_run_folder(*, parent: Path) -> Path:
    """Make a folder with a random name in the parent, and return it."""
    parent.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(dir=parent, prefix=""))


def create_text_input_folders(*, path: Path, source: Path, folder: Path) -> None:
    """Stage the folders a text reference passes through before a `..`."""
    for parent in (step.parent for step in path.parents if step.name == ".."):
        directory = Path(os.path.normpath(parent))
        if directory.is_relative_to(source):
            (folder / directory.relative_to(source)).mkdir(parents=True, exist_ok=True)


def copy_prompt_inputs(*, source: Path, folder: Path) -> list[Path]:
    """Copy prompts and their local context and rule files at the same paths.

    Return the copied paths of files whose names end in `.scena.xml`.
    """
    source = source.resolve()
    prompts = list(source.rglob(f"*{SUFFIX}"))
    inputs = {file.relative_to(source): file for file in prompts}
    for file in prompts:
        root, _ = check.parse_and_validate_prompt(source=file.read_bytes())
        if root is None:
            continue
        for _, text_file in check.iter_scoped_text_files(root=root, path=file):
            declared = Path(os.path.normpath(text_file))
            resolved = text_file.resolve()
            if (
                declared.is_relative_to(source)
                and resolved.is_relative_to(source)
                and text_file.is_file()
            ):
                inputs[declared.relative_to(source)] = resolved
                create_text_input_folders(path=text_file, source=source, folder=folder)
    for relative, file in inputs.items():
        target = folder / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(file, target)
    return [folder / file.relative_to(source) for file in prompts]


def has_reported_diagnostic(*, diagnostic: str, events: list[SessionEvent]) -> bool:
    """Return whether the agent said the diagnostic, with its path spelled any way."""
    _, _, line_and_message = diagnostic.partition(":")
    return any(
        event.kind == "say" and f":{line_and_message}" in event.text for event in events
    )


def check_or_play_prompt(
    *,
    source: Path,
    evaluation: Eval,
    out: Path,
    args: argparse.Namespace,
    env: dict[str, str],
) -> tuple[Path, list[str]]:
    """Play or check the prompt and return the run's folder and problems.

    The run uses the prompt inputs from the source folder.
    """
    diagnostic = evaluation.diagnostic
    skill = "check" if diagnostic is not None else "play"
    folder = create_run_folder(parent=out)
    prompts = copy_prompt_inputs(source=source, folder=folder)
    if evaluation.work is not None:
        shutil.copy(EVALS / "fixtures" / "work.py", folder)
    prompt = folder / PROMPT
    original = prompt.read_bytes() if skill == "check" else None

    problems = run_session(
        args=args,
        skill=skill,
        folder=folder,
        env=env,
        evaluation=evaluation,
    )
    if original is not None and (
        not prompt.is_file() or prompt.read_bytes() != original
    ):
        problems.append(f"{PROMPT} changed during the check")
    parent, *children = read_session_logs(
        stream=find_session_log(folder=folder),
        subagent_log_paths=find_subagent_session_logs(folder=folder),
        folder=folder,
        prompts=prompts,
    )
    session_events = [event for event in parent.events if event.subagent is None]
    if diagnostic is not None and not has_reported_diagnostic(
        diagnostic=diagnostic, events=session_events
    ):
        problems.append(f"the agent did not quote the checker diagnostic: {diagnostic}")
    return folder, [
        *problems,
        *compare_output_files(expected=evaluation.files, folder=folder),
        *check_event_order(order=evaluation.order, session_events=session_events),
        *check_local_work(folder=folder, expected=evaluation.work),
        *check_peak_children(
            expected=evaluation.peak_children, launches=list(parent.launches.values())
        ),
        *check_subagent_launches(
            launches=[
                launch
                for log in (parent, *children)
                for launch in log.launches.values()
            ],
            expected=evaluation.subagents,
            background=evaluation.background_subagents
            if args.harness == "claude"
            else None,
        ),
    ]


def write_and_play_prompt(
    *, evaluation: Eval, out: Path, args: argparse.Namespace, env: dict[str, str]
) -> tuple[dict[str, Path], list[str]]:
    """Have the author write the eval's prompt once, then check it and play it.

    Return the run's folders and its problems, each labelled with its step.
    """
    folder = create_run_folder(parent=out)
    sessions = {"write": folder}
    problems = run_session(
        args=args,
        skill="author",
        folder=folder,
        env=env,
        evaluation=evaluation,
    )
    if not problems and not (folder / PROMPT).is_file():
        problems = [f"the author wrote no {PROMPT}"]
    if problems:
        return sessions, [f"writing: {problem}" for problem in problems]
    if errors := run_prompt_checker(folder=folder):
        return sessions, [f"checking: {error}" for error in errors]
    played, problems = check_or_play_prompt(
        source=folder, evaluation=evaluation, out=out, args=args, env=env
    )
    sessions["play"] = played
    return sessions, [f"playing: {problem}" for problem in problems]


def run_eval_once(
    *, evaluation: Eval, out: Path, args: argparse.Namespace, env: dict[str, str]
) -> EvalRunResult:
    """Run the eval once and measure its duration from when the worker starts."""
    started = datetime.now(UTC)
    before = monotonic()
    if args.skill == "author":
        sessions, problems = write_and_play_prompt(
            evaluation=evaluation, out=out, args=args, env=env
        )
    else:
        folder, problems = check_or_play_prompt(
            source=evaluation.folder,
            evaluation=evaluation,
            out=out,
            args=args,
            env=env,
        )
        sessions = {args.skill: folder}
    return EvalRunResult(
        started=started,
        duration=round(monotonic() - before),
        sessions=sessions,
        problems=problems,
    )


@cache
def read_harness_version(*, harness: str) -> str:
    """Return the harness's version, as it reports it."""
    return subprocess.run(
        [harness, "--version"],
        capture_output=True,
        text=True,
        check=True,
        start_new_session=True,
    ).stdout.strip()


def read_head_commit() -> str:
    """Return the full commit ID of this checkout's HEAD."""
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def describe_checkout() -> str:
    """Return the commit that is checked out, and whether it has changes."""
    head = read_head_commit()
    changes = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return head + UNCOMMITTED if changes else head


@cache
def find_eval_records(*, checkout: Path) -> Path:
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


def add_eval_results_worktree() -> None:
    """Add the worktree of the branch eval-results, if there is none."""
    folder = find_eval_records(checkout=REPOSITORY)
    if not folder.is_dir():
        subprocess.run(
            ["git", "worktree", "add", "--quiet", str(folder), "eval-results"],
            cwd=REPOSITORY,
            check=True,
        )


def format_log_path(*, path: Path) -> str:
    """Write an absolute log path on one line, using ~ for the user's home."""
    absolute = path.resolve()
    displayed = str(absolute)
    if absolute.is_relative_to(Path.home()):
        displayed = f"~/{absolute.relative_to(Path.home())}"
    return displayed.replace("\\", r"\\").replace("\r", r"\r").replace("\n", r"\n")


@dataclass(frozen=True)
class RecordedRun:
    """One run's outcome and supporting lines as recorded in Markdown."""

    reason: str | None
    details: list[str]

    TIMING: ClassVar[str] = "- started "

    @classmethod
    def from_result(cls, *, result: EvalRunResult) -> "RecordedRun":
        """Capture the result and the logs that exist when it is recorded."""
        started = f"{result.started:%Y-%m-%d %H:%M:%S} UTC"
        details = [f"{cls.TIMING}{started}, {result.duration} s"]
        for label, folder in result.sessions.items():
            path = format_log_path(path=find_session_log(folder=folder))
            details.append(f"- {label}: `{path}`")
            details.extend(
                f"  - subagent: `{format_log_path(path=log)}`"
                for log in find_subagent_session_logs(folder=folder)
            )
        reason = "; ".join(
            " ".join(problem.splitlines()) for problem in result.problems
        )
        return cls(reason=reason or None, details=details)

    @staticmethod
    def format_marker(*, number: int) -> str:
        """Return the Markdown list marker for this run number."""
        return f"{number}. "

    def format_lines(self, *, number: int) -> list[str]:
        """Format the numbered outcome and indent its supporting lines."""
        marker = self.format_marker(number=number)
        indent = " " * len(marker)
        outcome = self.reason if self.reason is not None else "passed"
        return [
            marker + outcome,
            *(indent + line for line in self.details),
        ]

    @classmethod
    def read(cls, *, number: int, block: str) -> "RecordedRun":
        """Read one numbered run from its Markdown block."""
        marker = cls.format_marker(number=number)
        indent = " " * len(marker)
        first, *rest = block.split("\n")
        outcome = first.removeprefix(marker)
        if (
            not first.startswith(marker)
            or not outcome.strip()
            or not rest
            or not rest[0].startswith(indent + cls.TIMING)
            or any(not line.startswith(indent) for line in rest)
        ):
            raise ValueError(f"invalid run entry {number}")
        continuation = [line.removeprefix(indent) for line in rest]
        return cls(
            reason=None if outcome == "passed" else outcome, details=continuation
        )


@dataclass(frozen=True)
class EvalRecord:
    """The Markdown record of an eval for one skill, harness and checkout."""

    title: str
    checkout: str
    metadata: dict[str, str]
    runs: list[RecordedRun]

    # Headings and metadata keys that the reader uses.
    COMMIT: ClassVar[str] = "Commit"
    PASSED: ClassVar[str] = "Passed"
    RUNS: ClassVar[str] = "\n\n## Runs\n\n"

    @property
    def passed_count(self) -> int:
        """The number of runs without a failure reason."""
        return sum(run.reason is None for run in self.runs)

    @property
    def tally(self) -> str:
        """The Markdown summary of the runs."""
        return f"{self.passed_count} of {len(self.runs)}"

    def write(self, *, path: Path) -> None:
        """Write the metadata and numbered runs to a Markdown file."""
        metadata = {
            **self.metadata,
            self.COMMIT: self.checkout,
            self.PASSED: self.tally,
        }
        heading = "\n".join(
            [
                f"# {self.title}",
                "",
                *(f"- {key}: {value}" for key, value in metadata.items()),
            ]
        )
        runs = "\n".join(
            line
            for number, run in enumerate(self.runs, start=1)
            for line in run.format_lines(number=number)
        )
        path.write_text(heading + self.RUNS + runs + "\n", encoding="utf-8")

    @classmethod
    def read(cls, *, path: Path) -> "EvalRecord":
        """Read one Markdown record, checking its tally against the run entries."""
        heading, runs = path.read_text(encoding="utf-8").split(cls.RUNS, 1)
        title, _, *fields = heading.split("\n")
        metadata = dict(field.removeprefix("- ").split(": ", 1) for field in fields)
        tally = metadata.pop(cls.PASSED, None)
        record = cls(
            title=title.removeprefix("# "),
            checkout=metadata.pop(cls.COMMIT, ""),
            metadata=metadata,
            runs=[
                RecordedRun.read(number=number, block=block)
                for number, block in enumerate(
                    re.split(r"\n(?=\d+\. )", runs.removesuffix("\n")), start=1
                )
            ],
        )
        if not title.startswith("# ") or not record.checkout or tally != record.tally:
            raise ValueError("missing title or commit, or inconsistent run tally")
        return record


def find_eval_record_path(*, name: str, skill: str, harness: str) -> Path:
    """Find the record file for one eval, skill and harness."""
    return find_eval_records(checkout=REPOSITORY) / name / f"{skill}-{harness}.md"


def format_eval_record_title(*, name: str, skill: str, harness: str) -> str:
    """Name the eval, skill and harness in the Markdown record."""
    return f"{name}: scena:{skill} on {harness}"


def describe_models(*, run_results: list[EvalRunResult], requested: str) -> str:
    """Name the exact models that the runs' logs give, or else the one requested."""
    models = {
        model
        for result in run_results
        for folder in result.sessions.values()
        for model in read_session_models(stream=find_session_log(folder=folder))
    }
    return ", ".join(sorted(models)) or requested


def write_eval_record(
    *,
    args: argparse.Namespace,
    checkout: str,
    evaluation: Eval,
    run_results: list[EvalRunResult],
    when: datetime,
) -> Path:
    """Write the eval's record, and return its path.

    The run results are those of the eval's runs, in order, and the prompt of
    each is copied beside the record, with the other prompt files that its
    author wrote in a folder of their own.
    """
    path = find_eval_record_path(
        name=evaluation.folder.name, skill=args.skill, harness=args.harness
    )
    result = EvalRecord(
        title=format_eval_record_title(
            name=evaluation.folder.name, skill=args.skill, harness=args.harness
        ),
        checkout=checkout,
        metadata={
            "Date": f"{when:%Y-%m-%d %H:%M} UTC",
            "Harness": read_harness_version(harness=args.harness),
            "Model": describe_models(run_results=run_results, requested=args.model),
            "Effort": args.effort,
            "Turn timeout": f"{TURN_TIMEOUT} seconds",
        },
        runs=[RecordedRun.from_result(result=run_result) for run_result in run_results],
    )
    path.parent.mkdir(exist_ok=True)
    for copy in path.parent.glob(f"{path.stem}-*"):
        if copy.is_dir():
            shutil.rmtree(copy)
        else:
            copy.unlink()
    for number, run_result in enumerate(run_results, start=1):
        if (writer := run_result.sessions.get("write")) and (
            prompt := writer / PROMPT
        ).is_file():
            shutil.copy(prompt, path.parent / f"{path.stem}-{number}{SUFFIX}")
            others = path.parent / f"{path.stem}-{number}"
            copy_prompt_inputs(source=writer, folder=others)
            (others / PROMPT).unlink()
            if not any(others.iterdir()):
                others.rmdir()
    result.write(path=path)
    return path


def find_eval_folders() -> list[Path]:
    """Find all eval folders in the working tree."""
    return sorted(path.parent for path in EVALS.glob(f"*/{PROMPT}"))


def select_evals(
    *, folders: list[Path], skill: str, has_named_evals: bool
) -> list[Eval]:
    """Return the evals to run for the chosen skill.

    Raise ValueError if a folder is not an eval, if two evals have the same
    name, or if a named eval does not apply to the chosen skill.
    """
    evals = [load_eval(folder=folder) for folder in folders]
    if len({evaluation.folder.name for evaluation in evals}) < len(evals):
        raise ValueError("two of the evals have the same name")
    applicable = [
        evaluation
        for evaluation in evals
        if (evaluation.diagnostic is not None) == (skill == "check")
        and (skill != "author" or evaluation.description is not None)
    ]
    if has_named_evals and len(applicable) != len(evals):
        names = ", ".join(
            evaluation.folder.name
            for evaluation in evals
            if evaluation not in applicable
        )
        raise ValueError(f"no scena:{skill} eval in {names}")
    return applicable


def read_measured_record(*, path: Path, title: str, checkout: str) -> EvalRecord | str:
    """Return a usable record, or explain why it cannot count toward HEAD."""
    try:
        result = EvalRecord.read(path=path)
    except FileNotFoundError:
        return "missing record"
    except (OSError, ValueError) as error:
        return f"unreadable record ({error})"
    if result.title != title:
        return f"record identifies {result.title}"
    if result.checkout.endswith(UNCOMMITTED):
        return f"record measured {result.checkout}"
    if result.checkout != checkout:
        return f"record measured another commit ({result.checkout})"
    return result


def report_eval_results() -> int:
    """Print totals and diagnostics and return 1 for an incomplete report."""
    checkout = read_head_commit()
    folders = find_eval_folders()
    by_skill = {
        skill: select_evals(folders=folders, skill=skill, has_named_evals=False)
        for skill in TOOLS
    }
    expected = sum(map(len, by_skill.values())) * len(MODELS)
    passed: Counter[tuple[str, str]] = Counter()
    total: Counter[tuple[str, str]] = Counter()
    failures = []
    incomplete = []
    print(f"Eval report for {checkout}")
    for skill, harness in product(TOOLS, MODELS):
        group = f"scena:{skill} on {harness}"
        for evaluation in by_skill[skill]:
            name = evaluation.folder.name
            label = f"{name}, {group}"
            path = find_eval_record_path(name=name, skill=skill, harness=harness)
            result = read_measured_record(
                path=path,
                title=format_eval_record_title(name=name, skill=skill, harness=harness),
                checkout=checkout,
            )
            if isinstance(result, str):
                incomplete.append(f"{label} — {result}")
                continue
            passed[skill, harness] += result.passed_count
            total[skill, harness] += len(result.runs)
            failures.extend(
                f"{label}, run {number} — {run.reason}"
                for number, run in enumerate(result.runs, start=1)
                if run.reason is not None
            )
        print(
            f"{group} — {passed[skill, harness]} of {total[skill, harness]} runs passed"
        )
    print(f"Overall — {passed.total()} of {total.total()} runs passed")
    print("\nFailed runs", *(failures or ["None"]), sep="\n  ")
    status = "incomplete" if incomplete else "complete"
    print(f"\nReport {status} — {len(incomplete)} of {expected} records unusable")
    if incomplete:
        print("  " + "\n  ".join(incomplete))
    return int(bool(incomplete))


def parse_args() -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--harness", choices=MODELS)
    mode.add_argument("--show", type=Path, help="print a session log as a conversation")
    mode.add_argument(
        "--report", action="store_true", help="summarize eval records for HEAD"
    )
    parser.add_argument("--skill", choices=TOOLS)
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
    if args.show is not None:
        return args
    if args.report:
        if args.evals or args.skill is not None:
            parser.error("--report takes no revision, eval names or skill")
        return args
    if args.skill is None:
        parser.error("--skill is required when running evals")
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    args.model = args.model or MODELS[args.harness]
    if args.out is None:
        cache_home = os.environ.get("XDG_CACHE_HOME")
        args.out = (
            Path(cache_home) if cache_home else Path.home() / ".cache"
        ) / "scena-evals"
    has_named_evals = bool(args.evals)
    folders = (
        [path.resolve() for path in args.evals]
        if has_named_evals
        else find_eval_folders()
    )
    try:
        args.evals = select_evals(
            folders=folders, skill=args.skill, has_named_evals=has_named_evals
        )
    except ValueError as error:
        parser.error(str(error))
    return args


@contextmanager
def handle_interrupts() -> Generator[None]:
    """Stop scheduling on a signal without interrupting result collection."""
    global interrupted_by

    def stop(*notification: *tuple[int, object]) -> None:
        global interrupted_by
        interrupted_by = notification[0]

    signals = (signal.SIGINT, signal.SIGTERM)
    handlers = {signum: signal.signal(signum, stop) for signum in signals}
    try:
        yield
    finally:
        interrupted_by = None
        for signum, handler in handlers.items():
            signal.signal(signum, handler)


def can_start_run() -> bool:
    """Allow a new run while the batch has neither been interrupted nor hit quota."""
    return interrupted_by is None and not QUOTA_REACHED.is_set()


def run_evals(
    *, args: argparse.Namespace, env: dict[str, str]
) -> Generator[tuple[Eval, int, EvalRunResult | QuotaRejectedError]]:
    """Start at most the worker limit and yield finished runs in completion order."""
    QUOTA_REACHED.clear()
    pending = iter(product(args.evals, range(args.runs)))
    completed: SimpleQueue[tuple[Eval, int, EvalRunResult | BaseException]] = (
        SimpleQueue()
    )

    def execute(*, evaluation: Eval, number: int) -> None:
        try:
            outcome = (
                run_eval_once(evaluation=evaluation, out=args.out, args=args, env=env)
                if can_start_run()
                else RunCancelledError()
            )
        except BaseException as error:
            outcome = error
        completed.put((evaluation, number, outcome))

    def did_schedule_run(*, pool: ThreadPoolExecutor) -> bool:
        if not can_start_run() or (pending_run := next(pending, None)) is None:
            return False
        evaluation, number = pending_run
        pool.submit(execute, evaluation=evaluation, number=number)
        return True

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        active = sum(did_schedule_run(pool=pool) for _ in range(args.jobs))
        while active:
            evaluation, number, outcome = completed.get()
            active -= 1
            if isinstance(outcome, (EvalRunResult, QuotaRejectedError)):
                yield evaluation, number, outcome
            elif not isinstance(outcome, RunCancelledError):
                raise outcome
            active += did_schedule_run(pool=pool)


def record_runs(
    *, args: argparse.Namespace, checkout: str, env: dict[str, str]
) -> None:
    """Print completed runs and write each eval as soon as its results are ready."""
    total = len(args.evals) * args.runs
    finished = passed = 0
    has_stopped_for_quota = False
    results: dict[str, dict[int, EvalRunResult]] = defaultdict(dict)
    paths = []
    for evaluation, number, result in run_evals(args=args, env=env):
        name = evaluation.folder.name
        if isinstance(result, QuotaRejectedError):
            if not has_stopped_for_quota:
                print(
                    f"Stopped for {args.harness} quota in {name}. {result}", flush=True
                )
            has_stopped_for_quota = True
            continue
        finished += 1
        passed += not result.problems
        verdict = "FAIL" if result.problems else "PASS"
        progress = f"[{finished}/{total}: {passed} passed, {finished - passed} failed]"
        line = " ".join([progress, verdict, name, *map(str, result.sessions.values())])
        print(
            line,
            *result.problems,
            sep="\n  ",
            flush=True,
        )
        runs = results[name]
        runs[number] = result
        if len(runs) == args.runs:
            paths.append(
                write_eval_record(
                    args=args,
                    checkout=checkout,
                    evaluation=evaluation,
                    run_results=[runs[number] for number in range(args.runs)],
                    when=datetime.now(UTC),
                )
            )
            del results[name]
    if paths:
        print("Recorded in", *paths, sep="\n  ")
    if has_stopped_for_quota:
        raise SystemExit(1)


def main() -> None:
    """Run each eval the given number of times, and record the results."""
    args = parse_args()
    if args.show is not None:
        try:
            show_session_log(stream=args.show.expanduser())
        except OSError as error:
            raise SystemExit(str(error)) from error
        return
    if args.report:
        try:
            status = report_eval_results()
        except ValueError as error:
            raise SystemExit(str(error)) from error
        if status:
            raise SystemExit(status)
        return
    limit_file_size()
    checkout = describe_checkout()
    add_eval_results_worktree()
    with handle_interrupts():
        with prepare_harness_environment(args=args) as env:
            record_runs(args=args, checkout=checkout, env=env)
        if interrupted_by is not None:
            print(f"Stopped by {signal.Signals(interrupted_by).name}.")
            raise SystemExit(128 + interrupted_by)


if __name__ == "__main__":
    main()
