#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise bounded zero-seed bootstrap and Cactus preservation."""

from __future__ import annotations

import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import farming  # noqa: E402


class Items:
    Cactus = "Cactus"
    Fertilizer = "Fertilizer"
    Weird_Substance = "Weird Substance"


farming.Items = Items


def test_usable_seed_skips_bootstrap() -> None:
    inventory = {Items.Weird_Substance: 1, Items.Fertilizer: 0}
    calls = []
    original_num_items = getattr(farming, "num_items", None)
    original_cactus_cycle = farming.farm_cactus_cycle
    original_weird_cycle = farming.farm_weird_substance_cycle
    original_target = farming.WEIRD_SUBSTANCE_TARGET
    original_enabled = farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION
    original_reserve = farming.WEIRD_SUBSTANCE_RESERVE

    try:
        farming.num_items = lambda item: inventory[item]
        farming.WEIRD_SUBSTANCE_TARGET = 3
        farming.WEIRD_SUBSTANCE_RESERVE = 0
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = True
        farming.farm_cactus_cycle = lambda *args: calls.append("cactus") or False

        def tree_cycle():
            calls.append("tree")
            inventory[Items.Weird_Substance] += 2
            return True

        farming.farm_weird_substance_cycle = tree_cycle
        if not farming.farm_weird_substance():
            raise AssertionError("usable seed did not enter Tree-and-Bush production")
        if calls != ["tree"]:
            raise AssertionError(f"bootstrap was not skipped: {calls}")
    finally:
        if original_num_items is None:
            del farming.num_items
        else:
            farming.num_items = original_num_items
        farming.farm_cactus_cycle = original_cactus_cycle
        farming.farm_weird_substance_cycle = original_weird_cycle
        farming.WEIRD_SUBSTANCE_TARGET = original_target
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = original_enabled
        farming.WEIRD_SUBSTANCE_RESERVE = original_reserve


def test_no_seed_and_no_usable_fertilizer_has_no_actions() -> None:
    inventory = {Items.Weird_Substance: 0, Items.Fertilizer: 0}
    calls = []
    original_num_items = getattr(farming, "num_items", None)
    original_cactus_cycle = farming.farm_cactus_cycle
    original_weird_cycle = farming.farm_weird_substance_cycle
    original_target = farming.WEIRD_SUBSTANCE_TARGET
    original_enabled = farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION
    original_reserve = farming.WEIRD_SUBSTANCE_RESERVE
    original_print = getattr(farming, "quick_print", None)

    try:
        farming.num_items = lambda item: inventory[item]
        farming.WEIRD_SUBSTANCE_TARGET = 3
        farming.WEIRD_SUBSTANCE_RESERVE = 0
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = True
        farming.farm_cactus_cycle = lambda *args: calls.append("cactus") or True
        farming.farm_weird_substance_cycle = lambda: calls.append("tree") or True
        farming.quick_print = lambda _message: None

        if farming.farm_weird_substance():
            raise AssertionError("unfunded bootstrap reported success")
        if calls:
            raise AssertionError(f"unfunded bootstrap performed actions: {calls}")
    finally:
        if original_num_items is None:
            del farming.num_items
        else:
            farming.num_items = original_num_items
        farming.farm_cactus_cycle = original_cactus_cycle
        farming.farm_weird_substance_cycle = original_weird_cycle
        farming.WEIRD_SUBSTANCE_TARGET = original_target
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = original_enabled
        farming.WEIRD_SUBSTANCE_RESERVE = original_reserve
        if original_print is None:
            del farming.quick_print
        else:
            farming.quick_print = original_print


def test_successful_bootstrap_runs_once_before_tree_cycle() -> None:
    inventory = {Items.Weird_Substance: 0, Items.Fertilizer: 1}
    calls = []
    original_num_items = getattr(farming, "num_items", None)
    original_cactus_cycle = farming.farm_cactus_cycle
    original_weird_cycle = farming.farm_weird_substance_cycle
    original_target = farming.WEIRD_SUBSTANCE_TARGET
    original_enabled = farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION
    original_reserve = farming.WEIRD_SUBSTANCE_RESERVE

    try:
        farming.num_items = lambda item: inventory[item]
        farming.WEIRD_SUBSTANCE_TARGET = 3
        farming.WEIRD_SUBSTANCE_RESERVE = 0
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = True

        def cactus_cycle(*args):
            calls.append("cactus")
            inventory[Items.Weird_Substance] += 1
            return True

        farming.farm_cactus_cycle = cactus_cycle

        def tree_cycle():
            calls.append("tree")
            inventory[Items.Weird_Substance] += 2
            return True

        farming.farm_weird_substance_cycle = tree_cycle
        if not farming.farm_weird_substance():
            raise AssertionError("successful bootstrap did not reach target")
        if calls != ["cactus", "tree"]:
            raise AssertionError(f"bootstrap or Tree cycle repeated: {calls}")
    finally:
        if original_num_items is None:
            del farming.num_items
        else:
            farming.num_items = original_num_items
        farming.farm_cactus_cycle = original_cactus_cycle
        farming.farm_weird_substance_cycle = original_weird_cycle
        farming.WEIRD_SUBSTANCE_TARGET = original_target
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = original_enabled
        farming.WEIRD_SUBSTANCE_RESERVE = original_reserve


def test_bootstrap_requires_inventory_progress() -> None:
    inventory = {Items.Weird_Substance: 0, Items.Fertilizer: 1}
    messages = []
    original_num_items = getattr(farming, "num_items", None)
    original_cactus_cycle = farming.farm_cactus_cycle
    original_print = getattr(farming, "quick_print", None)
    original_target = farming.WEIRD_SUBSTANCE_TARGET
    original_enabled = farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION
    original_reserve = farming.WEIRD_SUBSTANCE_RESERVE

    try:
        farming.num_items = lambda item: inventory[item]
        farming.WEIRD_SUBSTANCE_TARGET = 3
        farming.WEIRD_SUBSTANCE_RESERVE = 0
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = True
        farming.farm_cactus_cycle = lambda *args: True
        farming.quick_print = messages.append

        if farming.farm_weird_substance_bootstrap():
            raise AssertionError("non-producing bootstrap reported success")
        if messages != ["Weird Substance bootstrap made no progress"]:
            raise AssertionError(f"bootstrap diagnostic changed: {messages}")
    finally:
        if original_num_items is None:
            del farming.num_items
        else:
            farming.num_items = original_num_items
        farming.farm_cactus_cycle = original_cactus_cycle
        if original_print is None:
            del farming.quick_print
        else:
            farming.quick_print = original_print
        farming.WEIRD_SUBSTANCE_TARGET = original_target
        farming.ENABLE_WEIRD_SUBSTANCE_PRODUCTION = original_enabled
        farming.WEIRD_SUBSTANCE_RESERVE = original_reserve


def main() -> None:
    test_usable_seed_skips_bootstrap()
    test_no_seed_and_no_usable_fertilizer_has_no_actions()
    test_successful_bootstrap_runs_once_before_tree_cycle()
    test_bootstrap_requires_inventory_progress()
    print("Passed Weird Substance bootstrap tests")


if __name__ == "__main__":
    main()
