#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Verify the consolidated goal entry point and controller boundary."""

from __future__ import annotations

import ast
import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import goals  # noqa: E402,F401


def test_goal_runner_only_delegates_to_dispatcher() -> None:
    source = (SAVE_DIRECTORY / "run_goal.py").read_text()
    tree = ast.parse(source)

    imports = []
    calls = []
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            imports.append((node.module, [alias.name for alias in node.names]))
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            calls.append(node.value)

    if imports != [
        ("goals", ["CARROT_MASTER"]),
        ("goals", ["DINOSAUR_MASTER"]),
        ("goals", ["HEALER"]),
        ("goals", ["MAZE_MASTER"]),
        ("goals", ["MAZE_PLACEMENT_PROBE"]),
        ("goals", ["TOP_HAT"]),
        ("goals", ["HAY_MASTER"]),
        ("goals", ["run_goal"]),
    ]:
        raise AssertionError(f"Goal runner imports changed: {imports}")

    if len(calls) != 1:
        raise AssertionError("Goal runner performed unexpected executable work")

    call = calls[0]
    if not isinstance(call.func, ast.Name) or call.func.id != "run_goal":
        raise AssertionError("Goal runner did not invoke the dispatcher")

    if len(call.args) != 1 or call.keywords:
        raise AssertionError("Goal runner passed unexpected dispatcher arguments")
    if not isinstance(call.args[0], ast.Name) or call.args[0].id != "GOAL":
        raise AssertionError("Goal runner did not pass GOAL")


def test_controller_has_no_runner_imports() -> None:
    source = (SAVE_DIRECTORY / "goals.py").read_text()
    tree = ast.parse(source)

    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module is not None:
            if node.module.startswith("run_"):
                raise AssertionError("Top Hat controller imported an executable runner")


def main() -> None:
    test_goal_runner_only_delegates_to_dispatcher()
    test_controller_has_no_runner_imports()
    print("Passed Top Hat entry-point and import-boundary tests")


if __name__ == "__main__":
    main()
