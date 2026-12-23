"""Read eval session logs from Claude Code and Codex."""

import json
import re
from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path

CODEX_ENCRYPTED_INPUT = re.compile(r"gAAAA[A-Za-z0-9_-]{93,}={0,2}")


@dataclass(frozen=True)
class SessionEvent:
    """A message line, tool call, result or direct child lifecycle event.

    The response groups tool calls made together. A call's text preserves
    the JSON searched by evals, and its input is what the session log shows.
    """

    kind: str
    text: str
    response: str
    tool: str | None = None
    subagent: str | None = None
    call_id: str | None = None
    tool_input: str | None = None


@dataclass
class SubagentLaunch:
    """A child request and its observed lifetime in the calling session log."""

    caller: str | None
    mode_problem: str | None
    is_background: bool = False
    pending_agent_name: str | None = None
    child: str | None = None
    started: int | None = None
    ended: int | None = None
    has_notice: bool = False

    def confirm_start(self, *, child: str, position: int | None = None) -> None:
        """Confirm a child exists and retain its first recorded start position."""
        self.child = self.child or child
        self.pending_agent_name = None
        if self.started is None:
            self.started = position


@dataclass
class SessionLog:
    """The events and launch requests recorded in a single session log."""

    events: list[SessionEvent] = field(default_factory=list)
    launches: dict[str, SubagentLaunch] = field(default_factory=dict)
    thread: str | None = None
    agent: str | None = None
    parent_thread: str | None = None
    agent_path: str | None = None
    codex_reports: dict[str, list[int]] = field(default_factory=dict)
    prompt_paths: re.Pattern[str] | None = None

    def is_prompt_launch_input(self, *, initial_input: object) -> bool:
        """Return whether the launch input names a copied prompt or no filter is set."""
        if self.prompt_paths is None:
            return True
        return (
            isinstance(initial_input, str)
            and self.prompt_paths.search(initial_input) is not None
        )

    def reconcile_codex_launches(self, *, child_paths: set[str]) -> None:
        """Reconcile child headers and reports with logged spawn results."""
        for child in sorted(child_paths | self.codex_reports.keys()):
            launches = [
                launch for launch in self.launches.values() if launch.child == child
            ]
            if not launches:
                name = child.rsplit("/", 1)[-1]
                launches = [
                    launch
                    for launch in self.launches.values()
                    if launch.pending_agent_name == name
                ]
                if len(launches) != 1:
                    continue
                launches[0].confirm_start(child=child)
            ends = iter(self.codex_reports.get(child, ()))
            for launch in launches:
                started = launch.started
                launch.ended = next(
                    (end for end in ends if started is None or end >= started), None
                )

        unmatched_ends = {
            end for positions in self.codex_reports.values() for end in positions
        } - {launch.ended for launch in self.launches.values()}
        if unmatched_ends:
            self.events = [
                event
                for position, event in enumerate(self.events)
                if position not in unmatched_ends
            ]


def read_json_object(*, value: object) -> dict:
    """Read a JSON object, accepting a decoded object as well."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return {}
    return value if isinstance(value, dict) else {}


def iter_json_entries(*, stream: Path, offset: int = 0) -> Iterator[dict]:
    """Read JSON objects in order, skipping warnings and incomplete lines."""
    with stream.open(encoding="utf-8", errors="replace") as lines:
        lines.seek(offset)
        for line in lines:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(entry, dict):
                yield entry


def read_session_models(*, stream: Path) -> set[str]:
    """Read the exact model that the harness logs at the start of each turn."""
    models = set()
    for entry in iter_json_entries(stream=stream):
        match entry:
            case {"type": "system", "subtype": "init", "model": str(model)} | {
                "type": "turn_context",
                "payload": {"model": str(model)},
            }:
                models.add(model)
    return models


def split_message_lines(
    *, text: str, response: str, subagent: str | None = None
) -> list[SessionEvent]:
    """Return the lines of an agent's message as events."""
    return [
        SessionEvent(
            kind="say", text=line.strip(), response=response, subagent=subagent
        )
        for line in text.splitlines()
    ]


