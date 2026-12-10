"""Check direct child lifetimes in the eval runner's two harness traces."""

import json

import pytest
import run


def claude_lifetime(*, action, child):
    if action == "start":
        return [
            {
                "type": "assistant",
                "message": {
                    "id": "response",
                    "content": [
                        {"type": "tool_use", "name": "Agent", "input": {}, "id": child}
                    ],
                },
            },
            {"type": "system", "subtype": "task_started", "tool_use_id": child},
        ]
    return [
        {
            "type": "system",
            "subtype": "task_notification",
            "status": "completed",
            "tool_use_id": child,
        }
    ]


def codex_lifetime(*, action, child):
    if action == "start":
        items = [
            {"type": "function_call", "name": "spawn_agent", "call_id": child},
            {
                "type": "function_call_output",
                "call_id": child,
                "output": json.dumps({"task_name": child}),
            },
        ]
    else:
        items = [
            {
                "type": "agent_message",
                "author": child,
                "content": [{"text": "Message Type: FINAL_ANSWER\nDone"}],
            }
        ]
    return [{"type": "response_item", "payload": item} for item in items]


@pytest.mark.parametrize("lifetime", [claude_lifetime, codex_lifetime])
@pytest.mark.parametrize(
    ("schedule", "peak"), [("aAbBcC", 1), ("abBAcC", 2), ("abBcCA", 2), ("abcBCA", 3)]
)
def test_peak_counts_each_active_direct_child(*, tmp_path, lifetime, schedule, peak):
    records = []
    for token in schedule:
        records.extend(
            lifetime(action="start" if token.islower() else "end", child=token.lower())
        )
    stream = tmp_path / "trace.jsonl"
    stream.write_text("\n".join(json.dumps(e) for e in records), encoding="utf-8")
    events = run.events(stream=stream)
    assert not run.peak_problems(expected=peak, trace_events=events)
    assert run.peak_problems(expected=peak + 1, trace_events=events)


@pytest.mark.parametrize("lifetime", [claude_lifetime, codex_lifetime])
def test_refused_launch_uses_no_slot(*, tmp_path, lifetime):
    request, result = lifetime(action="start", child="refused")
    if lifetime is codex_lifetime:
        result["payload"]["output"] = "Permission denied"
    else:
        result = {
            "type": "user",
            "message": {
                "content": [
                    {"type": "tool_result", "tool_use_id": "refused", "is_error": True}
                ]
            },
        }
    stream = tmp_path / "trace.jsonl"
    stream.write_text(
        "\n".join(json.dumps(e) for e in [request, result]), encoding="utf-8"
    )
    assert not run.peak_problems(expected=0, trace_events=run.events(stream=stream))
