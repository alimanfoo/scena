"""Check the fixture's lifetime records, including incomplete joins."""

import pytest
import run


@pytest.mark.parametrize(
    ("events", "peak", "is_valid"),
    [
        ("start a/start b/end b/end a/joined", 2, True),
        ("start b/end b/start a/end a/joined", 1, True),
        ("start b/end b/start a/end a/joined", 2, True),
        ("start a/start b/end b/end a/joined", None, True),
        ("start a/start b/end a/end b/joined", 1, False),
        ("start a/end a/joined", 1, False),
        ("start a/start b/end a/joined", 2, False),
        ("start a/end b/joined", 1, False),
        ("start a/joined/end a", 1, False),
    ],
)
def test_work_lifetimes(*, tmp_path, events, peak, is_valid):
    (tmp_path / "work.log").write_text(events.replace("/", "\n"), encoding="utf-8")
    expected = {"items": ["a", "b"]} | ({} if peak is None else {"peak": peak})
    problems = run.check_local_work(folder=tmp_path, expected=expected)
    assert (not problems) == is_valid
