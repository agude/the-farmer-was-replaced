#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise Weird Substance harvest barriers and net-inventory accounting."""

from __future__ import annotations

import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import farming  # noqa: E402
import field  # noqa: E402


class Items:
    Weird_Substance = "Weird Substance"


class Entities:
    Tree = "Tree"
    Bush = "Bush"


farming.Items = Items
farming.Entities = Entities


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


def test_harvest_row_visits_each_coordinate_once() -> None:
    events = []
    current_position = [(None, None)]
    current_entity = [Entities.Tree]
    original_world_size = getattr(farming, "get_world_size", None)
    original_move_to = farming.move_to
    original_can_harvest = getattr(farming, "can_harvest", None)
    original_harvest = getattr(farming, "harvest", None)
    original_get_entity_type = getattr(farming, "get_entity_type", None)

    try:
        farming.get_world_size = lambda: 4

        def move_to(x, y):
            current_position[0] = (x, y)
            events.append((x, y))

        farming.move_to = move_to
        farming.can_harvest = lambda: True

        def harvest():
            current_entity[0] = None

        farming.harvest = harvest
        farming.get_entity_type = lambda: current_entity[0]

        if not farming.harvest_weird_substance_row(2):
            raise AssertionError("mature harvest row reported failure")
        if events != [(0, 2), (1, 2), (2, 2), (3, 2)]:
            raise AssertionError(f"harvest row visited the wrong coordinates: {events}")
    finally:
        if original_world_size is None:
            del farming.get_world_size
        else:
            farming.get_world_size = original_world_size
        farming.move_to = original_move_to
        if original_can_harvest is None:
            del farming.can_harvest
        else:
            farming.can_harvest = original_can_harvest
        if original_harvest is None:
            del farming.harvest
        else:
            farming.harvest = original_harvest
        if original_get_entity_type is None:
            del farming.get_entity_type
        else:
            farming.get_entity_type = original_get_entity_type


def test_harvest_workers_join_before_cycle_accounting() -> None:
    events = []
    original_world_size = getattr(farming, "get_world_size", None)
    original_harvest_field = farming.harvest_weird_substance_field
    original_dispatch = farming.dispatch_indexed_jobs

    try:
        farming.get_world_size = lambda: 3

        def harvest_field():
            events.append("harvest")
            return True

        farming.harvest_weird_substance_field = harvest_field
        farming.dispatch_indexed_jobs = lambda rows, task: [task(row) for row in rows]

        if not farming.harvest_weird_substance_field():
            raise AssertionError("harvest field reported failure")
        if events != ["harvest"]:
            raise AssertionError("harvest field did not complete exactly once")
    finally:
        if original_world_size is None:
            del farming.get_world_size
        else:
            farming.get_world_size = original_world_size
        farming.harvest_weird_substance_field = original_harvest_field
        farming.dispatch_indexed_jobs = original_dispatch


def test_cycle_accounts_for_net_weird_substance_delta() -> None:
    inventory = [10]
    events = []
    messages = []
    original_num_items = getattr(farming, "num_items", None)
    original_prepare = farming.prepare_weird_substance_field
    original_apply = farming.apply_weird_substance_mask
    original_harvest = farming.harvest_weird_substance_field
    original_print = getattr(farming, "quick_print", None)
    original_world_size = getattr(farming, "get_world_size", None)

    try:
        farming.num_items = lambda _item: inventory[0]
        farming.get_world_size = lambda: 4
        farming.prepare_weird_substance_field = lambda: events.append("prepare") or True

        def apply_mask():
            events.append("infect")
            inventory[0] -= 2
            return 2

        farming.apply_weird_substance_mask = apply_mask

        def harvest_field():
            events.append("harvest")
            inventory[0] += 5
            return True

        farming.harvest_weird_substance_field = harvest_field
        farming.quick_print = messages.append

        if not farming.farm_weird_substance_cycle():
            raise AssertionError("positive cycle delta reported failure")
        if events != ["prepare", "infect", "harvest"]:
            raise AssertionError(f"cycle phases were reordered: {events}")
        if messages:
            raise AssertionError(f"successful cycle emitted diagnostics: {messages}")
    finally:
        if original_num_items is None:
            del farming.num_items
        else:
            farming.num_items = original_num_items
        farming.prepare_weird_substance_field = original_prepare
        farming.apply_weird_substance_mask = original_apply
        farming.harvest_weird_substance_field = original_harvest
        if original_print is None:
            del farming.quick_print
        else:
            farming.quick_print = original_print
        if original_world_size is None:
            del farming.get_world_size
        else:
            farming.get_world_size = original_world_size


