#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise the bounded Weird Substance infection mask."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import farming  # noqa: E402


def simulate_toggles(centers, world_size: int) -> Counter[tuple[int, int]]:
    toggles = Counter()

    for row, column in centers:
        toggles[(row, column)] += 1
        toggles[((row - 1) % world_size, column)] += 1
        toggles[((row + 1) % world_size, column)] += 1
        toggles[(row, (column - 1) % world_size)] += 1
        toggles[(row, (column + 1) % world_size)] += 1

    return toggles


def test_32_by_32_mask_geometry() -> None:
    centers = farming.get_weird_substance_centers(32)

    if len(centers) != 128:
        raise AssertionError(f"expected 128 centers, received {len(centers)}")

    rows = []
    columns_by_row = {}
    for row, column in centers:
        if row not in columns_by_row:
            rows.append(row)
            columns_by_row[row] = []
        columns_by_row[row].append(column)

        if not 0 <= row < 32 or not 0 <= column < 32:
            raise AssertionError(f"center is outside the world: {(row, column)}")

    if rows != list(range(0, 32, 2)):
        raise AssertionError(f"application rows changed: {rows}")

    for row_index, row in enumerate(rows):
        columns = columns_by_row[row]
        expected_first_column = (row_index % 2) * 2 + 1
        if columns[0] != expected_first_column:
            raise AssertionError(f"row {row} has the wrong offset: {columns}")
        if columns != list(range(expected_first_column, 32, 4)):
            raise AssertionError(f"row {row} does not use four-column spacing: {columns}")
        if any((row + column) % 2 != 1 for column in columns):
            raise AssertionError(f"row {row} contains a Tree application center")

    toggles = simulate_toggles(centers, 32)
    if sum(count == 1 for count in toggles.values()) != 640:
        raise AssertionError("mask did not toggle 640 cells exactly once")
    if len(toggles) != 640:
        raise AssertionError("mask toggled an unexpected number of cells")
    if any(count > 1 for count in toggles.values()):
        raise AssertionError("mask toggled a cell more than once")

    untouched = 32 * 32 - len(toggles)
    if untouched != 384:
        raise AssertionError(f"mask left {untouched} cells untouched")


def test_small_world_masks_are_safe() -> None:
    for world_size in (4, 8, 12, 16):
        centers = farming.get_weird_substance_centers(world_size)
        toggles = simulate_toggles(centers, world_size)

        if any(
            row < 0 or row >= world_size or column < 0 or column >= world_size
            for row, column in centers
        ):
            raise AssertionError(f"{world_size}x{world_size} mask left world bounds")
        if any(count > 1 for count in toggles.values()):
            raise AssertionError(f"{world_size}x{world_size} mask overlaps")


def test_unsupported_world_sizes_are_side_effect_free() -> None:
    for world_size in (0, 1, 2, 3, 5, 6, 7, 10):
        if farming.get_weird_substance_centers(world_size) != []:
            raise AssertionError(f"unsupported size {world_size} returned centers")


def main() -> None:
    test_32_by_32_mask_geometry()
    test_small_world_masks_are_safe()
    test_unsupported_world_sizes_are_side_effect_free()
    print("Passed Weird Substance infection geometry tests")


if __name__ == "__main__":
    main()
