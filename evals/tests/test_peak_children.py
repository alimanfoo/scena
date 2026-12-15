"""Check direct child lifetimes in the eval runner's two harness traces."""

import argparse
import json
from dataclasses import replace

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
    ("schedule", "peak"),
    [
        ("start:a end:a start:b end:b start:c end:c", 1),
        ("start:a start:b end:b end:a start:c end:c", 2),
        ("start:a start:b end:b start:c end:c end:a", 2),
        ("start:a start:b start:c end:b end:c end:a", 3),
    ],
    ids=["serial", "batch", "refill", "three-active"],
)
def test_peak_counts_each_active_direct_child(*, tmp_path, lifetime, schedule, peak):
    records = []
    for event in schedule.split():
        action, child = event.split(":")
        records.extend(lifetime(action=action, child=child))
    stream = tmp_path / "trace.jsonl"
    stream.write_text("\n".join(json.dumps(e) for e in records), encoding="utf-8")
    events = run.events(stream=stream)
    assert not run.peak_problems(expected=peak, trace_events=events)
    assert not run.peak_problems(expected=peak + 1, trace_events=events)
    assert run.peak_problems(expected=peak - 1, trace_events=events)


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


def test_background_launch_count_is_optional(*, tmp_path) -> None:
    """Check the total launch count and any explicit background count."""
    evaluation = run.load(folder=run.EVALS / "for-all-reviews", harness="claude")
    folder = tmp_path / "session"
    event = {
        "type": "assistant",
        "message": {
            "content": [
                {
                    "type": "tool_use",
                    "name": "Agent",
                    "input": {
                        "prompt": "/scena:play review.scena.xml",
                        "run_in_background": background,
                    },
                }
                for background in (False, False, True)
            ]
        },
    }
    folder.with_suffix(".jsonl").write_text(json.dumps(event), encoding="utf-8")

    assert not run.handoff_problems(
        expected=evaluation.subagents,
        folder=folder,
        background=evaluation.background_subagents,
    )
    assert not run.handoff_problems(expected=3, folder=folder, background=1)
    assert run.handoff_problems(expected=3, folder=folder, background=0)
    assert run.handoff_problems(expected=4, folder=folder)
    assert not run.handoff_problems(expected=None, folder=folder, background=1)
    assert run.handoff_problems(expected=None, folder=folder, background=0)


def test_codex_without_a_native_log_has_no_background_count(*, tmp_path, monkeypatch):
    def session(*, folder, **_):
        folder.with_suffix(".jsonl").touch()
        return []

    monkeypatch.setattr(run, "session", session)
    evaluation = replace(
        run.load(folder=run.EVALS / "routine-main", harness="codex"),
        files={},
        background_subagents=1,
    )
    _, problems = run.play_once(
        source=evaluation.folder,
        evaluation=evaluation,
        out=tmp_path,
        args=argparse.Namespace(harness="codex"),
        env={},
    )
    assert problems == []
