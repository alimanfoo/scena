"""Read eval session logs from Claude Code and Codex."""

import json
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path


@dataclass(frozen=True)
class Event:
    """A message line, tool call, result or direct child lifecycle event.

    The response groups tool calls made together. A call's text preserves
    the JSON searched by evals, and its input is what the transcript shows.
    """

    kind: str
    text: str
    response: str
    reporter: str | None = None
    tool: str | None = None
    subagent: str | None = None
    call_id: str | None = None
    tool_input: str | None = None


@dataclass
class Launch:
    """A child request and its observed lifetime in the calling transcript."""

    caller: str | None
    mode_problem: str | None
    is_background: bool = False
    task_name: str | None = None
    child: str | None = None
    started: int | None = None
    ended: int | None = None
    has_result: bool = False
    has_notice: bool = False

    def start(self, *, child: str, position: int | None = None) -> None:
        """Confirm a child exists and retain its first recorded start position."""
        self.child = self.child or child
        if self.started is None:
            self.started = position


@dataclass
class SessionLog:
    """The events and launch requests recorded in a single transcript."""

    events: list[Event] = field(default_factory=list)
    launches: dict[tuple[str, str], Launch] = field(default_factory=dict)
    thread: str | None = None
    agent: str | None = None
    parent_thread: str | None = None
    agent_path: str | None = None

    def complete_codex_launches(self, *, child_paths: set[str]) -> None:
        """Reconcile child headers and reports with native spawn results."""
        reports = defaultdict(list)
        for position, event in enumerate(self.events):
            if event.reporter:
                reports[event.reporter].append(position)

        for child in sorted(child_paths | reports.keys()):
            launches = [
                launch for launch in self.launches.values() if launch.child == child
            ]
            if not launches:
                launches = [self.codex_launch_without_result(child=child)]
            ends = iter(reports[child])
            for launch in launches:
                started = launch.started
                launch.ended = next(
                    (end for end in ends if started is None or end >= started), None
                )

    def codex_launch_without_result(self, *, child: str) -> Launch:
        """Record a verified child even when its launch request cannot be matched."""
        name = child.rsplit("/", 1)[-1]
        candidates = [
            launch
            for launch in self.launches.values()
            if launch.child is None
            and not launch.has_result
            and launch.task_name == name
        ]
        if len(candidates) == 1:
            launch = candidates[0]
        else:
            launch = Launch(
                caller=self.agent,
                mode_problem="missing spawn request to verify fork_turns",
            )
            self.launches["child", child] = launch
        launch.start(child=child)
        return launch


def object_value(*, value: object) -> dict:
    """Read a JSON object, accepting a decoded object as well."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return {}
    return value if isinstance(value, dict) else {}


def entries(*, stream: Path, offset: int = 0) -> Iterator[dict]:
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


def lines(*, text: str, response: str, subagent: str | None = None) -> list[Event]:
    """Return the lines of an agent's message as events."""
    return [
        Event(kind="say", text=line.strip(), response=response, subagent=subagent)
        for line in text.splitlines()
    ]


