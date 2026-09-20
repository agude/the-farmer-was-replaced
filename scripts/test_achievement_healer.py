#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise the finite Healer operation against modeled field states."""

from __future__ import annotations

import ast
import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import goals  # noqa: E402


class Entities:
    Grass = "Grass"
    Tree = "Tree"


class Grounds:
    Grassland = "Grassland"
    Soil = "Soil"


class Items:
    Fertilizer = "Fertilizer"
    Weird_Substance = "Weird Substance"


class HealerSimulator:
    def __init__(self, ground: str, entity: str | None, all_grass: bool = False) -> None:
        self.world_size = 3
        self.position = (1, 1)
        self.grounds = {(1, 1): ground}
        self.entities = {}
        if all_grass:
            for x in range(self.world_size):
                for y in range(self.world_size):
                    self.entities[(x, y)] = Entities.Grass
        elif entity is not None:
            self.entities[self.position] = entity
        self.infected = set()
        self.inventory = {
            Items.Fertilizer: 1,
            Items.Weird_Substance: 1,
        }
        self.events: list[object] = []

    def install(self) -> None:
        goals.East = "East"
        goals.West = "West"
        goals.North = "North"
        goals.South = "South"
        goals.Entities = Entities
        goals.Grounds = Grounds
        goals.Items = Items
        goals.get_world_size = lambda: self.world_size
        goals.move = self.move
        goals.get_entity_type = self.get_entity_type
        goals.get_ground_type = self.get_ground_type
        goals.till = self.till
        goals.harvest = self.harvest
        goals.plant = self.plant
        goals.num_items = lambda item: self.inventory[item]
        goals.use_item = self.use_item
        goals.quick_print = self.quick_print

    def move(self, direction: str) -> bool:
        x, y = self.position
        if direction == "East":
            x = (x + 1) % self.world_size
        elif direction == "West":
            x = (x - 1) % self.world_size
        elif direction == "North":
            y = (y + 1) % self.world_size
        else:
            y = (y - 1) % self.world_size
        self.position = (x, y)
        return True

    def get_entity_type(self):
        return self.entities.get(self.position)

    def get_ground_type(self):
        return self.grounds.get(self.position, Grounds.Grassland)

    def till(self) -> None:
        self.events.append("till")
        self.grounds[self.position] = Grounds.Grassland

    def harvest(self) -> bool:
        self.events.append("harvest")
        if self.get_entity_type() is None:
            return False
        self.entities.pop(self.position)
        self.infected.discard(self.position)
        return True

    def plant(self, entity: str) -> bool:
        self.events.append("plant")
        if self.get_ground_type() != Grounds.Grassland or self.get_entity_type() is not None:
            return False
        self.entities[self.position] = entity
        return True

    def use_item(self, item: str) -> bool:
        self.events.append(("use_item", item))
        if self.inventory[item] <= 0:
            return False
        if self.get_entity_type() is None:
            return False
        self.inventory[item] -= 1
        if item == Items.Fertilizer:
            self.infected.add(self.position)
        elif self.position in self.infected:
            self.infected.remove(self.position)
        else:
            self.infected.add(self.position)
        return True

    def quick_print(self, message: str) -> None:
        self.events.append(message)


def test_soil_tile_is_tilled_before_grass_is_planted() -> None:
    simulator = HealerSimulator(Grounds.Soil, None)
    simulator.install()

    if not goals.prepare_healer_tile():
        raise AssertionError("Soil tile preparation failed")
    if simulator.events != ["till", "plant"]:
        raise AssertionError(f"Soil tile used the wrong setup sequence: {simulator.events}")


def test_grassland_tile_is_planted_without_tilling() -> None:
    simulator = HealerSimulator(Grounds.Grassland, None)
    simulator.install()

    if not goals.prepare_healer_tile():
        raise AssertionError("Grassland tile preparation failed")
    if simulator.events != ["plant"]:
        raise AssertionError(f"Grassland tile was tilled unexpectedly: {simulator.events}")


