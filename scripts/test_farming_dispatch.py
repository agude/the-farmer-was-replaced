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
    Weird_Substance = "Weird Substance"


farming.Items = Items
calls = []
messages = []


def failing_producer() -> bool:
    calls.append("producer")
    return False


def successful_mixed_farm() -> None:
    calls.append("mixed")


def test_supported_selectors_stop_on_failure() -> None:
    selector_names = [
        (Items.Hay, "farm_hay_cycle"),
        (Items.Wood, "farm_tree_cycle"),
        (Items.Carrot, "farm_carrot_cycle"),
        (Items.Pumpkin, "farm_pumpkin_cycle"),
        (Items.Cactus, "farm_cactus_patch"),
        (Items.Power, "farm_sunflower_cycle"),
        (Items.Weird_Substance, "farm_weird_substance_cycle"),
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
    test_supported_selectors_stop_on_failure()
    test_unsupported_selector_has_no_side_effects()
    print("Passed generic farming selector, failure, and unsupported-target tests")


if __name__ == "__main__":
    main()