def result_text(*, content: object) -> str:
    """Read text from a tool result, with a placeholder for other content."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            part.get("text", f"[{part.get('type', 'content')}]")
            for part in content
            if isinstance(part, dict)
        )
    return json.dumps(content)


def claude_child(*, entry: dict, log: SessionLog) -> list[Event]:
    """Record a Claude Code task start or completion for a known Agent call."""
    child = entry.get("tool_use_id", "")
    if (launch := log.launches.get(("call", child))) is None:
        return []
    subtype = entry.get("subtype")
    position = len(log.events)
    if subtype == "task_started":
        launch.start(child=child, position=position)
        launch.is_background = bool(entry.get("is_backgrounded", launch.is_background))
    status = entry.get("status")
    if (
        subtype != "task_notification"
        or launch.has_notice
        or status not in ("completed", "failed", "stopped")
    ):
        return []

    launch.has_notice = True
    launch.start(child=child)
    if launch.ended is None:
        launch.ended = position
    summary = entry.get("summary")
    return [
        Event(kind="child", text="end", response=child, subagent=launch.caller),
        Event(
            kind="notice",
            text=f"{status}. {summary}" if summary else status,
            response=child,
            subagent=child,
        ),
    ]


def claude_result(*, entry: dict, log: SessionLog, subagent: str | None) -> list[Event]:
    """Read results, including structured evidence of a successful Agent launch."""
    found = []
    result = entry.get("tool_use_result")
    for block in (entry.get("message") or {}).get("content") or []:
        if not isinstance(block, dict) or block.get("type") != "tool_result":
            continue
        child = block.get("tool_use_id")
        launch = log.launches.get(("call", child))
        if launch and not block.get("is_error") and isinstance(result, dict):
            claude_launch_result(
                launch=launch, child=child, result=result, position=len(log.events)
            )
        found.append(
            Event(
                kind="result",
                text=result_text(content=block.get("content", "")),
                response=entry.get("uuid", ""),
                subagent=subagent,
                call_id=child,
            )
        )
    return found


def claude_launch_result(
    *, launch: Launch, child: str, result: dict, position: int
) -> None:
    """Read Agent result evidence when a task start or notice is missing."""
    status = result.get("status")
    if not result.get("agentId") or status not in ("completed", "async_launched"):
        return
    launch.start(child=child)
    if status == "async_launched":
        launch.is_background = True
    elif launch.ended is None:
        launch.ended = position


def claude_events(*, entry: dict, log: SessionLog) -> list[Event]:
    """Read a Claude Code stream entry, attributing nested messages and tools."""
    subagent = entry.get("parent_tool_use_id")
    if subagent and (launch := log.launches.get(("call", subagent))):
        launch.start(child=subagent)
    if entry.get("type") == "assistant":
        return claude_response(message=entry["message"], log=log, subagent=subagent)
    if entry.get("type") == "user":
        return claude_result(entry=entry, log=log, subagent=subagent)
    return claude_child(entry=entry, log=log)


def claude_launch(*, block: dict, caller: str | None) -> Launch:
    """Record the requested mode of a Claude Code launch."""
    arguments = block["input"]
    command = (arguments.get("prompt") or "").split(maxsplit=1)
    problem = None
    if block["name"] != "Agent":
        problem = "used Task instead of Agent"
    elif arguments.get("subagent_type") == "fork":
        problem = "used a fork"
    elif len(command) != 2 or command[0] != "/scena:play":
        problem = "did not invoke scena:play"
    return Launch(
        caller=caller,
        mode_problem=problem,
        is_background=bool(arguments.get("run_in_background")),
    )


def claude_response(
    *, message: dict, log: SessionLog, subagent: str | None
) -> list[Event]:
    """Read a response and record requests to launch children."""
    response = message["id"]
    found = []
    for block in message["content"]:
        if block["type"] == "text":
            found += lines(text=block["text"], response=response, subagent=subagent)
        elif block["type"] == "tool_use":
            if block["name"] in ("Agent", "Task"):
                log.launches["call", block["id"]] = claude_launch(
                    block=block, caller=subagent
                )
                found.append(
                    Event(
                        kind="child",
                        text="submit",
                        response=response,
                        subagent=subagent,
                    )
                )
            found.append(
                Event(
                    kind="call",
                    text=json.dumps(block["input"]),
                    response=response,
                    tool=block["name"],
                    subagent=subagent,
                    call_id=block.get("id"),
                )
            )
    return found


def codex_report(*, item: dict, response: str) -> list[Event]:
    """Read a child's final report delivered to the agent's session."""
    for part in item["content"]:
        text = part.get("text", "")
        if text.startswith("Message Type: FINAL_ANSWER\n"):
            child = item.get("author")
            _, marker, report = text.partition("\nPayload:\n")
            return [
                Event(kind="child", text="end", response=response, reporter=child),
                *lines(
                    text=report if marker else text,
                    response=response,
                    subagent=child or "unknown",
                ),
            ]
    return []


def codex_call(*, item: dict, response: str, log: SessionLog) -> list[Event]:
    """Read a tool call and record a spawn request's mode."""
    tool_input = item.get("arguments", item.get("input", item.get("action", {})))
    found = [
        Event(
            kind="call",
            text=json.dumps(item),
            response=response,
            tool=item.get("name", item["type"]),
            call_id=item.get("call_id"),
            tool_input=result_text(content=tool_input),
        )
    ]
    if item.get("name") == "spawn_agent":
        arguments = object_value(value=tool_input)
        mode = arguments.get("fork_turns")
        call_id = item["call_id"]
        log.launches["call", call_id] = Launch(
            caller=log.agent,
            mode_problem=None if mode == "none" else f"used fork_turns={mode!r}",
            task_name=arguments.get("task_name"),
        )
        found.insert(0, Event(kind="child", text="submit", response=response))
    return found