def format_tool_content(*, content: object) -> str:
    """Format tool input or output as text, with placeholders for content parts."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            part.get("text", f"[{part.get('type', 'content')}]")
            for part in content
            if isinstance(part, dict)
        )
    return json.dumps(content)


def read_claude_quota_message(*, entry: dict) -> str | None:
    """Recognize a usage-limit message supplied by Claude Code itself."""
    if entry.get("error") != "rate_limit" or not entry.get("isApiErrorMessage"):
        return None
    message = read_json_object(value=entry.get("message"))
    text = format_tool_content(content=message.get("content"))
    if re.match(
        r"^You['\u2019](?:ve hit your [\w -]+ limit|re out of extra usage)\b", text
    ):
        return text
    return None


def format_quota_reset(*, timestamp: object) -> str | None:
    """Format a harness's reset timestamp when it supplies one."""
    if type(timestamp) is int:
        with suppress(OverflowError, OSError, ValueError):
            reset = datetime.fromtimestamp(timestamp, UTC)
            return f"Usage limit reached. Resets at {reset:%Y-%m-%d %H:%M:%S UTC}."
    return None


def read_claude_quota_rejection(*, events: Iterator[dict]) -> str | None:
    """Read a rejected quota window or a synthetic quota error from a turn."""
    limit = {}
    message = None
    for entry in events:
        if entry.get("parent_tool_use_id"):
            continue
        match entry.get("type"):
            case "rate_limit_event":
                limit = read_json_object(value=entry.get("rate_limit_info"))
            case "assistant":
                message = read_claude_quota_message(entry=entry)
            case "result" if (
                entry.get("is_error") is False and entry.get("num_turns") != 0
            ):
                return None
    if limit.get("status") == "rejected" and not limit.get("isUsingOverage"):
        return (
            format_quota_reset(timestamp=limit.get("resetsAt"))
            or message
            or "Usage limit reached."
        )
    return message


def read_codex_quota_rejection(*, events: Iterator[dict]) -> str | None:
    """Read Codex CLI's usage-limit diagnostic from a terminal turn failure."""
    for entry in events:
        if entry.get("type") != "turn.failed":
            continue
        message = read_json_object(value=entry.get("error")).get("message")
        if isinstance(message, str) and message.replace("\u2019", "'").startswith(
            (
                "You've hit your usage limit.",
                "You've hit your usage limit for ",
                "Your workspace is out of credits.",
                "You hit your spend cap set ",
            )
        ):
            return message
    return None


def read_quota_rejection(*, stream: Path, offset: int, harness: str) -> str | None:
    """Read a quota rejection from the current turn's CLI output."""
    events = iter_json_entries(stream=stream, offset=offset)
    if harness == "claude":
        return read_claude_quota_rejection(events=events)
    return read_codex_quota_rejection(events=events)


def read_claude_child_event(*, entry: dict, log: SessionLog) -> list[SessionEvent]:
    """Record a Claude Code subagent start or completion for a known Agent call."""
    child = entry.get("tool_use_id", "")
    if (launch := log.launches.get(child)) is None:
        return []
    subtype = entry.get("subtype")
    position = len(log.events)
    if subtype == "task_started":
        launch.confirm_start(child=child, position=position)
        launch.is_background = bool(entry.get("is_backgrounded", launch.is_background))
    status = entry.get("status")
    if (
        subtype != "task_notification"
        or launch.has_notice
        or status not in ("completed", "failed", "stopped")
    ):
        return []

    launch.has_notice = True
    launch.confirm_start(child=child)
    if launch.ended is None:
        launch.ended = position
    summary = entry.get("summary")
    return [
        SessionEvent(kind="child", text="end", response=child, subagent=launch.caller),
        SessionEvent(
            kind="notice",
            text=f"{status}. {summary}" if summary else status,
            response=child,
            subagent=child,
        ),
    ]


