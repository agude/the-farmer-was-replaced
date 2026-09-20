#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise bounded Weird Substance mask application and failure handling."""

from __future__ import annotations

import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import farming  # noqa: E402


class Items:
    Weird_Substance = "Weird Substance"


class Entities:
    Carrot = "Carrot"
    Bush = "Bush"


farming.Items = Items
farming.Entities = Entities


def install_simulator(
    inventory: int,
    reserve: int,
    centers,
    failed_index=None,
    wrong_entity_index=None,
):
    moves = []
    uses = []
    original_num_items = getattr(farming, "num_items", None)
    original_reserve = farming.WEIRD_SUBSTANCE_RESERVE
    original_centers = farming.get_weird_substance_centers
    original_world_size = getattr(farming, "get_world_size", None)
    original_move_to = farming.move_to
    original_use_item = getattr(farming, "use_item", None)
    original_get_entity_type = getattr(farming, "get_entity_type", None)

    farming.WEIRD_SUBSTANCE_RESERVE = reserve
    farming.num_items = lambda _item: inventory
    farming.get_weird_substance_centers = lambda _size: centers
    farming.get_world_size = lambda: 32
    farming.move_to = lambda x, y: moves.append((x, y))
    farming.get_entity_type = lambda: (
        Entities.Bush
        if wrong_entity_index is not None and len(moves) - 1 == wrong_entity_index
        else Entities.Carrot
    )

    def use_item(item):
        uses.append(item)
        if failed_index is not None and len(uses) - 1 == failed_index:
            return False
        return True

    farming.use_item = use_item

    def restore():
        if original_num_items is None:
            del farming.num_items
        else:
            farming.num_items = original_num_items
        farming.WEIRD_SUBSTANCE_RESERVE = original_reserve
        farming.get_weird_substance_centers = original_centers
        if original_world_size is None:
            del farming.get_world_size
        else:
            farming.get_world_size = original_world_size
        farming.move_to = original_move_to
        if original_use_item is None:
            del farming.use_item
        else:
            farming.use_item = original_use_item
        if original_get_entity_type is None:
            del farming.get_entity_type
        else:
            farming.get_entity_type = original_get_entity_type

    return moves, uses, restore


def test_zero_usable_seed_does_not_move_or_use() -> None:
    centers = [(0, 1), (2, 3)]
    moves, uses, restore = install_simulator(4, 4, centers)
    try:
        if farming.apply_weird_substance_mask() != 0:
            raise AssertionError("reserve-boundary inventory reported an application")
        if moves or uses:
            raise AssertionError("reserve-boundary inventory caused game actions")
    finally:
        restore()


def test_partial_inventory_uses_a_prefix_of_the_mask() -> None:
    centers = [(0, 1), (2, 3), (4, 1), (6, 3)]
    moves, uses, restore = install_simulator(3, 1, centers)
    try:
        if farming.apply_weird_substance_mask() != 2:
            raise AssertionError("partial inventory applied the wrong count")
        if moves != [(1, 0), (3, 2)]:
            raise AssertionError(f"partial application moved to the wrong centers: {moves}")
        if uses != [Items.Weird_Substance, Items.Weird_Substance]:
            raise AssertionError("partial application used the wrong item count")
    finally:
        restore()


def test_sufficient_inventory_applies_the_complete_mask() -> None:
    centers = [(0, 1), (2, 3), (4, 1), (6, 3)]
    moves, uses, restore = install_simulator(100, 0, centers)
    try:
        if farming.apply_weird_substance_mask() != len(centers):
            raise AssertionError("sufficient inventory did not apply the complete mask")
        expected_moves = [(column, row) for row, column in centers]
        if moves != expected_moves:
            raise AssertionError(f"complete application order changed: {moves}")
    finally:
        restore()


def test_failed_use_stops_and_reports_completed_count() -> None:
    centers = [(0, 1), (2, 3), (4, 1)]
    moves, uses, restore = install_simulator(100, 0, centers, failed_index=1)
    try:
        if farming.apply_weird_substance_mask() != 1:
            raise AssertionError("failed item use reported the wrong completed count")
        if moves != [(1, 0), (3, 2)] or len(uses) != 2:
            raise AssertionError("failed item use did not stop at the failed center")
    finally:
        restore()


def test_non_carrot_center_stops_before_item_use() -> None:
    centers = [(0, 1), (2, 3), (4, 1)]
    moves, uses, restore = install_simulator(
        100,
        0,
        centers,
        wrong_entity_index=1,
    )
    try:
        if farming.apply_weird_substance_mask() != 1:
            raise AssertionError("wrong center entity reported the wrong completed count")
        if moves != [(1, 0), (3, 2)] or len(uses) != 1:
            raise AssertionError("wrong center entity was given Weird Substance")
    finally:
        restore()


def main() -> None:
    test_zero_usable_seed_does_not_move_or_use()
    test_partial_inventory_uses_a_prefix_of_the_mask()
    test_sufficient_inventory_applies_the_complete_mask()
    test_failed_use_stops_and_reports_completed_count()
    test_non_carrot_center_stops_before_item_use()
    print("Passed Weird Substance infection application tests")


if __name__ == "__main__":
    main()