def codex_result(*, item: dict, response: str, log: SessionLog) -> list[Event]:
    """Read a tool result and confirm successful spawn requests by call ID."""
    call_id = item.get("call_id")
    output = item.get("output", "")
    if (launch := log.launches.get(("call", call_id))) is not None:
        launch.has_result = True
        result = object_value(value=output)
        child = result.get("task_name")
        if isinstance(child, str) and child and not result.get("error"):
            launch.start(child=child, position=len(log.events))
    return [
        Event(
            kind="result",
            text=result_text(content=output),
            response=response,
            call_id=call_id,
        )
    ]


def codex_events(*, item: dict, response: str, log: SessionLog) -> list[Event]:
    """Read one Codex response item, which has its own response identifier."""
    kind = item["type"]
    if kind == "message" and item["role"] == "assistant":
        text = "".join(part.get("text", "") for part in item["content"])
        return lines(text=text, response=response)
    if kind == "agent_message":
        return codex_report(item=item, response=response)
    if kind.endswith("_call"):
        return codex_call(item=item, response=response, log=log)
    if kind.endswith("_call_output"):
        return codex_result(item=item, response=response, log=log)
    return []


def codex_metadata(*, metadata: dict, log: SessionLog) -> None:
    """Read a native Codex transcript's thread and parent identities."""
    log.thread = metadata.get("id")
    subagent = object_value(value=metadata.get("source")).get("subagent")
    if subagent is None:
        return
    log.agent = log.thread
    spawn = object_value(value=subagent).get("thread_spawn", {})
    log.parent_thread = spawn.get("parent_thread_id")
    log.agent_path = spawn.get("agent_path")


def codex_cli_events(*, entry: dict, response: str) -> list[Event]:
    """Read the agent text and tools that Codex includes in CLI output."""
    item = entry["item"]
    kind = item["type"]
    if kind == "agent_message" and entry["type"] == "item.completed":
        return lines(text=item["text"], response=response)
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
            Event(
                kind="call",
                text=result_text(
                    content=tool_input if tool_input is not None else item
                ),
                response=response,
                tool=item.get("tool", kind),
                call_id=call_id,
            )
        ]
    result = item.get("aggregated_output", item.get("result", item.get("status", "")))
    return [
        Event(
            kind="result",
            text=result_text(content=result),
            response=response,
            call_id=call_id,
        )
    ]


def read_session(
    *, stream: Path, offset: int = 0, include_codex_cli: bool = False
) -> SessionLog:
    """Read the events and launch requests recorded in a session transcript."""
    log = SessionLog()
    for number, entry in enumerate(entries(stream=stream, offset=offset)):
        kind = entry.get("type")
        if kind == "session_meta":
            codex_metadata(metadata=entry["payload"], log=log)
        elif kind == "response_item":
            response = codex_events(
                item=entry["payload"], response=str(number), log=log
            )
            log.events.extend(
                replace(event, subagent=log.agent)
                if log.agent and event.subagent is None
                else event
                for event in response
            )
        elif kind in {"item.started", "item.completed"} and include_codex_cli:
            log.events += codex_cli_events(entry=entry, response=str(number))
        else:
            log.events += claude_events(entry=entry, log=log)
    return log


def read_sessions(*, stream: Path, child_streams: list[Path]) -> list[SessionLog]:
    """Read eval transcripts and reconcile retained Codex children with parents."""
    logs = [read_session(stream=path) for path in (stream, *child_streams)]
    paths_by_parent: dict[str | None, set[str]] = {}
    for log in logs:
        if log.parent_thread and log.agent_path:
            paths_by_parent.setdefault(log.parent_thread, set()).add(log.agent_path)
    for log in logs:
        log.complete_codex_launches(child_paths=paths_by_parent.get(log.thread, set()))
    return logs


def events(
    *, stream: Path, offset: int = 0, include_codex_cli: bool = False
) -> list[Event]:
    """Read the events used by transcript display and order checks."""
    return read_session(
        stream=stream, offset=offset, include_codex_cli=include_codex_cli
    ).events


def excerpt(*, text: str) -> str:
    """Fit tool input or output on one line of the transcript."""
    single_line = " ".join(text.split())
    limit = 160
    return single_line if len(single_line) <= limit else single_line[: limit - 1] + "…"


def show(*, stream: Path) -> None:
    """Print the conversation with complete tool inputs and shortened results."""
    calls = {}
    for event in events(stream=stream, include_codex_cli=True):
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
            print(f"{speaker} | {label}: {excerpt(text=event.text)}")
        elif event.kind == "notice":
            print(f"{speaker}: {excerpt(text=event.text)}")