def read_claude_tool_results(
    *, entry: dict, log: SessionLog, subagent: str | None
) -> list[SessionEvent]:
    """Read results, including structured evidence of a successful Agent launch."""
    found = []
    result = entry.get("tool_use_result")
    for block in (entry.get("message") or {}).get("content") or []:
        if not isinstance(block, dict) or block.get("type") != "tool_result":
            continue
        child = block.get("tool_use_id")
        launch = log.launches.get(child)
        if launch and not block.get("is_error") and isinstance(result, dict):
            apply_claude_launch_result(
                launch=launch, child=child, result=result, position=len(log.events)
            )
        found.append(
            SessionEvent(
                kind="result",
                text=format_tool_content(content=block.get("content", "")),
                response=entry.get("uuid", ""),
                subagent=subagent,
                call_id=child,
            )
        )
    return found


def apply_claude_launch_result(
    *, launch: SubagentLaunch, child: str, result: dict, position: int
) -> None:
    """Use an Agent tool result when a subagent start or notice is missing."""
    status = result.get("status")
    if not result.get("agentId") or status not in ("completed", "async_launched"):
        return
    launch.confirm_start(child=child)
    if status == "async_launched":
        launch.is_background = True
    elif launch.ended is None:
        launch.ended = position


def read_claude_events(*, entry: dict, log: SessionLog) -> list[SessionEvent]:
    """Read a Claude Code stream entry, attributing nested messages and tools."""
    subagent = entry.get("parent_tool_use_id")
    if subagent and (launch := log.launches.get(subagent)):
        launch.confirm_start(child=subagent)
    if entry.get("type") == "assistant":
        return read_claude_response(
            message=entry["message"], log=log, subagent=subagent
        )
    if entry.get("type") == "user":
        return read_claude_tool_results(entry=entry, log=log, subagent=subagent)
    return read_claude_child_event(entry=entry, log=log)


def read_claude_response(
    *, message: dict, log: SessionLog, subagent: str | None
) -> list[SessionEvent]:
    """Read a response and record requests to launch children."""
    response = message["id"]
    found = []
    for block in message["content"]:
        if block["type"] == "text":
            found += split_message_lines(
                text=block["text"], response=response, subagent=subagent
            )
        elif block["type"] == "tool_use":
            arguments = block["input"]
            if block["name"] in ("Agent", "Task") and log.is_prompt_launch_input(
                initial_input=arguments.get("prompt")
            ):
                log.launches[block["id"]] = SubagentLaunch(
                    caller=subagent,
                    mode_problem="used a fork"
                    if arguments.get("subagent_type") == "fork"
                    else None,
                    is_background=bool(arguments.get("run_in_background")),
                )
                found.append(
                    SessionEvent(
                        kind="child",
                        text="launch",
                        response=response,
                        subagent=subagent,
                    )
                )
            found.append(
                SessionEvent(
                    kind="call",
                    text=json.dumps(arguments),
                    response=response,
                    tool=block["name"],
                    subagent=subagent,
                    call_id=block.get("id"),
                )
            )
    return found


def read_codex_subagent_report(
    *, item: dict, response: str, log: SessionLog
) -> list[SessionEvent]:
    """Read a child's final report delivered to the agent's session."""
    for part in item["content"]:
        text = part.get("text", "")
        if text.startswith("Message Type: FINAL_ANSWER\n"):
            child = item.get("author")
            _, marker, report = text.partition("\nPayload:\n")
            found = split_message_lines(
                text=report if marker else text,
                response=response,
                subagent=child or "unknown",
            )
            if child:
                log.codex_reports.setdefault(child, []).append(len(log.events))
                found.insert(
                    0, SessionEvent(kind="child", text="end", response=response)
                )
            return found
    return []