def test_zero_or_negative_delta_stops_with_seed_diagnostic() -> None:
    inventory = [10]
    messages = []
    original_num_items = getattr(farming, "num_items", None)
    original_prepare = farming.prepare_weird_substance_field
    original_apply = farming.apply_weird_substance_mask
    original_harvest = farming.harvest_weird_substance_field
    original_print = getattr(farming, "quick_print", None)
    original_world_size = getattr(farming, "get_world_size", None)

    try:
        farming.num_items = lambda _item: inventory[0]
        farming.get_world_size = lambda: 4
        farming.prepare_weird_substance_field = lambda: True
        farming.apply_weird_substance_mask = lambda: inventory.__setitem__(0, 8) or 2
        farming.harvest_weird_substance_field = lambda: True
        farming.quick_print = messages.append

        if farming.farm_weird_substance_cycle():
            raise AssertionError("zero-delta cycle reported success")
        if len(messages) != 1 or "seeds=2" not in messages[0] or "delta=-2" not in messages[0]:
            raise AssertionError(f"cycle diagnostic omitted inventory accounting: {messages}")
    finally:
        if original_num_items is None:
            del farming.num_items
        else:
            farming.num_items = original_num_items
        farming.prepare_weird_substance_field = original_prepare
        farming.apply_weird_substance_mask = original_apply
        farming.harvest_weird_substance_field = original_harvest
        if original_print is None:
            del farming.quick_print
        else:
            farming.quick_print = original_print
        if original_world_size is None:
            del farming.get_world_size
        else:
            farming.get_world_size = original_world_size


def test_partial_infection_failure_stops_before_harvest() -> None:
    inventory = [10]
    events = []
    messages = []
    original_num_items = getattr(farming, "num_items", None)
    original_prepare = farming.prepare_weird_substance_field
    original_apply = farming.apply_weird_substance_mask
    original_harvest = farming.harvest_weird_substance_field
    original_print = getattr(farming, "quick_print", None)
    original_world_size = getattr(farming, "get_world_size", None)

    try:
        farming.num_items = lambda _item: inventory[0]
        farming.get_world_size = lambda: 4
        farming.prepare_weird_substance_field = lambda: events.append("prepare") or True

        def apply_partial_mask():
            events.append("infect")
            inventory[0] -= 1
            return 1

        farming.apply_weird_substance_mask = apply_partial_mask
        farming.harvest_weird_substance_field = lambda: events.append("harvest") or True
        farming.quick_print = messages.append

        if farming.farm_weird_substance_cycle():
            raise AssertionError("partial infection failure reported success")
        if events != ["prepare", "infect"]:
            raise AssertionError(f"partial infection reached harvest: {events}")
        if messages != ["Weird Substance infection failed: applied=1, expected=2"]:
            raise AssertionError(f"partial infection diagnostic changed: {messages}")
    finally:
        if original_num_items is None:
            del farming.num_items
        else:
            farming.num_items = original_num_items
        farming.prepare_weird_substance_field = original_prepare
        farming.apply_weird_substance_mask = original_apply
        farming.harvest_weird_substance_field = original_harvest
        if original_print is None:
            del farming.quick_print
        else:
            farming.quick_print = original_print
        if original_world_size is None:
            del farming.get_world_size
        else:
            farming.get_world_size = original_world_size


def test_failed_harvest_stops_cycle() -> None:
    inventory = [1]
    events = []
    original_num_items = getattr(farming, "num_items", None)
    original_prepare = farming.prepare_weird_substance_field
    original_apply = farming.apply_weird_substance_mask
    original_harvest = farming.harvest_weird_substance_field
    original_print = getattr(farming, "quick_print", None)
    original_world_size = getattr(farming, "get_world_size", None)

    try:
        farming.num_items = lambda _item: inventory[0]
        farming.get_world_size = lambda: 4
        farming.prepare_weird_substance_field = lambda: events.append("prepare") or True
        farming.apply_weird_substance_mask = lambda: (
            events.append("infect") or inventory.__setitem__(0, 0) or 1
        )
        farming.harvest_weird_substance_field = lambda: events.append("harvest") or False
        farming.quick_print = events.append

        if farming.farm_weird_substance_cycle():
            raise AssertionError("failed harvest reported success")
        if events != ["prepare", "infect", "harvest", "Weird Substance harvest failed"]:
            raise AssertionError(f"failed harvest did not stop at the harvest phase: {events}")
    finally:
        if original_num_items is None:
            del farming.num_items
        else:
            farming.num_items = original_num_items
        farming.prepare_weird_substance_field = original_prepare
        farming.apply_weird_substance_mask = original_apply
        farming.harvest_weird_substance_field = original_harvest
        if original_print is None:
            del farming.quick_print
        else:
            farming.quick_print = original_print
        if original_world_size is None:
            del farming.get_world_size
        else:
            farming.get_world_size = original_world_size


def main() -> None:
    test_harvest_row_visits_each_coordinate_once()
    test_harvest_workers_join_before_cycle_accounting()
    test_cycle_accounts_for_net_weird_substance_delta()
    test_zero_or_negative_delta_stops_with_seed_diagnostic()
    test_partial_infection_failure_stops_before_harvest()
    test_failed_harvest_stops_cycle()
    print("Passed Weird Substance harvest and cycle accounting tests")


if __name__ == "__main__":
    main()
