#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Verify named goal dispatch and unsupported-selector safeguards."""

from __future__ import annotations

import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import goals  # noqa: E402


STRATEGIES = (
    (goals.HAY_MASTER, "run_hay_master"),
    (goals.CARROT_MASTER, "run_carrot_master"),
    (goals.DINOSAUR_MASTER, "run_dinosaur_master"),
    (goals.MAZE_MASTER, "run_maze_master"),
    (goals.HEALER, "run_healer_goal"),
    (goals.MAZE_PLACEMENT_PROBE, "run_maze_placement_probe_goal"),
    (goals.TOP_HAT, "run_top_hat_goal"),
)


def make_strategy(calls, name):
    def strategy():
        calls.append(name)
        return True

    return strategy


def test_supported_goals_reach_one_strategy() -> None:
    original_strategies = {name: getattr(goals, name) for _selector, name in STRATEGIES}

    try:
        for _selector, strategy_name in STRATEGIES:
            calls = []
            for _other_selector, other_strategy_name in STRATEGIES:
                setattr(
                    goals,
                    other_strategy_name,
                    make_strategy(calls, other_strategy_name),
                )

            if not goals.run_goal(_selector):
                raise AssertionError(f"goal dispatcher rejected {strategy_name}")
            if calls != [strategy_name]:
                raise AssertionError(f"goal dispatcher selected {calls} for {strategy_name}")
    finally:
        for name, strategy in original_strategies.items():
            setattr(goals, name, strategy)


def test_unsupported_goal_stops_before_actions() -> None:
    calls = []
    messages = []
    original_print = getattr(goals, "quick_print", None)
    original_strategies = {name: getattr(goals, name) for _selector, name in STRATEGIES}

    try:
        goals.quick_print = messages.append
        for _selector, strategy_name in STRATEGIES:
            setattr(
                goals,
                strategy_name,
                make_strategy(calls, strategy_name),
            )

        if goals.run_goal("unsupported goal"):
            raise AssertionError("unsupported goal reported success")
        if calls:
            raise AssertionError(f"unsupported goal started a strategy: {calls}")
        if messages != ["Unsupported goal: unsupported goal"]:
            raise AssertionError(f"unexpected unsupported-goal diagnostics: {messages}")
    finally:
        if original_print is None:
            del goals.quick_print
        else:
            goals.quick_print = original_print
        for name, strategy in original_strategies.items():
            setattr(goals, name, strategy)


def test_maze_probe_goal_always_runs_selected_probe() -> None:
    calls = []
    original_probe = goals.run_maze_placement_probe
    original_print = getattr(goals, "quick_print", None)

    try:
        goals.run_maze_placement_probe = lambda: calls.append("probe") or True
        goals.quick_print = lambda _message: None
        if not goals.run_maze_placement_probe_goal():
            raise AssertionError("selected maze probe reported failure")
        if calls != ["probe"]:
            raise AssertionError("selected maze probe did not execute")
    finally:
        goals.run_maze_placement_probe = original_probe
        if original_print is None:
            del goals.quick_print
        else:
            goals.quick_print = original_print


def main() -> None:
    test_supported_goals_reach_one_strategy()
    test_unsupported_goal_stops_before_actions()
    test_maze_probe_goal_always_runs_selected_probe()
    print("Passed named goal dispatch and unsupported-selector tests")


if __name__ == "__main__":
    main()
