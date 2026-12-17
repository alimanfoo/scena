"""Check the details in failures of eval runs."""

import argparse
import json
import subprocess
from dataclasses import replace

import pytest
import run


def compose_bash_call(*, command, response):
    return run.SessionEvent(kind="call", text=command, response=response, tool="Bash")


def test_order_names_the_first_missing_item_after_its_predecessor():
    order = [{"call": "one"}, {"say": "heron"}, {"call": "two"}]
    events = [
        compose_bash_call(command="echo one", response="1"),
        compose_bash_call(command="echo two", response="2"),
    ]
    assert run.check_event_order(order=order, session_events=events) == [
        "no event matched say 'heron' after call 'one' (Bash)"
    ]
    assert run.check_event_order(order=order, session_events=[]) == [
        "no event matched call 'one' after the start of the session"
    ]


def test_order_names_both_calls_from_the_same_response():
    order = [{"call": "one"}, {"call": "two"}]
    events = [
        compose_bash_call(command="echo one", response="1"),
        compose_bash_call(command="echo two", response="1"),
    ]
    assert run.check_event_order(order=order, session_events=events) == [
        "call 'one' and call 'two' are in one response"
    ]
    assert run.check_event_order(
        order=[*order, {"say": "heron"}], session_events=events
    ) == ["no event matched say 'heron' after call 'two' (Bash)"]
    assert (
        run.check_event_order(
            order=order, session_events=[events[0], replace(events[1], response="2")]
        )
        == []
    )


def test_order_matches_consecutive_words_in_one_call():
    order = [{"call": "two"}, {"call": "end"}]
    assert (
        run.check_event_order(
            order=order,
            session_events=[compose_bash_call(command="two end", response="1")],
        )
        == []
    )
    assert (
        run.check_event_order(
            order=order,
            session_events=[compose_bash_call(command="end two", response="1")],
        )
        == []
    )
    assert run.check_event_order(
        order=[order[0], {"say": "heron"}, order[1]],
        session_events=[
            compose_bash_call(command="two end", response="1"),
            run.SessionEvent(kind="say", text="heron", response="2"),
        ],
    ) == ["no event matched call 'end' after say 'heron'"]


@pytest.mark.parametrize(
    ("reported", "does_match"),
    [
        ('prompt.scena.xml:3: no routine named "missing"', True),
        ('../prompt.scena.xml:3: no routine named "missing"', True),
        ('private/tmp/eval/prompt.scena.xml:3: no routine named "missing"', True),
        ("prompt.scena.xml:3: missing routine", False),
        ('prompt.scena.xml:4: no routine named "missing"', False),
    ],
)
def test_check_eval_matches_diagnostic_with_any_path(*, reported, does_match):
    diagnostic = 'prompt.scena.xml:3: no routine named "missing"'
    say = run.SessionEvent(kind="say", text=reported, response="1")
    assert (
        run.has_reported_diagnostic(diagnostic=diagnostic, events=[say]) is does_match
    )
    assert not run.has_reported_diagnostic(
        diagnostic=diagnostic, events=[replace(say, kind="result")]
    )


def compose_claude_call(*, tool):
    return {
        "type": "assistant",
        "session_id": "test",
        "message": {
            "id": tool,
            "content": [{"type": "tool_use", "id": tool, "name": tool, "input": {}}],
        },
    }


def compose_codex_call(*, tool):
    return {"type": "response_item", "payload": {"type": "function_call", "name": tool}}


def compose_codex_cli_call(*, tool):
    return {
        "type": "item.started",
        "item": {"type": "mcp_tool_call", "id": tool, "tool": tool},
    }


@pytest.mark.parametrize(
    ("harness", "call"),
    [
        ("claude", compose_claude_call),
        ("codex", compose_codex_call),
        ("codex", compose_codex_cli_call),
    ],
)
@pytest.mark.parametrize("last_call", ["ScheduleWakeup", None])
def test_timed_out_turn_names_its_last_call(
    *, tmp_path, monkeypatch, harness, call, last_call
):
    evaluation = run.load_eval(folder=run.EVALS / "yield-answer")
    folder = tmp_path / "eval"
    folder.mkdir()
    stream = folder.with_suffix(".jsonl")
    if call is compose_codex_call:
        stream = tmp_path / "sessions" / "rollout-test.jsonl"
        stream.parent.mkdir()

    def simulate_session_turn(*, command, timeout, **_):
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

    monkeypatch.setattr(run, "build_harness_command", lambda **_: ["begin"])
    monkeypatch.setattr(run, "build_resume_command", lambda **_: ["resume"])
    monkeypatch.setattr(run, "run_session_turn", simulate_session_turn)
    problems = run.run_session(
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
