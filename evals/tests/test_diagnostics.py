"""Check the details in failures of eval runs."""

import argparse
import json
import os
import subprocess
from dataclasses import replace

import pytest
import run


def bash(*, command, response):
    return run.Event(kind="call", text=command, response=response, tool="Bash")


def test_order_names_the_first_missing_item_after_its_predecessor():
    order = [{"call": "one"}, {"say": "heron"}, {"call": "two"}]
    events = [
        bash(command="echo one", response="1"),
        bash(command="echo two", response="2"),
    ]
    assert run.disorder(order=order, trace_events=events) == [
        "no event matched say 'heron' after call 'one' (Bash)"
    ]
    assert run.disorder(order=order, trace_events=[]) == [
        "no event matched call 'one' after the start of the session"
    ]


def test_order_names_both_calls_from_the_same_response():
    order = [{"call": "one"}, {"call": "two"}]
    events = [
        bash(command="echo one", response="1"),
        bash(command="echo two", response="1"),
    ]
    assert run.disorder(order=order, trace_events=events) == [
        "call 'one' and call 'two' are in one response"
    ]
    assert run.disorder(order=[*order, {"say": "heron"}], trace_events=events) == [
        "no event matched say 'heron' after call 'two' (Bash)"
    ]
    assert (
        run.disorder(
            order=order, trace_events=[events[0], replace(events[1], response="2")]
        )
        == []
    )


def test_order_matches_consecutive_words_in_one_call():
    order = [{"call": "two"}, {"call": "end"}]
    assert (
        run.disorder(order=order, trace_events=[bash(command="two end", response="1")])
        == []
    )
    assert (
        run.disorder(order=order, trace_events=[bash(command="end two", response="1")])
        == []
    )
    assert run.disorder(
        order=[order[0], {"say": "heron"}, order[1]],
        trace_events=[
            bash(command="two end", response="1"),
            run.Event(kind="say", text="heron", response="2"),
        ],
    ) == ["no event matched call 'end' after say 'heron'"]


@pytest.mark.parametrize("absolute", [False, True])
@pytest.mark.parametrize("json_output", [False, True])
@pytest.mark.parametrize("invocation", ["scena-lang check", '"scena-lang"  "check"'])
def test_check_eval_matches_the_report_to_the_checker_result(
    *, tmp_path, absolute, json_output, invocation
):
    diagnostic = 'prompt.scena.xml:3: no routine named "missing"'
    reported = f"{tmp_path}{os.sep}{diagnostic}" if absolute else diagnostic
    output = json.dumps({"output": reported + "\n"}) if json_output else reported
    command = f"uvx --isolated --from /plugin {invocation} prompt.scena.xml"
    call = replace(
        bash(command=json.dumps({"command": command}), response="1"), call_id="check"
    )
    result = run.Event(kind="result", text=output, response="2", call_id="check")
    say = run.Event(kind="say", text=reported, response="3")

    assert run.reported_diagnostic(
        diagnostic=diagnostic, folder=tmp_path, events=[call, result, say]
    )
    assert not run.reported_diagnostic(
        diagnostic=diagnostic, folder=tmp_path, events=[call, say]
    )
    assert not run.reported_diagnostic(
        diagnostic=diagnostic,
        folder=tmp_path,
        events=[call, replace(result, call_id="another-call"), say],
    )


def claude_call(*, tool):
    return {
        "type": "assistant",
        "session_id": "test",
        "message": {
            "id": tool,
            "content": [{"type": "tool_use", "id": tool, "name": tool, "input": {}}],
        },
    }


def codex_call(*, tool):
    return {"type": "response_item", "payload": {"type": "function_call", "name": tool}}


def codex_cli_call(*, tool):
    return {
        "type": "item.started",
        "item": {"type": "mcp_tool_call", "id": tool, "tool": tool},
    }


@pytest.mark.parametrize(
    ("harness", "call"),
    [("claude", claude_call), ("codex", codex_call), ("codex", codex_cli_call)],
)
@pytest.mark.parametrize("last_call", ["ScheduleWakeup", None])
def test_timed_out_turn_names_its_last_call(
    *, tmp_path, monkeypatch, harness, call, last_call
):
    evaluation = run.load(folder=run.EVALS / "yield-answer")
    folder = tmp_path / "eval"
    folder.mkdir()
    stream = folder.with_suffix(".jsonl")
    if call is codex_call:
        stream = tmp_path / "sessions" / "rollout-test.jsonl"
        stream.parent.mkdir()

    def turn(*, command, timeout, **_):
        assert timeout == 360
        if command == ["begin"]:
            if harness == "codex":
                folder.with_suffix(".jsonl").write_text(
                    '{"type":"thread.started","thread_id":"test"}\n', encoding="utf-8"
                )
            with stream.open("a", encoding="utf-8") as log:
                log.write(json.dumps(call(tool="Read")) + "\n")
            return []
        if last_call:
            with stream.open("a", encoding="utf-8") as log:
                log.write(json.dumps(call(tool="Agent")) + "\n")
                log.write(json.dumps(call(tool=last_call)) + "\n")
        raise subprocess.TimeoutExpired(command, run.TURN_TIMEOUT)

    monkeypatch.setattr(run, "command", lambda **_: ["begin"])
    monkeypatch.setattr(run, "resume_command", lambda **_: ["resume"])
    monkeypatch.setattr(run, "turn", turn)
    problems = run.session(
        args=argparse.Namespace(harness=harness),
        evaluation=evaluation,
        folder=folder,
        env={"CODEX_HOME": str(tmp_path)},
        skill="play",
    )
    detail = f"last call: {last_call}" if last_call else "no tool call recorded"
    assert problems == [
        f"the turn did not end within {run.TURN_TIMEOUT} seconds; {detail}"
    ]
