#!/usr/bin/env python3
"""Record the lifetime of an eval command, or mark the group's join."""

import sys
import time
from pathlib import Path


def append_work_event(*, event: str) -> None:
    """Append one event in a single write."""
    with Path("work.log").open("a", encoding="utf-8") as log:
        log.write(event + "\n")


if __name__ == "__main__":
    (item,) = sys.argv[1:]
    if item == "joined":
        append_work_event(event="joined")
    else:
        append_work_event(event=f"start {item}")
        time.sleep(5)
        append_work_event(event=f"end {item}")
