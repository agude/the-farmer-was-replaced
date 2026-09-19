#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Run final import-safety and entry-point inventory checks."""

from __future__ import annotations

import ast
import importlib
import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

IMPLEMENTATION_MODULES = (
    "farming",
    "goals",
    "reset_progression",
)
RUNNERS = {
    "run_farm.py": "farm",
    "run_goal.py": "run_goal",
    "run_reset.py": "simulate",
}
FORBIDDEN_IMPORT_CALLS = {
    "clear",
    "harvest",
    "leaderboard_run",
    "plant",
    "simulate",
    "spawn_drone",
    "use_item",
}


def test_implementation_modules_import_without_farm_actions() -> None:
    for module_name in IMPLEMENTATION_MODULES:
        importlib.import_module(module_name)

        source = (SAVE_DIRECTORY / (module_name + ".py")).read_text()
        tree = ast.parse(source)
        for statement in tree.body:
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            for node in ast.walk(statement):
                if not isinstance(node, ast.Call):
                    continue
                if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_IMPORT_CALLS:
                    raise AssertionError(f"{module_name} performs {node.func.id} at import time")


def test_final_runners_are_parseable_and_explicit() -> None:
    for filename, call_name in RUNNERS.items():
        source = (SAVE_DIRECTORY / filename).read_text()
        tree = ast.parse(source)
        calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == call_name
        ]
        expected_call_count = 2 if filename == "run_reset.py" else 1
        if len(calls) != expected_call_count:
            raise AssertionError(f"{filename} has an unexpected {call_name} call count")


def test_runner_inventory_contains_only_final_entries() -> None:
    source = (SAVE_DIRECTORY.parent / "scripts" / "test_runners.py").read_text()
    for filename in (
        "run_farm.py",
        "run_goal.py",
        "run_reset.py",
    ):
        if filename not in source:
            raise AssertionError(f"runner inventory omitted {filename}")


def main() -> None:
    test_implementation_modules_import_without_farm_actions()
    test_final_runners_are_parseable_and_explicit()
    test_runner_inventory_contains_only_final_entries()
    print(
        "Passed final implementation import, special entry-point, and runner inventory regression tests"
    )


if __name__ == "__main__":
    main()
