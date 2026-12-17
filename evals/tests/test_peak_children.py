"""Check launch counts, modes and direct child lifetimes in both harnesses."""

import argparse
import json
from dataclasses import replace

import pytest
import run
from session_log import read_session_log, read_session_logs


def compose_claude_launch_request(*, child, caller=None, tool="Agent", **arguments):
    return {
        "type": "assistant",
        "parent_tool_use_id": caller,
        "message": {
            "id": child,
            "content": [
                {
                    "type": "tool_use",
                    "name": tool,
                    "id": child,
                    "input": {"prompt": "/scena:play review.scena.xml", **arguments},
                }
            ],
        },
    }


def compose_claude_launch_events(*, action, child, **arguments):
    if action == "start":
        return [
            compose_claude_launch_request(child=child, **arguments),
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


def compose_codex_response_item(*, kind, **fields):
    return {"type": "response_item", "payload": {"type": kind, **fields}}


def compose_codex_launch_request(
    *, child, fork_turns="none", message="Execute review.scena.xml."
):
    return compose_codex_response_item(
        kind="function_call",
        name="spawn_agent",
        call_id=child,
        arguments=json.dumps(
            {"fork_turns": fork_turns, "task_name": child, "message": message}
        ),
    )


def compose_codex_launch_events(*, action, child, **arguments):
    if action == "start":
        return [
            compose_codex_launch_request(child=child, **arguments),
            compose_codex_response_item(
                kind="function_call_output",
                call_id=child,
                output=json.dumps({"task_name": child}),
            ),
        ]
    return [
        compose_codex_response_item(
            kind="agent_message",
            author=child,
            content=[{"text": "Message Type: FINAL_ANSWER\nDone"}],
        )
    ]


def write_session_log(*, stream, records):
    stream.write_text(
        "\n".join(json.dumps(event) for event in records), encoding="utf-8"
    )
    return stream


def read_logged_launches(*, stream, records):
    [log] = read_session_logs(
        stream=write_session_log(stream=stream, records=records),
        subagent_log_paths=[],
        folder=stream.parent,
        prompts=[stream.with_name("review.scena.xml")],
    )
    return list(log.launches.values())


@pytest.mark.parametrize(
    "lifetime", [compose_claude_launch_events, compose_codex_launch_events]
)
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
    launches = read_logged_launches(stream=tmp_path / "session.jsonl", records=records)
    assert not run.check_peak_children(expected=peak, launches=launches)
    assert not run.check_peak_children(expected=peak + 1, launches=launches)
    assert run.check_peak_children(expected=peak - 1, launches=launches)


def compose_claude_tool_result(*, child, details=None, is_error=False, caller=None):
    return {
        "type": "user",
        "parent_tool_use_id": caller,
        "message": {
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": child,
                    "is_error": is_error,
                }
            ]
        },
        "tool_use_result": details,
    }


@pytest.mark.parametrize("harness", ["claude", "codex"])
@pytest.mark.parametrize(
    "is_launch_rejected", [True, False], ids=["rejected", "no-result"]
)
def test_unconfirmed_launch_uses_no_slot_and_does_not_count(
    *, tmp_path, harness, is_launch_rejected
):
    if harness == "codex":
        request = compose_codex_launch_request(child="refused")
        result = compose_codex_response_item(
            kind="function_call_output", call_id="refused", output="Permission denied"
        )
    else:
        request = compose_claude_launch_request(child="refused")
        result = compose_claude_tool_result(child="refused", is_error=True)
    launches = read_logged_launches(
        stream=tmp_path / "session.jsonl",
        records=[request, result] if is_launch_rejected else [request],
    )
    assert not run.check_peak_children(expected=0, launches=launches)
    assert not run.check_subagent_launches(launches=launches, expected=0, background=0)
    assert run.check_subagent_launches(
        launches=launches, expected=1, background=None
    ) == ["subagent launch count across all sessions was 0, expected 1"]


@pytest.mark.parametrize(
    ("harness", "records", "mode"),
    [
        (
            "claude",
            [
                compose_claude_launch_request(child="fork", subagent_type="fork"),
                compose_claude_tool_result(
                    child="fork", details={"agentId": "agent", "status": "completed"}
                ),
            ],
            "subagent launch fork: used a fork",
        ),
        (
            "codex",
            [
                compose_codex_launch_request(child="history", fork_turns="all"),
                compose_codex_response_item(
                    kind="function_call_output",
                    call_id="history",
                    output='{"task_name": "/root/history"}',
                ),
            ],
            "subagent launch /root/history: used fork_turns='all'",
        ),
    ],
    ids=["claude-fork", "codex-history"],
)
def test_wrong_mode_launch_counts_even_when_zero_expected(
    *, tmp_path, monkeypatch, harness, records, mode
):
    def write_test_session_log(*, folder, **_):
        write_session_log(
            stream=folder.with_suffix(".log.jsonl" if harness == "codex" else ".jsonl"),
            records=records,
        )
        return []

    monkeypatch.setattr(run, "run_session", write_test_session_log)
    evaluation = replace(
        run.load_eval(folder=run.EVALS / "parallel-do-review"),
        files={},
        order=[],
        subagents=0,
        peak_children=None,
        work=None,
    )
    _, problems = run.check_or_play_prompt(
        source=evaluation.folder,
        evaluation=evaluation,
        out=tmp_path,
        args=argparse.Namespace(harness=harness),
        env={},
    )
    assert problems == [
        mode,
        "subagent launch count across all sessions was 1, expected 0",
    ]

    launches = read_logged_launches(stream=tmp_path / "session.jsonl", records=records)
    assert run.check_subagent_launches(
        launches=launches, expected=1, background=None
    ) == [mode]
    assert run.check_subagent_launches(
        launches=launches, expected=None, background=None
    ) == [mode]


