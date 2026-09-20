#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise generic farming selector routing and persistent-worker failures."""

from __future__ import annotations

import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import farming  # noqa: E402


class Items:
    Hay = "Hay"
    Wood = "Wood"
    Carrot = "Carrot"
    Pumpkin = "Pumpkin"
    Cactus = "Cactus"
    Power = "Power"
    Bone = "Bone"
    Gold = "Gold"
    Fertilizer = "Fertilizer"
    Weird_Substance = "Weird Substance"


class Unlocks:
    Dinosaurs = "Dinosaurs"


class Grounds:
    Grassland = "Grassland"
    Soil = "Soil"


farming.Items = Items
farming.Unlocks = Unlocks
farming.num_items = lambda _item: 0
REAL_FARM_DINOSAURS = farming.farm_dinosaurs
calls = []
messages = []


def failing_producer() -> bool:
    calls.append("producer")
    return False


def successful_mixed_farm() -> None:
    calls.append("mixed")


MISSING = object()


class PersistentSchedulerHarness:
    def __init__(self, drone_capacity: int, finished_workers=None) -> None:
        self.drone_capacity = drone_capacity
        self.finished_workers = set(finished_workers or [])
        self.spawn_attempts = []
        self.spawned_workers = []
        self.waited_workers = []
        self.events = []
        self.ground = Grounds.Grassland
        self.originals = {}

    def install(self) -> None:
        replacements = {
            "Grounds": Grounds,
            "max_drones": lambda: 3,
            "spawn_drone": self.spawn_drone,
            "has_finished": self.has_finished,
            "wait_for": self.wait_for,
            "move_to": self.move_to,
            "get_entity_type": lambda: None,
            "harvest": lambda: True,
            "get_ground_type": self.get_ground_type,
            "till": self.till,
        }

        for name, replacement in replacements.items():
            self.originals[name] = getattr(farming, name, MISSING)
            setattr(farming, name, replacement)

    def restore(self) -> None:
        for name, original in self.originals.items():
            if original is MISSING:
                delattr(farming, name)
            else:
                setattr(farming, name, original)

    def spawn_drone(self, _function, rows):
        self.spawn_attempts.append(rows)
        if len(self.spawned_workers) >= self.drone_capacity:
            return None

        worker = "worker-" + str(len(self.spawned_workers))
        self.spawned_workers.append(worker)
        return worker

    def has_finished(self, worker) -> bool:
        return worker in self.finished_workers

    def wait_for(self, worker):
        self.events.append("wait-" + worker)
        self.waited_workers.append(worker)
        return False

    def move_to(self, _x, _y) -> None:
        return None

    def get_ground_type(self):
        return self.ground

    def till(self) -> None:
        self.events.append("stop-signal")
        self.ground = Grounds.Soil


def test_persistent_row_grouping() -> None:
    original_max_drones = getattr(farming, "max_drones", MISSING)

    try:
        farming.max_drones = lambda: 3
        groups = farming.get_persistent_row_groups([0, 1, 2, 3, 4, 5])
        if groups != [[0, 3], [1, 4], [2, 5]]:
            raise AssertionError(f"persistent row grouping changed: {groups}")
    finally:
        if original_max_drones is MISSING:
            del farming.max_drones
        else:
            farming.max_drones = original_max_drones


def test_persistent_parent_failure_waits_for_all_children() -> None:
    harness = PersistentSchedulerHarness(3)
    parent_rows = []
    harness.install()

    try:

        def parent_cycle(rows) -> bool:
            parent_rows.append(rows)
            return False

        if farming.run_persistent_row_jobs([0, 1, 2, 3, 4, 5], lambda _rows: True, parent_cycle):
            raise AssertionError("parent failure reported success")
    finally:
        harness.restore()

    if parent_rows != [[2, 5]]:
        raise AssertionError(f"parent received the wrong rows: {parent_rows}")
    if harness.waited_workers != ["worker-0", "worker-1"]:
        raise AssertionError(f"parent failure left children unjoined: {harness.waited_workers}")
    if harness.events != ["stop-signal", "wait-worker-0", "wait-worker-1"]:
        raise AssertionError(f"parent failure waited before stopping children: {harness.events}")
    if harness.ground != Grounds.Soil:
        raise AssertionError("parent failure did not publish the stop signal")


