"""Check exact messages and one-word continuation markers in eval traces."""

import pytest
import run


@pytest.mark.parametrize(
    ("message", "matches"),
    [
        ("Meanwhile.", True),
        ("Meanwhile...", True),
        ("Meanwhile…", True),
        ("Meanwhile we wait…", False),
    ],
)
def test_callback_marker(*, message: str, matches: bool) -> None:
    """Accept punctuation and case without accepting longer messages."""
    evaluation = run.load(folder=run.EVALS / "callback-after-return", harness="claude")
    submit = run.Event(kind="child", text="submit", response="1")
    say = run.Event(kind="say", text=message, response="2")
    assert (not run.disorder(order=evaluation.order, trace_events=[submit, say])) == (
        matches
    )
    assert run.disorder(order=evaluation.order, trace_events=[say, submit])
    assert not run.matches(item={"say": "meanwhile"}, event=say)