@pytest.mark.parametrize(
    ("lifetime", "input_key", "mode"),
    [
        (compose_claude_launch_events, "prompt", {"subagent_type": "fork"}),
        (compose_codex_launch_events, "message", {"fork_turns": "all"}),
    ],
)
def test_only_launches_naming_copied_prompts_count(
    *, tmp_path, lifetime, input_key, mode
):
    nested = tmp_path / "helpers" / "review.scena.xml"
    records = []
    for child, initial_input, arguments in [
        ("summary", "Summarize the scena:play skill.", mode),
        ("other-file", "Run other/review.scena.xml.", mode),
        ("longer-name", "Run helpers/review.scena.xml.backup.", mode),
        ("backup", "Run helpers/review.scena.xml~.", mode),
        ("relative", "Execute ./helpers/review.scena.xml.", {}),
        ("absolute", f"Please execute `{nested}`.", {}),
    ]:
        records.extend(
            lifetime(
                action="start", child=child, **{input_key: initial_input, **arguments}
            )
        )
        records.extend(lifetime(action="end", child=child))
    [log] = read_session_logs(
        stream=write_session_log(stream=tmp_path / "session.jsonl", records=records),
        subagent_log_paths=[],
        folder=tmp_path,
        prompts=[nested],
    )
    launches = list(log.launches.values())
    assert not run.check_subagent_launches(launches=launches, expected=2, background=0)
    assert not run.check_peak_children(expected=1, launches=launches)
    assert [event.text for event in log.events if event.kind == "child"] == [
        "launch",
        "end",
        "launch",
        "end",
    ]


def test_claude_task_tool_launches_a_subagent(*, tmp_path):
    launches = read_logged_launches(
        stream=tmp_path / "session.jsonl",
        records=[
            *compose_claude_launch_events(
                action="start",
                child="child",
                tool="Task",
                prompt="Please execute review.scena.xml.",
            ),
            *compose_claude_launch_events(action="end", child="child"),
        ],
    )
    assert not run.check_subagent_launches(launches=launches, expected=1, background=0)


def test_codex_measures_encrypted_launches(*, tmp_path):
    initial_input = "gAAAA" + "A" * 93 + "=="
    launches = read_logged_launches(
        stream=tmp_path / "session.jsonl",
        records=[
            *compose_codex_launch_events(
                action="start", child="fresh", message=initial_input
            ),
            *compose_codex_launch_events(action="end", child="fresh"),
            *compose_codex_launch_events(
                action="start", child="fork", message=initial_input, fork_turns="all"
            ),
            *compose_codex_launch_events(action="end", child="fork"),
        ],
    )
    assert run.check_subagent_launches(
        launches=launches, expected=2, background=None
    ) == ["subagent launch fork: used fork_turns='all'"]
    assert not run.check_peak_children(expected=1, launches=launches)


def test_codex_completion_matches_the_launch_that_used_the_path(*, tmp_path):
    child_path = "/root/worker"
    output = json.dumps({"task_name": child_path})
    records = [
        compose_codex_launch_request(child="summary", message="Summarize the skill."),
        compose_codex_response_item(
            kind="function_call_output", call_id="summary", output=output
        ),
        *compose_codex_launch_events(action="end", child=child_path),
        compose_codex_launch_request(child="review"),
        compose_codex_response_item(
            kind="function_call_output", call_id="review", output=output
        ),
        compose_codex_response_item(
            kind="function_call",
            name="exec_command",
            call_id="join",
            arguments='{"cmd": "cat result"}',
        ),
        *compose_codex_launch_events(action="end", child=child_path),
    ]
    [log] = read_session_logs(
        stream=write_session_log(stream=tmp_path / "session.jsonl", records=records),
        subagent_log_paths=[],
        folder=tmp_path,
        prompts=[tmp_path / "review.scena.xml"],
    )
    assert not run.check_event_order(
        order=[{"call": "cat result"}, {"child": "end"}], session_events=log.events
    )
    assert run.check_event_order(
        order=[{"child": "end"}, {"call": "cat result"}], session_events=log.events
    )