def test_persistent_spawn_fallback_keeps_all_rows() -> None:
    harness = PersistentSchedulerHarness(1)
    parent_rows = []
    harness.install()

    try:

        def parent_cycle(rows) -> bool:
            parent_rows.append(rows)
            return False

        farming.run_persistent_row_jobs([0, 1, 2, 3, 4, 5], lambda _rows: True, parent_cycle)
    finally:
        harness.restore()

    if harness.spawn_attempts != [[0, 3], [1, 4]]:
        raise AssertionError(f"persistent spawn attempts changed: {harness.spawn_attempts}")
    if parent_rows != [[1, 4, 2, 5]]:
        raise AssertionError(f"spawn fallback lost rows: {parent_rows}")
    if harness.waited_workers != ["worker-0"]:
        raise AssertionError(f"spawn fallback joined the wrong workers: {harness.waited_workers}")


def test_running_persistent_workers_are_not_waited() -> None:
    harness = PersistentSchedulerHarness(3)
    harness.install()

    try:
        if not farming.supervise_persistent_farm_workers(["worker-0", "worker-1"]):
            raise AssertionError("running workers were treated as failures")
    finally:
        harness.restore()

    if harness.waited_workers:
        raise AssertionError(f"running workers were waited on: {harness.waited_workers}")


def test_persistent_row_workers_honor_stop_signal() -> None:
    harness = PersistentSchedulerHarness(3)
    harness.ground = Grounds.Soil
    harness.install()

    try:
        for row_worker in (farming.tend_hay_rows, farming.tend_tree_rows):
            if row_worker([0]):
                raise AssertionError("persistent worker ignored the stop signal")
    finally:
        harness.restore()


def test_persistent_child_failure_stops_and_joins_all_workers() -> None:
    harness = PersistentSchedulerHarness(3, finished_workers=["worker-0"])
    parent_cycles = []
    harness.install()

    try:

        def parent_cycle(_rows) -> bool:
            parent_cycles.append(True)
            return True

        if farming.run_persistent_row_jobs(
            [0, 1, 2, 3, 4, 5],
            lambda _rows: True,
            parent_cycle,
        ):
            raise AssertionError("child failure reported success")
    finally:
        harness.restore()

    if len(parent_cycles) != 1:
        raise AssertionError(f"child failure did not stop after supervision: {parent_cycles}")
    if harness.waited_workers != ["worker-0", "worker-1"]:
        raise AssertionError(f"child failure left siblings unjoined: {harness.waited_workers}")
    if harness.events != ["stop-signal", "wait-worker-0", "wait-worker-1"]:
        raise AssertionError(f"child failure waited before stopping siblings: {harness.events}")
    if harness.ground != Grounds.Soil:
        raise AssertionError("child failure did not publish the stop signal")


def test_persistent_child_loop_publishes_failure() -> None:
    original_tend_rows = getattr(farming, "tend_tree_rows", MISSING)
    original_signal = getattr(farming, "signal_persistent_farm_failure", MISSING)
    signals = []

    try:
        farming.tend_tree_rows = lambda _rows: False
        farming.signal_persistent_farm_failure = lambda: signals.append(True)
        if farming.run_tree_rows([0]):
            raise AssertionError("child loop hid its row failure")
    finally:
        if original_tend_rows is MISSING:
            del farming.tend_tree_rows
        else:
            farming.tend_tree_rows = original_tend_rows
        if original_signal is MISSING:
            del farming.signal_persistent_farm_failure
        else:
            farming.signal_persistent_farm_failure = original_signal

    if signals != [True]:
        raise AssertionError("child loop did not publish its failure")


