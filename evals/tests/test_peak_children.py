"""Check launch counts, modes and direct child lifetimes in both harnesses."""

import argparse
import json
from dataclasses import replace

import pytest
import run
from session_log import read_session_log, read_session_logs


def claude_request(*, child, caller=None, tool="Agent", **arguments):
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


def claude_lifetime(*, action, child, **arguments):
    if action == "start":
        return [
            claude_request(child=child, **arguments),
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


def codex_item(*, kind, **fields):
    return {"type": "response_item", "payload": {"type": kind, **fields}}


def codex_request(*, child, fork_turns="none", message="Execute review.scena.xml."):
    return codex_item(
        kind="function_call",
        name="spawn_agent",
        call_id=child,
        arguments=json.dumps(
            {"fork_turns": fork_turns, "task_name": child, "message": message}
        ),
    )


def codex_lifetime(*, action, child, **arguments):
    if action == "start":
        return [
            codex_request(child=child, **arguments),
            codex_item(
                kind="function_call_output",
                call_id=child,
                output=json.dumps({"task_name": child}),
            ),
        ]
    return [
        codex_item(
            kind="agent_message",
            author=child,
            content=[{"text": "Message Type: FINAL_ANSWER\nDone"}],
        )
    ]


def trace_file(*, stream, records):
    stream.write_text(
        "\n".join(json.dumps(event) for event in records), encoding="utf-8"
    )
    return stream


def launches_from(*, stream, records):
    [log] = read_session_logs(
        stream=trace_file(stream=stream, records=records),
        subagent_log_paths=[],
        folder=stream.parent,
        prompts=[stream.with_name("review.scena.xml")],
    )
    return list(log.launches.values())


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
    launches = launches_from(stream=tmp_path / "session.jsonl", records=records)
    assert not run.check_peak_children(expected=peak, launches=launches)
    assert not run.check_peak_children(expected=peak + 1, launches=launches)
    assert run.check_peak_children(expected=peak - 1, launches=launches)


def claude_result(*, child, details=None, is_error=False, caller=None):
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
@pytest.mark.parametrize("with_error", [True, False], ids=["rejected", "no-result"])
def test_unconfirmed_launch_uses_no_slot_and_does_not_count(
    *, tmp_path, harness, with_error
):
    if harness == "codex":
        request = codex_request(child="refused")
        result = codex_item(
            kind="function_call_output", call_id="refused", output="Permission denied"
        )
    else:
        request = claude_request(child="refused")
        result = claude_result(child="refused", is_error=True)
    launches = launches_from(
        stream=tmp_path / "session.jsonl",
        records=[request, result] if with_error else [request],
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
                claude_request(child="fork", subagent_type="fork"),
                claude_result(
                    child="fork", details={"agentId": "agent", "status": "completed"}
                ),
            ],
            "subagent launch fork: used a fork",
        ),
        (
            "codex",
            [
                codex_request(child="history", fork_turns="all"),
                codex_item(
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
    def session(*, folder, **_):
        trace_file(
            stream=folder.with_suffix(".log.jsonl" if harness == "codex" else ".jsonl"),
            records=records,
        )
        return []

    monkeypatch.setattr(run, "run_session", session)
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

    launches = launches_from(stream=tmp_path / "session.jsonl", records=records)
    assert run.check_subagent_launches(
        launches=launches, expected=1, background=None
    ) == [mode]
    assert run.check_subagent_launches(
        launches=launches, expected=None, background=None
    ) == [mode]


@pytest.mark.parametrize(
    ("lifetime", "input_key", "mode"),
    [
        (claude_lifetime, "prompt", {"subagent_type": "fork"}),
        (codex_lifetime, "message", {"fork_turns": "all"}),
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
        stream=trace_file(stream=tmp_path / "session.jsonl", records=records),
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
    launches = launches_from(
        stream=tmp_path / "session.jsonl",
        records=[
            *claude_lifetime(
                action="start",
                child="child",
                tool="Task",
                prompt="Please execute review.scena.xml.",
            ),
            *claude_lifetime(action="end", child="child"),
        ],
    )
    assert not run.check_subagent_launches(launches=launches, expected=1, background=0)


def test_codex_measures_encrypted_launches(*, tmp_path):
    initial_input = "gAAAA" + "A" * 93 + "=="
    launches = launches_from(
        stream=tmp_path / "session.jsonl",
        records=[
            *codex_lifetime(action="start", child="fresh", message=initial_input),
            *codex_lifetime(action="end", child="fresh"),
            *codex_lifetime(
                action="start", child="fork", message=initial_input, fork_turns="all"
            ),
            *codex_lifetime(action="end", child="fork"),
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
        codex_request(child="summary", message="Summarize the skill."),
        codex_item(kind="function_call_output", call_id="summary", output=output),
        *codex_lifetime(action="end", child=child_path),
        codex_request(child="review"),
        codex_item(kind="function_call_output", call_id="review", output=output),
        codex_item(
            kind="function_call",
            name="exec_command",
            call_id="join",
            arguments='{"cmd": "cat result"}',
        ),
        *codex_lifetime(action="end", child=child_path),
    ]
    [log] = read_session_logs(
        stream=trace_file(stream=tmp_path / "session.jsonl", records=records),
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
    notice = claude_lifetime(action="end", child="child")[0]
    stream = trace_file(
        stream=tmp_path / "session.jsonl",
        records=[
            *claude_lifetime(action="start", child="child"),
            claude_result(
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
        *claude_lifetime(action="start", child="parent"),
        claude_request(child="nested", caller="parent", run_in_background=True),
        claude_result(
            child="nested",
            caller="parent",
            details={"agentId": "child", "status": "async_launched", "isAsync": True},
        ),
        *claude_lifetime(action="end", child="nested"),
        *claude_lifetime(action="end", child="parent"),
    ]
    launches = launches_from(stream=tmp_path / "session.jsonl", records=records)
    assert not run.check_peak_children(expected=1, launches=launches)
    assert not run.check_subagent_launches(launches=launches, expected=2, background=1)
    assert run.check_subagent_launches(
        launches=launches, expected=None, background=0
    ) == ["background subagent count was 1, not 0"]


def codex_header(*, thread, caller=None, path=None):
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
    root = trace_file(
        stream=tmp_path / "root.log.jsonl",
        records=[
            codex_header(thread="root"),
            codex_request(child="child"),
            codex_item(
                kind="function_call_output",
                call_id="child",
                output='{"task_name": "/root/child"}',
            ),
            *codex_lifetime(action="end", child="/root/child"),
        ],
    )
    child = trace_file(
        stream=tmp_path / "child.log.jsonl",
        records=[
            codex_header(thread="child", caller="root", path="/root/child"),
            codex_request(child="grandchild"),
        ],
    )
    grandchild = trace_file(
        stream=tmp_path / "grandchild.log.jsonl",
        records=[
            codex_header(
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
    records = [codex_header(thread="root")]
    if initial_input is not None:
        records.append(codex_request(child="child", message=initial_input))
    records.extend(codex_lifetime(action="end", child="/root/child"))
    root = trace_file(stream=tmp_path / "root.log.jsonl", records=records)
    child = trace_file(
        stream=tmp_path / "child.log.jsonl",
        records=[codex_header(thread="child", caller="root", path="/root/child")],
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
    def session(*, folder, **_):
        folder.with_suffix(".jsonl").touch()
        return []

    monkeypatch.setattr(run, "run_session", session)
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
