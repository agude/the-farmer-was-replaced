#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Verify the configurable reset runner's simulation modes."""

from __future__ import annotations

import ast
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
RUNNER = SAVE_DIRECTORY / "run_reset.py"


def get_source() -> str:
    return RUNNER.read_text()


def test_runner_exposes_one_simulation_configuration() -> None:
    source = get_source()
    tree = ast.parse(source)
    assignments = {
        statement.targets[0].id: statement.value
        for statement in tree.body
        if isinstance(statement, ast.Assign)
        and len(statement.targets) == 1
        and isinstance(statement.targets[0], ast.Name)
    }
    for name in ("MODE", "SIMULATION_SEED", "SPEEDUP"):
        if name not in assignments:
            raise AssertionError(f"reset runner omitted configurable {name}")
    seeds = assignments.get("SIMULATION_SEEDS")
    if not isinstance(seeds, ast.List) or [element.value for element in seeds.elts] != list(
        range(1, 11)
    ):
        raise AssertionError("reset runner does not expose seeds 1 through 10")


def test_runner_uses_one_reset_file_for_both_simulation_modes() -> None:
    source = get_source()
    tree = ast.parse(source)
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "simulate"
    ]
    if len(calls) != 2:
        raise AssertionError("reset runner lost one of its simulation modes")
    for call in calls:
        if not isinstance(call.args[0], ast.Name) or call.args[0].id != "RESET_FILE":
            raise AssertionError("simulation mode does not use RESET_FILE")
        if len(call.args) != 6:
            raise AssertionError("simulation mode changed simulate arguments")


def test_runner_has_guarded_leaderboard_and_unsupported_branches() -> None:
    source = get_source()
    tree = ast.parse(source)
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "leaderboard_run"
    ]
    if len(calls) != 1:
        raise AssertionError("reset runner must have one leaderboard branch")
    if "Unsupported reset mode" not in source:
        raise AssertionError("reset runner does not diagnose unsupported modes")
    if "reset_progression" not in source:
        raise AssertionError("reset runner lost the reset program filename")
    if "import reset_progression" in source or "from reset_progression" in source:
        raise AssertionError("reset runner imports the reset program")


def main() -> None:
    test_runner_exposes_one_simulation_configuration()
    test_runner_uses_one_reset_file_for_both_simulation_modes()
    test_runner_has_guarded_leaderboard_and_unsupported_branches()
    print("Passed configurable reset simulation and leaderboard runner tests")


if __name__ == "__main__":
    main()
