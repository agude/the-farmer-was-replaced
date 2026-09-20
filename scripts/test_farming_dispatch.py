#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise generic farming selector routing and failure guards."""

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
    test_weird_substance_selector_stops_at_target()
    test_weird_substance_stops_before_unfunded_cycle()
    test_weird_substance_target_and_disabled_preflight_are_side_effect_free()
    test_bone_selector_reports_real_preflight_failure()
    test_supported_selectors_stop_on_failure()
    test_unsupported_selector_has_no_side_effects()
    print("Passed generic farming selector, failure, and unsupported-target tests")


if __name__ == "__main__":
    main()
