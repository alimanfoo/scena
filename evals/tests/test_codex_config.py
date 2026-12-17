"""Check the settings that Codex takes from the runner's Codex home."""

import argparse
import tomllib

import pytest
import run


@pytest.mark.parametrize("skill", ["play", "author", "check"])
def test_config_sets_the_model_effort_and_sandbox(*, skill, monkeypatch):
    monkeypatch.setattr(run, "find_uv_cache", lambda: "/cache/uv")
    expected = {
        "model": "m",
        "model_reasoning_effort": "low",
        "sandbox_mode": "workspace-write",
    }
    if skill in ("author", "check"):
        expected["sandbox_workspace_write"] = {
            "network_access": True,
            "writable_roots": ["/cache/uv"],
        }
    config = run.build_codex_config(model="m", effort="low", skill=skill)
    assert tomllib.loads(config) == expected


def test_commands_use_no_deprecated_option():
    args = argparse.Namespace(harness="codex", model="m", effort="low")
    for command in [
        run.build_harness_command(
            args=args, skill="author", arguments="prompt.scena.xml"
        ),
        run.build_resume_command(args=args, identity="thread", reply="yes"),
    ]:
        assert not {"-c", "--config"} & set(command)