def test_weird_substance_selector_stops_at_target() -> None:
    calls.clear()
    original_cycle = farming.farm_weird_substance_cycle
    original_target = farming.WEIRD_SUBSTANCE_TARGET
    original_enabled = farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION
    original_reserve = farming.FERTILIZER_RESERVE
    amount = [1]

    def produce_cycle() -> bool:
        calls.append("weird")
        amount[0] += 2
        return True

    try:
        farming.WEIRD_SUBSTANCE_TARGET = 4
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = True
        farming.FERTILIZER_RESERVE = 0
        farming.farm_weird_substance_cycle = produce_cycle

        def inventory_amount(item):
            if item == Items.Fertilizer:
                return 1
            return amount[0]

        farming.num_items = inventory_amount
        if not farming.farm(Items.Weird_Substance):
            raise AssertionError("Weird Substance selector reported failure")
        if calls != ["weird", "weird"]:
            raise AssertionError("Weird Substance selector did not stop at its target")
    finally:
        farming.farm_weird_substance_cycle = original_cycle
        farming.WEIRD_SUBSTANCE_TARGET = original_target
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = original_enabled
        farming.FERTILIZER_RESERVE = original_reserve


def test_weird_substance_stops_before_unfunded_cycle() -> None:
    original_cactus_cycle = farming.farm_cactus_cycle
    original_num_items = farming.num_items
    original_target = farming.WEIRD_SUBSTANCE_TARGET
    original_enabled = farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION
    original_reserve = farming.FERTILIZER_RESERVE
    original_print = getattr(farming, "quick_print", None)

    try:
        farming.WEIRD_SUBSTANCE_TARGET = 4
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = True
        farming.farm_cactus_cycle = lambda *args: calls.append("cactus") or True
        farming.quick_print = lambda _message: None

        for fertilizer_amount, fertilizer_reserve in [(0, 0), (2, 2)]:
            calls.clear()
            farming.FERTILIZER_RESERVE = fertilizer_reserve

            def inventory_amount(item, fertilizer_amount=fertilizer_amount):
                if item == Items.Fertilizer:
                    return fertilizer_amount
                return 0

            farming.num_items = inventory_amount
            if farming.farm_weird_substance():
                raise AssertionError("unfunded Weird Substance selector reported success")
            if calls:
                raise AssertionError("unfunded Weird Substance cycle ran cactus farming")
    finally:
        farming.farm_cactus_cycle = original_cactus_cycle
        farming.num_items = original_num_items
        farming.WEIRD_SUBSTANCE_TARGET = original_target
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = original_enabled
        farming.FERTILIZER_RESERVE = original_reserve
        if original_print is None:
            del farming.quick_print
        else:
            farming.quick_print = original_print


def test_weird_substance_target_and_disabled_preflight_are_side_effect_free() -> None:
    original_num_items = farming.num_items
    original_target = farming.WEIRD_SUBSTANCE_TARGET
    original_enabled = farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION
    original_cycle = farming.farm_weird_substance_cycle
    original_bootstrap = farming.farm_weird_substance_bootstrap
    original_print = getattr(farming, "quick_print", None)
    calls.clear()
    messages.clear()

    try:
        farming.WEIRD_SUBSTANCE_TARGET = 4
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = True
        farming.num_items = lambda _item: 4
        farming.farm_weird_substance_cycle = lambda: calls.append("tree") or False
        farming.farm_weird_substance_bootstrap = lambda: calls.append("cactus") or False
        farming.quick_print = messages.append

        if not farming.farm(Items.Weird_Substance):
            raise AssertionError("target-complete Weird Substance farming failed")
        if calls or messages:
            raise AssertionError("target-complete farming performed work")

        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = False
        if farming.farm(Items.Weird_Substance):
            raise AssertionError("disabled Weird Substance farming reported success")
        if calls or messages != ["Weird Substance production disabled"]:
            raise AssertionError("disabled farming performed work or emitted the wrong diagnostic")
    finally:
        farming.num_items = original_num_items
        farming.WEIRD_SUBSTANCE_TARGET = original_target
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = original_enabled
        farming.farm_weird_substance_cycle = original_cycle
        farming.farm_weird_substance_bootstrap = original_bootstrap
        if original_print is None:
            del farming.quick_print
        else:
            farming.quick_print = original_print


