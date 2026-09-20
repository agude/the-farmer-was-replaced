#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise preparation and maturation of a complete Tree-heavy field."""

from __future__ import annotations

import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import farming  # noqa: E402
import field  # noqa: E402


class Entities:
    Tree = "Tree"
    Bush = "Bush"
    Carrot = "Carrot"
    Cactus = "Cactus"


class Grounds:
    Grassland = "Grassland"
    Soil = "Soil"


farming.Entities = Entities
farming.Grounds = Grounds


class Worker:
    def __init__(self, function, job_value) -> None:
        self.function = function
        self.job_value = job_value

    def run(self):
        return self.function(self.job_value)


class DispatchSimulator:
    def __init__(self, child_capacity: int) -> None:
        self.child_capacity = child_capacity
        self.active_workers = []

    def install(self) -> None:
        field.spawn_drone = self.spawn_drone
        field.wait_for = self.wait_for

    def spawn_drone(self, function, job_value):
        if len(self.active_workers) >= self.child_capacity:
            return None

        worker = Worker(function, job_value)
        self.active_workers.append(worker)
        return worker

    def wait_for(self, worker):
        result = worker.run()
        self.active_workers.remove(worker)
        return result


class FieldSimulator:
    def __init__(self, world_size: int, starting_ground: str, starting_entities=None) -> None:
        self.world_size = world_size
        self.starting_ground = starting_ground
        self.entities = {}
        self.grounds = {}
        self.mature_visits = {}
        self.position = (0, 0)
        self.plant_calls = []
        self.harvest_calls = []
        self.water_calls = []
        self.fertilizer_calls = 0

        for y in range(world_size):
            for x in range(world_size):
                position = (x, y)
                self.grounds[position] = starting_ground
                if starting_entities is not None and position in starting_entities:
                    self.entities[position] = starting_entities[position]

    def install(self) -> None:
        farming.get_world_size = lambda: self.world_size
        farming.move_to = self.move_to
        farming.get_entity_type = self.get_entity_type
        farming.get_ground_type = self.get_ground_type
        farming.ensure_ground_for_entity = self.ensure_ground_for_entity
        farming.plant = self.plant
        farming.harvest = self.harvest
        farming.can_harvest = self.can_harvest
        farming.water_if_dry = self.water_if_dry
        farming.use_item = self.use_item

    def move_to(self, x, y) -> None:
        self.position = (x, y)
        current_visits = self.mature_visits.get(self.position, 0)
        self.mature_visits[self.position] = current_visits + 1

    def get_entity_type(self):
        return self.entities.get(self.position)

    def get_ground_type(self):
        return self.grounds[self.position]

    def ensure_ground_for_entity(self, entity) -> bool:
        if entity == Entities.Carrot:
            self.grounds[self.position] = Grounds.Soil
            return True

        if entity != Entities.Tree and entity != Entities.Bush:
            return False

        self.grounds[self.position] = Grounds.Grassland
        return True

    def plant(self, entity) -> bool:
        self.plant_calls.append((self.position, entity))
        self.entities[self.position] = entity
        return True

    def harvest(self) -> None:
        self.harvest_calls.append(self.position)
        self.entities.pop(self.position, None)

    def can_harvest(self) -> bool:
        return self.mature_visits.get(self.position, 0) > 1

    def water_if_dry(self, threshold) -> None:
        self.water_calls.append((self.position, threshold))

    def use_item(self, item, count=1) -> bool:
        if item == "Fertilizer":
            self.fertilizer_calls += 1
        return True


def expected_entities(world_size: int):
    expected = {}

    for y in range(world_size):
        for x in range(world_size):
            expected[(x, y)] = farming.get_weird_substance_target(x, y, world_size)

    return expected


def test_complete_field_from_each_ground() -> None:
    for starting_ground in (Grounds.Grassland, Grounds.Soil):
        simulator = FieldSimulator(4, starting_ground)
        simulator.install()
        dispatch = DispatchSimulator(1)
        dispatch.install()

        if not farming.prepare_weird_substance_field():
            raise AssertionError(f"preparation failed from {starting_ground}")

        if simulator.entities != expected_entities(4):
            raise AssertionError(f"layout was incomplete from {starting_ground}")
        for position, entity in simulator.entities.items():
            expected_ground = Grounds.Grassland
            if entity == Entities.Carrot:
                expected_ground = Grounds.Soil
            if simulator.grounds[position] != expected_ground:
                raise AssertionError(f"wrong ground at {position}")
        if simulator.fertilizer_calls != 0:
            raise AssertionError("preparation used Fertilizer")
        if len(simulator.plant_calls) != 16:
            raise AssertionError("preparation did not plant every empty tile")


def test_correct_plants_are_preserved() -> None:
    initial_entities = expected_entities(4)
    simulator = FieldSimulator(4, Grounds.Grassland, initial_entities)
    for position, entity in initial_entities.items():
        if entity == Entities.Carrot:
            simulator.grounds[position] = Grounds.Soil
    simulator.install()
    DispatchSimulator(0).install()

    if not farming.prepare_weird_substance_field():
        raise AssertionError("mature existing field reported failure")
    if simulator.plant_calls or simulator.harvest_calls:
        raise AssertionError("correct plants were replaced")


def test_incorrect_plants_are_replaced() -> None:
    initial_entities = {}
    for y in range(4):
        for x in range(4):
            initial_entities[(x, y)] = Entities.Cactus

    simulator = FieldSimulator(4, Grounds.Soil, initial_entities)
    simulator.install()
    DispatchSimulator(0).install()

    if not farming.prepare_weird_substance_field():
        raise AssertionError("incorrect field replacement failed")
    if len(simulator.harvest_calls) != 16 or len(simulator.plant_calls) != 16:
        raise AssertionError("incorrect plants were not replaced exactly once")


def test_failed_plant_aborts_the_row() -> None:
    original_plant = farming.plant
    original_get_entity_type = farming.get_entity_type
    original_ensure_ground = farming.ensure_ground_for_entity
    original_water = farming.water_if_dry

    try:
        farming.get_entity_type = lambda: None
        farming.ensure_ground_for_entity = lambda _target: True
        farming.plant = lambda _target: False
        farming.water_if_dry = lambda _threshold: None
        farming.get_world_size = lambda: 2
        farming.move_to = lambda _x, _y: None

        if farming.prepare_weird_substance_row(0):
            raise AssertionError("failed planting did not abort the row")
    finally:
        farming.plant = original_plant
        farming.get_entity_type = original_get_entity_type
        farming.ensure_ground_for_entity = original_ensure_ground
        farming.water_if_dry = original_water


def test_failed_worker_is_propagated() -> None:
    original_row_worker = farming.prepare_weird_substance_row
    original_world_size = farming.get_world_size
    original_dispatch = farming.dispatch_indexed_jobs

    try:
        farming.get_world_size = lambda: 3
        farming.prepare_weird_substance_row = lambda row: row != 1
        farming.dispatch_indexed_jobs = lambda rows, task: [task(row) for row in rows]

        if farming.prepare_weird_substance_field():
            raise AssertionError("failed row worker was ignored")
    finally:
        farming.prepare_weird_substance_row = original_row_worker
        farming.get_world_size = original_world_size
        farming.dispatch_indexed_jobs = original_dispatch


def main() -> None:
    test_complete_field_from_each_ground()
    test_correct_plants_are_preserved()
    test_incorrect_plants_are_replaced()
    test_failed_plant_aborts_the_row()
    test_failed_worker_is_propagated()
    print("Passed Weird Substance preparation and maturation tests")


if __name__ == "__main__":
    main()