def read_codex_tool_call(
    *, item: dict, response: str, log: SessionLog
) -> list[SessionEvent]:
    """Read a tool call and record a spawn request's mode."""
    tool_input = item.get("arguments", item.get("input", item.get("action", {})))
    found = [
        SessionEvent(
            kind="call",
            text=json.dumps(item),
            response=response,
            tool=item.get("name", item["type"]),
            call_id=item.get("call_id"),
            tool_input=format_tool_content(content=tool_input),
        )
    ]
    if item.get("name") == "spawn_agent":
        arguments = read_json_object(value=tool_input)
        initial_input = arguments.get("message")
        # Codex v2 records an encrypted token in place of the message. Keep
        # measuring these launches until their initial input is available.
        is_encrypted = (
            isinstance(initial_input, str)
            and CODEX_ENCRYPTED_INPUT.fullmatch(initial_input) is not None
        )
        if not is_encrypted and not log.is_prompt_launch_input(
            initial_input=initial_input
        ):
            return found
        mode = arguments.get("fork_turns")
        call_id = item["call_id"]
        log.launches[call_id] = SubagentLaunch(
            caller=log.agent,
            mode_problem=None if mode == "none" else f"used fork_turns={mode!r}",
            pending_agent_name=arguments.get("task_name"),
        )
        found.insert(0, SessionEvent(kind="child", text="launch", response=response))
    return found


def read_codex_tool_result(
    *, item: dict, response: str, log: SessionLog
) -> list[SessionEvent]:
    """Read a tool result and confirm successful spawn requests by call ID."""
    call_id = item.get("call_id")
    output = item.get("output", "")
    if (launch := log.launches.get(call_id)) is not None:
        launch.pending_agent_name = None
        result = read_json_object(value=output)
        child = result.get("task_name")
        if isinstance(child, str) and child and not result.get("error"):
            launch.confirm_start(child=child, position=len(log.events))
    return [
        SessionEvent(
            kind="result",
            text=format_tool_content(content=output),
            response=response,
            call_id=call_id,
        )
    ]


def read_codex_events(
    *, item: dict, response: str, log: SessionLog
) -> list[SessionEvent]:
    """Read one Codex response item, which has its own response identifier."""
    kind = item["type"]
    if kind == "message" and item["role"] == "assistant":
        text = "".join(part.get("text", "") for part in item["content"])
        return split_message_lines(text=text, response=response)
    if kind == "agent_message":
        return read_codex_subagent_report(item=item, response=response, log=log)
    if kind.endswith("_call"):
        return read_codex_tool_call(item=item, response=response, log=log)
    if kind.endswith("_call_output"):
        return read_codex_tool_result(item=item, response=response, log=log)
    return []


def apply_codex_session_metadata(*, metadata: dict, log: SessionLog) -> None:
    """Read a Codex session log's thread and parent identities."""
    log.thread = metadata.get("id")
    subagent = read_json_object(value=metadata.get("source")).get("subagent")
    if subagent is None:
        return
    log.agent = log.thread
    spawn = read_json_object(value=subagent).get("thread_spawn", {})
    log.parent_thread = spawn.get("parent_thread_id")
    log.agent_path = spawn.get("agent_path")


def read_codex_cli_events(*, entry: dict, response: str) -> list[SessionEvent]:
    """Read the agent text and tools that Codex includes in CLI output."""
    item = entry["item"]
    kind = item["type"]
    if kind == "agent_message" and entry["type"] == "item.completed":
        return split_message_lines(text=item["text"], response=response)
    if kind not in {
        "command_execution",
        "collab_tool_call",
        "file_change",
        "mcp_tool_call",
        "web_search",
    }:
        return []
    call_id = item["id"]
    if entry["type"] == "item.started":
        tool_input = item.get("command", item.get("arguments"))
        return [
            SessionEvent(
                kind="call",
                text=format_tool_content(
                    content=tool_input if tool_input is not None else item
                ),
                response=response,
                tool=item.get("tool", kind),
                call_id=call_id,
            )
        ]
    result = item.get("aggregated_output", item.get("result", item.get("status", "")))
    return [
        SessionEvent(
            kind="result",
            text=format_tool_content(content=result),
            response=response,
            call_id=call_id,
        )
    ]


