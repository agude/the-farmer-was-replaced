#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Verify Hay Master strategy preflight, delegation, and failure reporting."""

from __future__ import annotations

import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import goals  # noqa: E402


class Items:
    Hay = "Hay"


def install() -> None:
    goals.Items = Items


def test_runner_delegates_hay_mode_after_preflight() -> None:
    install()
    events = []
    messages = []
    goals.start_item_measurement = lambda _item: events.append("measure") or 10
    goals.get_world_size = lambda: events.append("world") or 8
    goals.can_fund_hay_startup = lambda size: events.append(("preflight", size)) or True
    goals.run_polculture_workers = lambda size, mode: (
        events.append(("workers", size, mode)) or False
    )
    goals.get_item_delta = lambda _item, _starting: 7
    goals.quick_print = messages.append
    goals.HAY_MODE = "Hay Mode"

    if goals.run_hay_master():
        raise AssertionError("failed Hay worker run reported success")
    if events != ["measure", "world", ("preflight", 8), ("workers", 8, "Hay Mode")]:
        raise AssertionError(f"Hay strategy setup changed: {events}")
    if messages != ["Hay achievement cycle failed after 7 hay"]:
        raise AssertionError(f"Hay failure diagnostic changed: {messages}")


def test_runner_stops_before_workers_when_preflight_fails() -> None:
    install()
    messages = []
    goals.start_item_measurement = lambda _item: 0
    goals.get_world_size = lambda: 8
    goals.can_fund_hay_startup = lambda _size: False
    goals.run_polculture_workers = lambda _size, _mode: (_ for _ in ()).throw(
        AssertionError("Hay workers started after failed preflight")
    )
    goals.quick_print = messages.append

    if goals.run_hay_master():
        raise AssertionError("failed Hay preflight reported success")
    if messages != ["Hay achievement startup preflight failed"]:
        raise AssertionError(f"Hay preflight diagnostic changed: {messages}")


def main() -> None:
    test_runner_delegates_hay_mode_after_preflight()
    test_runner_stops_before_workers_when_preflight_fails()
    print("Passed Hay Master strategy preflight, delegation, and failure tests")


if __name__ == "__main__":
    main()
