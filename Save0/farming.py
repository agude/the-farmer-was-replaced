from cactus import farm_cactus_patch
from fertilizing import fertilize_before_harvest
from farm_config import (
    ENABLE_CACTUS_PATCH,
    ENABLE_PUMPKIN_PATCH,
    ENABLE_SUNFLOWER_PATCH,
    FERTILIZE_REGULAR_HARVESTS,
    REGULAR_WATER_THRESHOLD,
)
from field import (
    dispatch_indexed_jobs,
    distance_to,
    is_regular_target,
    move_to,
    plant_target_entity,
    target_entity_at,
    water_if_dry,
)
from pumpkins import farm_pumpkin_patch
from sunflowers import farm_sunflower_patch


# Regular field farming


def tend_regular_tile(target) -> bool:
    # Harvest, plant, and water the current regular target tile.
    if can_harvest():
        if FERTILIZE_REGULAR_HARVESTS:
            fertilize_before_harvest()

        harvest()

    if not plant_target_entity(target):
        return False

    water_if_dry(REGULAR_WATER_THRESHOLD)
    return True


def get_regular_positions():
    # Return world positions assigned to regular targets in snake order.
    positions = []
    size = get_world_size()

    for x in range(size):
        if x % 2 == 0:
            for y in range(size):
                target = target_entity_at(x, y)

                if is_regular_target(target):
                    positions.append((x, y, target))

        else:
            for y in range(size - 1, -1, -1):
                target = target_entity_at(x, y)

                if is_regular_target(target):
                    positions.append((x, y, target))

    return positions


def should_scan_forward(positions) -> bool:
    # Return whether the first position is nearer than the last.
    if len(positions) == 0:
        return True

    first_x, first_y, _ = positions[0]
    last_x, last_y, _ = positions[len(positions) - 1]

    return distance_to(first_x, first_y) <= distance_to(last_x, last_y)


def farm_regular_tiles() -> None:
    # Visit and tend every regular tile in the shorter scan direction.
    positions = get_regular_positions()

    if len(positions) == 0:
        return

    if should_scan_forward(positions):
        for i in range(len(positions)):
            x, y, target = positions[i]

            move_to(x, y)
            tend_regular_tile(target)

    else:
        for i in range(len(positions) - 1, -1, -1):
            x, y, target = positions[i]

            move_to(x, y)
            tend_regular_tile(target)


# Hay farming


def random_color_hat():
    # Explicit allowlist: keep crop, trophy, gold, dinosaur, and novelty hats out.
    color_hats = []

    if num_unlocked(Hats.Brown_Hat):
        color_hats.append(Hats.Brown_Hat)

    if num_unlocked(Hats.Gray_Hat):
        color_hats.append(Hats.Gray_Hat)

    if num_unlocked(Hats.Green_Hat):
        color_hats.append(Hats.Green_Hat)

    if num_unlocked(Hats.Purple_Hat):
        color_hats.append(Hats.Purple_Hat)

    if len(color_hats) == 0:
        return Hats.Straw_Hat

    index = random() * len(color_hats) // 1
    return color_hats[index]


def tend_hay_tile() -> None:
    # Remove other crops and return soil to grassland before harvesting hay.
    entity = get_entity_type()

    if entity == Entities.Grass:
        if can_harvest():
            harvest()
        elif get_ground_type() == Grounds.Soil:
            # Grass on soil is not the target state; remove it before tilling.
            harvest()
    elif entity != None:
        # Harvest ready crops or remove unready crops while switching modes.
        harvest()

    if get_ground_type() == Grounds.Soil and get_entity_type() == None:
        till()

    water_if_dry(REGULAR_WATER_THRESHOLD)


def harvest_grass_row(row_y: int) -> None:
    # Harvest one complete row and leave the drone at its row start.
    size = get_world_size()
    move_to(0, row_y)
    change_hat(random_color_hat())

    for x in range(size):
        move_to(x, row_y)
        tend_hay_tile()


def farm_hay_cycle() -> bool:
    # Run one finite hay pass over every world row.
    size = get_world_size()
    rows = []

    for row_y in range(size):
        rows.append(row_y)

    dispatch_indexed_jobs(rows, harvest_grass_row)
    return True


# Carrot farming


def tend_carrot_row(row_y: int) -> bool:
    # Tend every carrot tile in one finite row.
    size = get_world_size()
    move_to(0, row_y)

    for x in range(size):
        move_to(x, row_y)

        if not tend_regular_tile(Entities.Carrot):
            return False

    return True


def farm_carrot_cycle() -> bool:
    # Run one finite carrot pass over every world row.
    size = get_world_size()
    rows = []

    for row_y in range(size):
        rows.append(row_y)

    results = dispatch_indexed_jobs(rows, tend_carrot_row)

    for result in results:
        if not result:
            return False

    return True


# Tree farming


def get_tree_target(x: int, y: int):
    # Keep trees orthogonally separated with bushes on the other color.
    if (x + y) % 2:
        return Entities.Tree

    return Entities.Bush


def tend_tree_row(row_y: int) -> bool:
    # Tend one complete checkerboard row and return after one pass.
    size = get_world_size()
    move_to(0, row_y)

    for x in range(size):
        move_to(x, row_y)
        target = get_tree_target(x, row_y)

        if can_harvest():
            harvest()

        if not plant_target_entity(target):
            return False

        water_if_dry(REGULAR_WATER_THRESHOLD)

    return True


def farm_tree_cycle() -> bool:
    # Run one finite checkerboard pass over every world row.
    size = get_world_size()
    rows = []

    for row_y in range(size):
        rows.append(row_y)

    results = dispatch_indexed_jobs(rows, tend_tree_row)

    for result in results:
        if not result:
            return False

    return True


# Mixed farming


def farm_mixed_cycle() -> None:
    # Run one configured mixed-farm pass over the enabled field regions.
    if ENABLE_SUNFLOWER_PATCH:
        farm_sunflower_patch()

    farm_regular_tiles()

    if ENABLE_PUMPKIN_PATCH:
        farm_pumpkin_patch()

    if ENABLE_CACTUS_PATCH:
        farm_cactus_patch()


def run_mixed_farm() -> None:
    # Continue configured mixed farming until the game run is stopped.
    move_to(0, 0)

    while True:
        farm_mixed_cycle()