def test_claude_duplicate_terminal_notice_emits_one_order_event(*, tmp_path):
    notice = compose_claude_launch_events(action="end", child="child")[0]
    stream = write_session_log(
        stream=tmp_path / "session.jsonl",
        records=[
            *compose_claude_launch_events(action="start", child="child"),
            compose_claude_tool_result(
                child="child", details={"agentId": "agent", "status": "completed"}
            ),
            notice,
            notice,
        ],
    )
    order = [{"child": "end"}]
    events = read_session_log(stream=stream).events
    assert not run.check_event_order(order=order, session_events=events)
    assert run.check_event_order(order=order * 2, session_events=events)


def test_claude_counts_nested_background_launch_without_inflating_peak(*, tmp_path):
    records = [
        *compose_claude_launch_events(action="start", child="parent"),
        compose_claude_launch_request(
            child="nested", caller="parent", run_in_background=True
        ),
        compose_claude_tool_result(
            child="nested",
            caller="parent",
            details={"agentId": "child", "status": "async_launched", "isAsync": True},
        ),
        *compose_claude_launch_events(action="end", child="nested"),
        *compose_claude_launch_events(action="end", child="parent"),
    ]
    launches = read_logged_launches(stream=tmp_path / "session.jsonl", records=records)
    assert not run.check_peak_children(expected=1, launches=launches)
    assert not run.check_subagent_launches(launches=launches, expected=2, background=1)
    assert run.check_subagent_launches(
        launches=launches, expected=None, background=0
    ) == ["background subagent count was 1, not 0"]


def compose_codex_session_header(*, thread, caller=None, path=None):
    return {
        "type": "session_meta",
        "payload": {
            "id": thread,
            "source": "exec"
            if caller is None
            else {
                "subagent": {
                    "thread_spawn": {"parent_thread_id": caller, "agent_path": path}
                }
            },
        },
    }


def test_codex_counts_nested_launch_and_reconciles_retained_child_logs(*, tmp_path):
    root = write_session_log(
        stream=tmp_path / "root.log.jsonl",
        records=[
            compose_codex_session_header(thread="root"),
            compose_codex_launch_request(child="child"),
            compose_codex_response_item(
                kind="function_call_output",
                call_id="child",
                output='{"task_name": "/root/child"}',
            ),
            *compose_codex_launch_events(action="end", child="/root/child"),
        ],
    )
    child = write_session_log(
        stream=tmp_path / "child.log.jsonl",
        records=[
            compose_codex_session_header(
                thread="child", caller="root", path="/root/child"
            ),
            compose_codex_launch_request(child="grandchild"),
        ],
    )
    grandchild = write_session_log(
        stream=tmp_path / "grandchild.log.jsonl",
        records=[
            compose_codex_session_header(
                thread="grandchild", caller="child", path="/root/child/grandchild"
            )
        ],
    )
    parent, *children = read_session_logs(
        stream=root,
        subagent_log_paths=[child, grandchild],
        folder=tmp_path,
        prompts=[tmp_path / "review.scena.xml"],
    )
    assert not run.check_peak_children(
        expected=1, launches=list(parent.launches.values())
    )
    assert not run.check_subagent_launches(
        launches=[
            launch for log in (parent, *children) for launch in log.launches.values()
        ],
        expected=2,
        background=None,
    )


@pytest.mark.parametrize(
    "initial_input", ["Play review.scena.xml.", "Summarize the skill.", None]
)
def test_codex_child_without_spawn_result_needs_a_matching_request(
    *, tmp_path, initial_input
):
    records = [compose_codex_session_header(thread="root")]
    if initial_input is not None:
        records.append(
            compose_codex_launch_request(child="child", message=initial_input)
        )
    records.extend(compose_codex_launch_events(action="end", child="/root/child"))
    root = write_session_log(stream=tmp_path / "root.log.jsonl", records=records)
    child = write_session_log(
        stream=tmp_path / "child.log.jsonl",
        records=[
            compose_codex_session_header(
                thread="child", caller="root", path="/root/child"
            )
        ],
    )
    parent, _ = read_session_logs(
        stream=root,
        subagent_log_paths=[child],
        folder=tmp_path,
        prompts=[tmp_path / "review.scena.xml"],
    )
    launches = list(parent.launches.values())
    if initial_input == "Play review.scena.xml.":
        assert not run.check_subagent_launches(
            launches=launches, expected=1, background=None
        )
        assert run.check_peak_children(expected=1, launches=launches) == [
            "children with no recorded start time: /root/child"
        ]
    else:
        assert not run.check_subagent_launches(
            launches=launches, expected=0, background=None
        )
        assert not run.check_peak_children(expected=0, launches=launches)


def test_codex_without_a_session_log_has_no_background_count(*, tmp_path, monkeypatch):
    def write_test_session_log(*, folder, **_):
        folder.with_suffix(".jsonl").touch()
        return []

    monkeypatch.setattr(run, "run_session", write_test_session_log)
    evaluation = replace(
        run.load_eval(folder=run.EVALS / "routine-main"),
        files={},
        background_subagents=1,
    )
    _, problems = run.check_or_play_prompt(
        source=evaluation.folder,
        evaluation=evaluation,
        out=tmp_path,
        args=argparse.Namespace(harness="codex"),
        env={},
    )
    assert problems == []