def test_occupied_tile_is_harvested_before_replacement() -> None:
    simulator = HealerSimulator(Grounds.Grassland, Entities.Tree)
    simulator.install()

    if not goals.prepare_healer_tile():
        raise AssertionError("Occupied tile preparation failed")
    if simulator.events != ["harvest", "plant"]:
        raise AssertionError(f"Occupied tile used the wrong setup sequence: {simulator.events}")


def test_existing_grass_is_reused_and_setup_is_idempotent() -> None:
    simulator = HealerSimulator(Grounds.Grassland, Entities.Grass)
    simulator.install()

    if not goals.prepare_healer_tile():
        raise AssertionError("Existing Grass tile was rejected")
    if not goals.prepare_healer_tile():
        raise AssertionError("Repeated Grass setup was rejected")
    if simulator.events:
        raise AssertionError(f"Existing Grass was modified: {simulator.events}")


def test_all_grass_farm_is_isolated_and_cured() -> None:
    simulator = HealerSimulator(Grounds.Grassland, Entities.Grass, all_grass=True)
    simulator.install()

    if not goals.run_healer():
        raise AssertionError("All-Grass farm did not complete Healer")

    center = (1, 1)
    neighbors = {(0, 1), (2, 1), (1, 0), (1, 2)}
    if simulator.position != center:
        raise AssertionError(f"Healer left the test tile: {simulator.position}")
    if simulator.entities.get(center) != Entities.Grass:
        raise AssertionError("Healer removed its test Grass")
    if any(position in simulator.entities for position in neighbors):
        raise AssertionError("Healer did not clear every adjacent Grass")
    if simulator.infected:
        raise AssertionError(f"Healer left infected plants behind: {simulator.infected}")


def test_resource_preflight_does_not_modify_the_field() -> None:
    simulator = HealerSimulator(Grounds.Soil, None)
    simulator.install()
    simulator.inventory[Items.Fertilizer] = 0

    if goals.run_healer():
        raise AssertionError("Missing Fertilizer reported a successful run")
    if simulator.events != ["Healer failed: Fertilizer is unavailable"]:
        raise AssertionError(f"Resource preflight modified the field: {simulator.events}")


def test_runner_is_a_thin_finite_entry_point() -> None:
    runner = (SAVE_DIRECTORY / "run_goal.py").read_text()
    tree = ast.parse(runner)
    imports = [
        (node.module, [alias.name for alias in node.names])
        for node in tree.body
        if isinstance(node, ast.ImportFrom)
    ]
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
        raise AssertionError(f"Healer runner imports changed: {imports}")
    if any(isinstance(node, (ast.For, ast.AsyncFor, ast.While)) for node in ast.walk(tree)):
        raise AssertionError("Healer runner must be finite")


def test_run_uses_both_curing_items() -> None:
    simulator = HealerSimulator(Grounds.Soil, None)
    simulator.install()

    if not goals.run_healer():
        raise AssertionError("Successful modeled Healer run reported failure")
    expected_events = [
        "till",
        "plant",
        ("use_item", Items.Fertilizer),
        ("use_item", Items.Weird_Substance),
        "Healer complete",
    ]
    if simulator.events != expected_events:
        raise AssertionError(f"Healer used an unexpected sequence: {simulator.events}")


def main() -> None:
    test_soil_tile_is_tilled_before_grass_is_planted()
    test_grassland_tile_is_planted_without_tilling()
    test_occupied_tile_is_harvested_before_replacement()
    test_existing_grass_is_reused_and_setup_is_idempotent()
    test_all_grass_farm_is_isolated_and_cured()
    test_resource_preflight_does_not_modify_the_field()
    test_runner_is_a_thin_finite_entry_point()
    test_run_uses_both_curing_items()
    print("Passed Healer ground, occupied-tile, idempotence, and finite-runner tests")


if __name__ == "__main__":
    main()