def read_session_log(
    *,
    stream: Path,
    offset: int = 0,
    should_include_codex_cli: bool = False,
    prompt_paths: re.Pattern[str] | None = None,
) -> SessionLog:
    """Read a session log's events and launch requests."""
    log = SessionLog(prompt_paths=prompt_paths)
    for number, entry in enumerate(iter_json_entries(stream=stream, offset=offset)):
        kind = entry.get("type")
        if kind == "session_meta":
            apply_codex_session_metadata(metadata=entry["payload"], log=log)
        elif kind == "response_item":
            response = read_codex_events(
                item=entry["payload"], response=str(number), log=log
            )
            log.events.extend(
                replace(event, subagent=log.agent)
                if log.agent and event.subagent is None
                else event
                for event in response
            )
        elif kind in {"item.started", "item.completed"} and should_include_codex_cli:
            log.events += read_codex_cli_events(entry=entry, response=str(number))
        else:
            log.events += read_claude_events(entry=entry, log=log)
    return log


def read_session_logs(
    *, stream: Path, subagent_log_paths: list[Path], folder: Path, prompts: list[Path]
) -> list[SessionLog]:
    """Read eval session logs and reconcile retained Codex children with parents."""
    names = set()
    for prompt in prompts:
        relative = prompt.relative_to(folder)
        names.update(
            (
                str(relative),
                f"./{relative}",
                str(prompt),
                str(folder.resolve() / relative),
            )
        )
    alternatives = "|".join(re.escape(name) for name in sorted(names))
    # A filename can end a sentence. A longer filename or path is a different
    # file, even when it contains the entire spelling of a copied prompt.
    pattern = re.compile(
        rf"(?<![\w./+~-])(?:{alternatives})(?![\w/+~-]|\.[\w.+~-])"
        if alternatives
        else r"(?!)"
    )
    logs = [
        read_session_log(stream=path, prompt_paths=pattern)
        for path in (stream, *subagent_log_paths)
    ]
    paths_by_parent: dict[str | None, set[str]] = {}
    for log in logs:
        if log.parent_thread and log.agent_path:
            paths_by_parent.setdefault(log.parent_thread, set()).add(log.agent_path)
    for log in logs:
        log.reconcile_codex_launches(child_paths=paths_by_parent.get(log.thread, set()))
    return logs


def shorten_log_text(*, text: str) -> str:
    """Fit tool input or output on one line of the session log."""
    single_line = " ".join(text.split())
    limit = 160
    return single_line if len(single_line) <= limit else single_line[: limit - 1] + "…"


def show_session_log(*, stream: Path) -> None:
    """Print the conversation with complete tool inputs and shortened results."""
    calls = {}
    for event in read_session_log(stream=stream, should_include_codex_cli=True).events:
        speaker = f"Subagent {event.subagent}" if event.subagent else "Agent"
        if event.kind == "say":
            print(f"{speaker}: {event.text}")
        elif event.kind == "call":
            calls[event.call_id] = event.tool
            tool_input = event.text if event.tool_input is None else event.tool_input
            print(f"{speaker} called {event.tool}: {tool_input}")
        elif event.kind == "result":
            tool = event.call_id and calls.get(event.call_id)
            label = f"{tool} result" if tool else "Tool result"
            print(f"{speaker} | {label}: {shorten_log_text(text=event.text)}")
        elif event.kind == "notice":
            print(f"{speaker}: {shorten_log_text(text=event.text)}")
