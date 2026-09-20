#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Verify Carrot Master startup funding and runner boundaries."""

from __future__ import annotations

import ast
import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
RUNNER = SAVE_DIRECTORY / "run_goal.py"
sys.path.insert(0, str(SAVE_DIRECTORY))

import goals as polyculture  # noqa: E402


class Entities:
    Carrot = "Carrot"
    Grass = "Grass"
    Bush = "Bush"
    Tree = "Tree"


class Items:
    Hay = "Hay"
    Wood = "Wood"
    Carrot = "Carrot"


def install_cost_simulator(inventory: dict[str, int]) -> None:
    polyculture.Entities = Entities
    polyculture.Items = Items
    polyculture.get_primary_positions = lambda _world_size, _mode: [(3, 3), (11, 3)]
    polyculture.max_drones = lambda: 2
    polyculture.get_cost = lambda entity: {
        Entities.Carrot: {Items.Hay: 1},
        Entities.Grass: {},
        Entities.Bush: {},
        Entities.Tree: {Items.Wood: 1},
    }[entity]
    polyculture.num_items = lambda item: inventory.get(item, 0)
    polyculture.quick_print = lambda _message: None


def test_startup_requirement_uses_worst_dynamic_companion() -> None:
    inventory = {Items.Hay: 6, Items.Wood: 2}
    install_cost_simulator(inventory)

    required = polyculture.get_carrot_startup_requirements(32)
    if required != {Items.Hay: 6, Items.Wood: 2}:
        raise AssertionError(f"startup budget was not worst-case bounded: {required}")
    if not polyculture.can_fund_carrot_startup(32):
        raise AssertionError("exact startup budget was rejected")

    messages = []
    polyculture.quick_print = messages.append
    inventory[Items.Wood] = 1
    if polyculture.can_fund_carrot_startup(32):
        raise AssertionError("underfunded startup batch was accepted")
    if len(messages) != 1 or "item=Wood" not in messages[0]:
        raise AssertionError(f"Carrot startup shortage omitted its item: {messages}")


def test_transaction_requirement_covers_every_live_cost_item() -> None:
    install_cost_simulator({})
    requirements = polyculture.get_carrot_transaction_requirements(
        {Items.Hay: 1, Items.Wood: 2},
        [
            {},
            {Items.Hay: 3},
            {Items.Wood: 4},
        ],
    )
    if requirements != {Items.Hay: 4, Items.Wood: 6}:
        raise AssertionError(f"transaction costs omitted an input: {requirements}")


def test_startup_requirement_includes_live_carrot_seed_cost() -> None:
    inventory = {}
    polyculture.Entities = Entities
    polyculture.Items = Items
    polyculture.get_primary_positions = lambda _world_size, _mode: [(3, 3)]
    polyculture.max_drones = lambda: 1
    polyculture.get_cost = lambda entity: {
        Entities.Carrot: {Items.Hay: 1, Items.Carrot: 2},
        Entities.Grass: {},
        Entities.Bush: {},
        Entities.Tree: {Items.Wood: 1},
    }[entity]
    polyculture.num_items = lambda item: inventory.get(item, 0)

    required = polyculture.get_carrot_startup_requirements(32)
    if required != {Items.Hay: 3, Items.Carrot: 6, Items.Wood: 1}:
        raise AssertionError(f"live Carrot seed cost was omitted: {required}")


def test_hay_startup_uses_shared_live_cost_aggregation() -> None:
    inventory = {Items.Hay: 2, Items.Wood: 2}
    install_cost_simulator(inventory)

    required = polyculture.get_hay_startup_requirements(32)
    if required != {Items.Hay: 2, Items.Wood: 2}:
        raise AssertionError(f"Hay startup cost did not use shared aggregation: {required}")
    if not polyculture.can_fund_hay_startup(32):
        raise AssertionError("exact Hay startup inventory was rejected")

    messages = []
    polyculture.quick_print = messages.append
    inventory[Items.Hay] = 1
    if polyculture.can_fund_hay_startup(32):
        raise AssertionError("underfunded Hay startup inventory was accepted")
    if len(messages) != 1 or "item=Hay" not in messages[0]:
        raise AssertionError(f"Hay startup shortage omitted its item: {messages}")


def test_goal_runner_selects_carrot_master() -> None:
    tree = ast.parse(RUNNER.read_text())
    imports = {
        (node.module, alias.name)
        for node in tree.body
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }
    expected_imports = {
        ("goals", "CARROT_MASTER"),
        ("goals", "DINOSAUR_MASTER"),
        ("goals", "HEALER"),
        ("goals", "MAZE_MASTER"),
        ("goals", "MAZE_PLACEMENT_PROBE"),
        ("goals", "TOP_HAT"),
        ("goals", "HAY_MASTER"),
        ("goals", "run_goal"),
    }
    if imports != expected_imports:
        raise AssertionError(f"Carrot runner imports changed: {imports}")

    goal_calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "run_goal"
    ]
    if len(goal_calls) != 1 or not goal_calls[0].args:
        raise AssertionError("Goal runner must invoke the dispatcher once")
    if not isinstance(goal_calls[0].args[0], ast.Name):
        raise AssertionError("Goal runner did not pass its selector")
    if goal_calls[0].args[0].id != "GOAL":
        raise AssertionError("Goal runner did not pass GOAL")
    if "GOAL = CARROT_MASTER" not in RUNNER.read_text():
        raise AssertionError("Goal runner default changed from Carrot Master")


def main() -> None:
    test_startup_requirement_uses_worst_dynamic_companion()
    test_transaction_requirement_covers_every_live_cost_item()
    test_startup_requirement_includes_live_carrot_seed_cost()
    test_hay_startup_uses_shared_live_cost_aggregation()
    test_goal_runner_selects_carrot_master()
    print("Passed Carrot Master startup budget, mode, preflight, and runner tests")


if __name__ == "__main__":
    main()
