#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Verify Maze Master strategy delegation and throughput diagnostics."""

from __future__ import annotations

import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import goals  # noqa: E402


class Items:
    Gold = "Gold"


def test_runner_delegates_parallel_workers_and_reports_delta() -> None:
    goals.Items = Items
    events = []
    messages = []
    goals.start_item_measurement = lambda item: events.append(("item", item)) or 4
    goals.start_time_measurement = lambda: events.append("time") or 10
    goals.run_maze_workers = lambda: events.append("workers") or False
    goals.get_item_delta = lambda item, starting: events.append(("delta", item, starting)) or 12
    goals.get_elapsed_time = lambda starting: events.append(("elapsed", starting)) or 30
    goals.get_items_per_minute = lambda delta, elapsed: (delta, elapsed)
    goals.quick_print = messages.append

    if goals.run_maze_master():
        raise AssertionError("failed Maze worker run reported success")
    if events != [
        ("item", Items.Gold),
        "time",
        "workers",
        ("delta", Items.Gold, 4),
        ("elapsed", 10),
    ]:
        raise AssertionError(f"Maze strategy setup changed: {events}")
    expected = "Maze achievement workers stopped after 12 gold and 30 seconds at (12, 30) gold/min"
    if messages != [expected]:
        raise AssertionError(f"Maze throughput diagnostic changed: {messages}")


def main() -> None:
    test_runner_delegates_parallel_workers_and_reports_delta()
    print("Passed Maze Master strategy delegation and throughput tests")


if __name__ == "__main__":
    main()
