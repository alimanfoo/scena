"""Read eval session logs from Claude Code and Codex."""

import json
from collections.abc import Iterator
from dataclasses import dataclass, replace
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
    child: str | None = None
    tool: str | None = None
    subagent: str | None = None
    call_id: str | None = None
    tool_input: str | None = None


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


def claude_child(*, entry: dict, children: set[str]) -> list[Event]:
    """Read lifetime events for children launched by the session's agent."""
    child = entry.get("tool_use_id")
    if child not in children:
        return []
    if entry.get("subtype") == "task_started":
        return [Event(kind="child", text="start", response=child, child=child)]
    if entry.get("subtype") == "task_notification" and entry.get("status") in (
        "completed",
        "failed",
        "stopped",
    ):
        children.remove(child)
        status = entry["status"]
        summary = entry.get("summary")
        return [
            Event(kind="child", text="end", response=child, child=child),
            Event(
                kind="notice",
                text=f"{status}. {summary}" if summary else status,
                response=child,
                subagent=child,
            ),
        ]
    return []


def claude_events(*, entry: dict, children: set[str]) -> list[Event]:
    """Read a Claude Code stream entry, attributing nested messages and tools."""
    subagent = entry.get("parent_tool_use_id")
    if entry.get("type") == "assistant":
        return claude_response(
            message=entry["message"], children=children, subagent=subagent
        )
    if entry.get("type") == "user":
        return [
            Event(
                kind="result",
                text=result_text(content=block.get("content", "")),
                response=entry.get("uuid", ""),
                subagent=subagent,
                call_id=block.get("tool_use_id"),
            )
            for block in (entry.get("message") or {}).get("content") or []
            if isinstance(block, dict) and block.get("type") == "tool_result"
        ]
    return claude_child(entry=entry, children=children) if subagent is None else []


def claude_response(
    *, message: dict, children: set[str], subagent: str | None
) -> list[Event]:
    """Read a response and remember direct calls that submit children."""
    response = message["id"]
    found = []
    for block in message["content"]:
        if block["type"] == "text":
            found += lines(text=block["text"], response=response, subagent=subagent)
        elif block["type"] == "tool_use":
            if block["name"] == "Agent" and subagent is None:
                children.add(block["id"])
                found.append(Event(kind="child", text="submit", response=response))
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


def codex_report(*, item: dict, response: str) -> list[Event]:
    """Read a child's final report delivered to the agent's session."""
    for part in item["content"]:
        text = part.get("text", "")
        if text.startswith("Message Type: FINAL_ANSWER\n"):
            child = item.get("author")
            _, marker, report = text.partition("\nPayload:\n")
            return [
                Event(kind="child", text="end", response=response, child=child),
                *lines(
                    text=report if marker else text,
                    response=response,
                    subagent=child or "unknown",
                ),
            ]
    return []


def codex_call(*, item: dict, response: str, spawns: set[str]) -> list[Event]:
    """Read a tool call and remember whether it requested a child."""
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
        spawns.add(item["call_id"])
        found.insert(0, Event(kind="child", text="submit", response=response))
    return found


def codex_result(*, item: dict, response: str, spawns: set[str]) -> list[Event]:
    """Read a tool result and record the start of a successfully spawned child."""
    call_id = item.get("call_id")
    output = item.get("output", "")
    found = [
        Event(
            kind="result",
            text=result_text(content=output),
            response=response,
            call_id=call_id,
        )
    ]
    if call_id in spawns:
        spawns.remove(call_id)
        found += codex_child_start(output=output, response=response)
    return found


def codex_events(*, item: dict, response: str, spawns: set[str]) -> list[Event]:
    """Read one Codex response item, which has its own response identifier."""
    kind = item["type"]
    if kind == "message" and item["role"] == "assistant":
        text = "".join(part.get("text", "") for part in item["content"])
        return lines(text=text, response=response)
    if kind == "agent_message":
        return codex_report(item=item, response=response)
    if kind.endswith("_call"):
        return codex_call(item=item, response=response, spawns=spawns)
    if kind.endswith("_call_output"):
        return codex_result(item=item, response=response, spawns=spawns)
    return []


def codex_subagent(*, metadata: dict) -> str | None:
    """Find the identity of a Codex child from the header of its own log."""
    source = metadata.get("source")
    if isinstance(source, dict) and "subagent" in source:
        return metadata.get("id")
    return None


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


def events(
    *, stream: Path, offset: int = 0, include_codex_cli: bool = False
) -> list[Event]:
    """Read a session's messages, tool activity and direct child lifetime events."""
    found = []
    children: set[str] = set()
    spawns: set[str] = set()
    subagent = None
    for number, entry in enumerate(entries(stream=stream, offset=offset)):
        if entry.get("type") == "session_meta":
            subagent = codex_subagent(metadata=entry["payload"])
        elif entry.get("type") == "response_item":
            response = codex_events(
                item=entry["payload"], response=str(number), spawns=spawns
            )
            found.extend(
                replace(event, subagent=subagent)
                if subagent and event.subagent is None
                else event
                for event in response
            )
        else:
            is_codex_cli = entry.get("type") in {"item.started", "item.completed"}
            if is_codex_cli and include_codex_cli:
                found += codex_cli_events(entry=entry, response=str(number))
            else:
                found += claude_events(entry=entry, children=children)
    return found


def excerpt(*, text: str) -> str:
    """Fit tool input or output on one line of the transcript."""
    single_line = " ".join(text.split())
    limit = 160
    return single_line if len(single_line) <= limit else single_line[: limit - 1] + "…"


def show(*, stream: Path) -> None:
    """Print a session with each tool call and result on its own line."""
    calls = {}
    for event in events(stream=stream, include_codex_cli=True):
        speaker = f"Subagent {event.subagent}" if event.subagent else "Agent"
        if event.kind == "say":
            print(f"{speaker}: {event.text}")
        elif event.kind == "call":
            calls[event.call_id] = event.tool
            tool_input = event.text if event.tool_input is None else event.tool_input
            print(f"{speaker} called {event.tool}: {excerpt(text=tool_input)}")
        elif event.kind == "result":
            tool = event.call_id and calls.get(event.call_id)
            label = f"{tool} result" if tool else "Tool result"
            print(f"{speaker} | {label}: {excerpt(text=event.text)}")
        elif event.kind == "notice":
            print(f"{speaker}: {excerpt(text=event.text)}")
