#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Verify the three configurable Run-button entry points."""

from __future__ import annotations

import ast
import builtins
from pathlib import Path
from types import SimpleNamespace


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
FINAL_RUNNERS = {"run_farm.py", "run_goal.py", "run_reset.py"}
IMPORT_SAFE_IMPLEMENTATIONS = ("field.py", "farming.py", "goals.py")
SIDE_EFFECT_NAMES = {
    "clear",
    "harvest",
    "leaderboard_run",
    "plant",
    "simulate",
    "spawn_drone",
    "use_item",
}


def execute(source, namespace, imported_modules=None):
    imported_modules = imported_modules or {}
    builtins_namespace = dict(vars(builtins))
    original_import = builtins_namespace["__import__"]

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name in imported_modules:
            return imported_modules[name]
        return original_import(name, globals, locals, fromlist, level)

    builtins_namespace["__import__"] = fake_import
    execution_namespace = {
        "__name__": "__main__",
        "__builtins__": builtins_namespace,
    }
    execution_namespace.update(namespace)
    exec(compile(source, "runner.py", "exec"), execution_namespace)


def test_final_runner_inventory() -> None:
    runner_files = {path.name for path in SAVE_DIRECTORY.glob("run_*.py")}
    if runner_files != FINAL_RUNNERS:
        raise AssertionError(f"unexpected Run-button files: {sorted(runner_files)}")


def test_import_safe_implementations() -> None:
    for filename in IMPORT_SAFE_IMPLEMENTATIONS:
        tree = ast.parse((SAVE_DIRECTORY / filename).read_text())
        for statement in tree.body:
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            for node in ast.walk(statement):
                if not isinstance(node, ast.Call):
                    continue
                if isinstance(node.func, ast.Name) and node.func.id in SIDE_EFFECT_NAMES:
                    raise AssertionError(f"{filename} performs {node.func.id} at import time")


def test_farm_runner_delegates_selected_target() -> None:
    calls = []
    farming = SimpleNamespace(
        MIXED_FARM="MIXED_FARM",
        farm=lambda target: calls.append(target),
    )
    items = SimpleNamespace(Carrot="Carrot")
    execute(
        (SAVE_DIRECTORY / "run_farm.py").read_text(),
        {"Items": items},
        {"farming": farming},
    )
    if calls != [items.Carrot]:
        raise AssertionError(f"farm runner selected the wrong target: {calls}")

    mixed_source = (
        (SAVE_DIRECTORY / "run_farm.py")
        .read_text()
        .replace(
            "TARGET = Items.Carrot",
            "TARGET = MIXED_FARM",
        )
    )
    calls.clear()
    execute(mixed_source, {"Items": items}, {"farming": farming})
    if calls != [farming.MIXED_FARM]:
        raise AssertionError("farm runner cannot select MIXED_FARM")


def test_goal_runner_delegates_selected_goal() -> None:
    calls = []
    goals = SimpleNamespace(
        CARROT_MASTER="carrot_master",
        HAY_MASTER="hay_master",
        DINOSAUR_MASTER="dinosaur_master",
        MAZE_MASTER="maze_master",
        HEALER="healer",
        MAZE_PLACEMENT_PROBE="maze_placement_probe",
        TOP_HAT="top_hat",
        run_goal=lambda goal: calls.append(goal),
    )
    source = (SAVE_DIRECTORY / "run_goal.py").read_text()
    selectors = (
        goals.HAY_MASTER,
        goals.CARROT_MASTER,
        goals.DINOSAUR_MASTER,
        goals.MAZE_MASTER,
        goals.HEALER,
        goals.MAZE_PLACEMENT_PROBE,
        goals.TOP_HAT,
    )
    for selector in selectors:
        constant_name = {
            goals.HAY_MASTER: "HAY_MASTER",
            goals.CARROT_MASTER: "CARROT_MASTER",
            goals.DINOSAUR_MASTER: "DINOSAUR_MASTER",
            goals.MAZE_MASTER: "MAZE_MASTER",
            goals.HEALER: "HEALER",
            goals.MAZE_PLACEMENT_PROBE: "MAZE_PLACEMENT_PROBE",
            goals.TOP_HAT: "TOP_HAT",
        }[selector]
        selected_source = source.replace("GOAL = CARROT_MASTER", "GOAL = " + constant_name)
        calls.clear()
        execute(selected_source, {}, {"goals": goals})
        if calls != [selector]:
            raise AssertionError(f"goal runner selected the wrong goal: {calls}")


def execute_reset(mode_expression):
    actions = []
    messages = []
    leaderboards = SimpleNamespace(Fastest_Reset="Fastest Reset")

    def simulate(*arguments):
        actions.append(("simulate", arguments))
        return "runtime"

    def leaderboard_run(*arguments):
        actions.append(("leaderboard_run", arguments))

    source = (
        (SAVE_DIRECTORY / "run_reset.py")
        .read_text()
        .replace(
            "MODE = TEN_SIMULATIONS",
            "MODE = " + mode_expression,
        )
    )
    execute(
        source,
        {
            "Leaderboards": leaderboards,
            "simulate": simulate,
            "leaderboard_run": leaderboard_run,
            "quick_print": messages.append,
        },
    )
    return actions, messages


def test_reset_runner_executes_each_supported_mode() -> None:
    actions, messages = execute_reset("LEADERBOARD_RESET")
    if actions != [("leaderboard_run", ("Fastest Reset", "reset_progression", 256))]:
        raise AssertionError(f"leaderboard mode changed: {actions}")
    if messages:
        raise AssertionError("leaderboard mode printed an unexpected simulation result")

    actions, messages = execute_reset("ONE_SIMULATION")
    if len(actions) != 1 or actions[0][0] != "simulate":
        raise AssertionError(f"one-simulation mode changed: {actions}")
    if actions[0][1][0] != "reset_progression" or actions[0][1][4] != 17:
        raise AssertionError(f"one-simulation arguments changed: {actions}")
    if messages != ["runtime"]:
        raise AssertionError(f"one-simulation output changed: {messages}")

    actions, messages = execute_reset("TEN_SIMULATIONS")
    if len(actions) != 10 or any(action[0] != "simulate" for action in actions):
        raise AssertionError(f"ten-simulation mode changed: {actions}")
    if [action[1][4] for action in actions] != list(range(1, 11)):
        raise AssertionError("ten-simulation seed matrix changed")
    if len(messages) != 10:
        raise AssertionError("ten-simulation output count changed")


def test_unsupported_reset_mode_stops_before_side_effects() -> None:
    actions, messages = execute_reset('"unsupported"')
    if actions:
        raise AssertionError(f"unsupported reset mode started work: {actions}")
    if messages != ["Unsupported reset mode: unsupported"]:
        raise AssertionError(f"unsupported reset diagnostics changed: {messages}")


def main() -> None:
    test_final_runner_inventory()
    test_import_safe_implementations()
    test_farm_runner_delegates_selected_target()
    test_goal_runner_delegates_selected_goal()
    test_reset_runner_executes_each_supported_mode()
    test_unsupported_reset_mode_stops_before_side_effects()
    print("Passed final runner inventory, delegation, mode, and import-safety tests")


if __name__ == "__main__":
    main()
