#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise the Tree-heavy layout used by Weird Substance farming."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import farming  # noqa: E402


class Entities:
    Tree = "Tree"
    Bush = "Bush"
    Carrot = "Carrot"


farming.Entities = Entities


def simulate_toggles(centers, world_size: int) -> Counter[tuple[int, int]]:
    toggles = Counter()

    for row, column in centers:
        toggles[(row, column)] += 1
        toggles[((row - 1) % world_size, column)] += 1
        toggles[((row + 1) % world_size, column)] += 1
        toggles[(row, (column - 1) % world_size)] += 1
        toggles[(row, (column + 1) % world_size)] += 1

    return toggles


def test_32_by_32_layout() -> None:
    tree_count = 0
    bush_count = 0
    carrot_count = 0

    for y in range(32):
        for x in range(32):
            target = farming.get_weird_substance_target(x, y, 32)
            if target == Entities.Tree:
                tree_count += 1
            elif target == Entities.Bush:
                bush_count += 1
            elif target == Entities.Carrot:
                carrot_count += 1
            else:
                raise AssertionError(f"unknown layout target: {target}")

            neighbors = (
                ((x - 1) % 32, y),
                ((x + 1) % 32, y),
                (x, (y - 1) % 32),
                (x, (y + 1) % 32),
            )
            for neighbor_x, neighbor_y in neighbors:
                if (
                    target == Entities.Tree
                    and farming.get_weird_substance_target(neighbor_x, neighbor_y, 32)
                    == Entities.Tree
                ):
                    raise AssertionError(
                        f"adjacent Trees at {(x, y)} and {(neighbor_x, neighbor_y)}"
                    )

    if tree_count != 512 or bush_count != 384 or carrot_count != 128:
        raise AssertionError(
            "unexpected layout counts: "
            f"Trees={tree_count}, Bushes={bush_count}, Carrots={carrot_count}"
        )


def test_row_jobs_cover_each_row_once() -> None:
    for world_size in (1, 3, 32):
        rows = farming.get_tree_bush_row_jobs(world_size)
        if rows != list(range(world_size)):
            raise AssertionError(f"row jobs changed for size {world_size}: {rows}")


def test_mask_hits_tree_heavy_targets() -> None:
    centers = farming.get_weird_substance_centers(32)
    toggles = simulate_toggles(centers, 32)
    infected_trees = 0
    infected_bushes = 0
    infected_carrots = 0

    for row, column in toggles:
        target = farming.get_weird_substance_target(column, row, 32)
        if target == Entities.Tree:
            infected_trees += 1
        elif target == Entities.Bush:
            infected_bushes += 1
        else:
            infected_carrots += 1

    if infected_trees != 512 or infected_bushes != 0 or infected_carrots != 128:
        raise AssertionError(
            "unexpected infected crop counts: "
            f"Trees={infected_trees}, Bushes={infected_bushes}, "
            f"Carrots={infected_carrots}"
        )

    for row, column in centers:
        if farming.get_weird_substance_target(column, row, 32) != Entities.Carrot:
            raise AssertionError(f"application center {(row, column)} is not a Carrot")

        neighbors = (
            ((column - 1) % 32, row),
            ((column + 1) % 32, row),
            (column, (row - 1) % 32),
            (column, (row + 1) % 32),
        )
        for neighbor_x, neighbor_y in neighbors:
            if farming.get_weird_substance_target(neighbor_x, neighbor_y, 32) != Entities.Tree:
                raise AssertionError(
                    f"center {(row, column)} has a non-Tree neighbor at {(neighbor_y, neighbor_x)}"
                )


def main() -> None:
    test_32_by_32_layout()
    test_row_jobs_cover_each_row_once()
    test_mask_hits_tree_heavy_targets()
    print("Passed Tree-heavy Weird Substance layout tests")


if __name__ == "__main__":
    main()
