"""Exercise --show on recorded Claude Code and Codex excerpts.

The excerpts retain the harness's message, tool call and result shapes.
Local paths and the child identifier in standalone and embedded child
logs are replaced.
"""

import subprocess
import sys
from pathlib import Path

import pytest
import run

FIXTURES = Path(__file__).with_name("fixtures")


@pytest.mark.parametrize(
    ("log", "expected"),
    [
        (
            "claude.jsonl",
            [
                'Subagent child called Read: {"file_path": "/eval/stamp.scena.xml"}',
                "Subagent child | Read result: 1 <?xml",
                'Subagent child called Bash: {"command": "echo during >> log.txt',
                "Subagent child | Bash result: before during\n",
                'Agent called Bash: {"command": "echo after >> log.txt',
                "Agent | Bash result: before during after\n",
                "Agent: `log.txt` now contains `before`, `during` and `after`",
            ],
        ),
        (
            "codex.log.jsonl",
            [
                "Agent: I\u2019ll use the scena:play skill",
                'tools.exec_command({cmd:"cat prompt.scena.xml"',
                "Agent | exec result: Script completed",
                'Agent called wait_agent: {"timeout_ms":60000}\n',
                'Agent | wait_agent result: {"message":"Wait completed."',
                "Subagent /root/red: Execution failed:",
            ],
        ),
        (
            "codex.child.log.jsonl",
            [
                "Subagent child: I\u2019ll use the scena:play skill",
                "Subagent child called exec:",
                "Subagent child | exec result:",
                "Subagent child: wren\n",
            ],
        ),
    ],
)
def test_show_prints_a_conversation(*, log, expected):
    result = subprocess.run(
        [sys.executable, run.__file__, "--show", str(FIXTURES / log)],
        check=True,
        capture_output=True,
        text=True,
        cwd=FIXTURES,
    )
    positions = [result.stdout.index(text) for text in expected]
    assert positions == sorted(positions)
    assert "…\n" in result.stdout