def test_bone_selector_reports_real_preflight_failure() -> None:
    messages.clear()
    original_num_unlocked = getattr(farming, "num_unlocked", None)
    original_print = getattr(farming, "quick_print", None)

    try:
        farming.farm_dinosaurs = REAL_FARM_DINOSAURS
        farming.num_unlocked = lambda _unlock: 0
        farming.quick_print = messages.append
        if farming.farm(Items.Bone):
            raise AssertionError("locked dinosaur selector reported success")
        if messages != ["Farming cycle failed"]:
            raise AssertionError(f"Bone preflight diagnostic changed: {messages}")
    finally:
        farming.farm_dinosaurs = REAL_FARM_DINOSAURS
        if original_num_unlocked is None:
            del farming.num_unlocked
        else:
            farming.num_unlocked = original_num_unlocked
        if original_print is None:
            del farming.quick_print
        else:
            farming.quick_print = original_print


def test_supported_selectors_stop_on_failure() -> None:
    selector_names = [
        (Items.Hay, "farm_hay_continuously"),
        (Items.Wood, "farm_tree_continuously"),
        (Items.Carrot, "farm_carrot_cycle"),
        (Items.Pumpkin, "farm_pumpkin_cycle"),
        (Items.Cactus, "farm_cactus_patch"),
        (Items.Power, "farm_sunflower_cycle"),
    ]

    for target, function_name in selector_names:
        calls.clear()
        messages.clear()
        setattr(farming, function_name, failing_producer)
        farming.quick_print = lambda message: messages.append(message)

        if farming.farm(target):
            raise AssertionError(f"{target} failure was reported as success")
        if calls != ["producer"]:
            raise AssertionError(f"{target} dispatched the wrong producer: {calls}")
        if messages != ["Farming cycle failed"]:
            raise AssertionError(f"{target} emitted wrong diagnostics: {messages}")

    calls.clear()
    messages.clear()
    farming.farm_dinosaurs = failing_producer
    if farming.farm(Items.Bone):
        raise AssertionError("Bone failure was reported as success")
    if calls != ["producer"] or messages != ["Farming cycle failed"]:
        raise AssertionError("Bone selector did not stop on producer failure")

    calls.clear()
    messages.clear()
    farming.farm_mazes = failing_producer
    if farming.farm(Items.Gold):
        raise AssertionError("Gold failure was reported as success")
    if calls != ["producer"] or messages != ["Farming cycle failed"]:
        raise AssertionError("Gold selector did not stop on producer failure")

    calls.clear()
    messages.clear()
    farming.run_mixed_farm = successful_mixed_farm
    if not farming.farm(farming.MIXED_FARM):
        raise AssertionError("mixed farm was not reported as successful")
    if calls != ["mixed"] or messages:
        raise AssertionError("mixed selector did not delegate exactly once")


def test_unsupported_selector_has_no_side_effects() -> None:
    calls.clear()
    messages.clear()
    farming.quick_print = lambda message: messages.append(message)
    farming.farm("unsupported")
    if calls:
        raise AssertionError(f"unsupported selector dispatched work: {calls}")
    if messages != ["Unsupported farming target"]:
        raise AssertionError(f"unsupported selector diagnostics changed: {messages}")


def main() -> None:
    test_persistent_row_grouping()
    test_persistent_parent_failure_waits_for_all_children()
    test_persistent_spawn_fallback_keeps_all_rows()
    test_running_persistent_workers_are_not_waited()
    test_persistent_row_workers_honor_stop_signal()
    test_persistent_child_failure_stops_and_joins_all_workers()
    test_persistent_child_loop_publishes_failure()
    test_weird_substance_selector_stops_at_target()
    test_weird_substance_stops_before_unfunded_cycle()
    test_weird_substance_target_and_disabled_preflight_are_side_effect_free()
    test_bone_selector_reports_real_preflight_failure()
    test_supported_selectors_stop_on_failure()
    test_unsupported_selector_has_no_side_effects()
    print("Passed generic farming selector, failure, and unsupported-target tests")


if __name__ == "__main__":
    main()
