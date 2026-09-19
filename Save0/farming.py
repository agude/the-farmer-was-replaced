from cactus import farm_cactus_patch
import field
from fertilizing import fertilize_before_harvest
from farm_config import (
    ENABLE_CACTUS_PATCH,
    ENABLE_PUMPKIN_PATCH,
    ENABLE_SUNFLOWER_PATCH,
    FERTILIZE_PUMPKIN_HARVEST,
    FERTILIZE_REGULAR_HARVESTS,
    PUMPKIN_SIZE,
    PUMPKIN_START_X,
    PUMPKIN_START_Y,
    PUMPKIN_WATER_THRESHOLD,
    REGULAR_WATER_THRESHOLD,
)
from field import (
    dispatch_indexed_jobs,
    ensure_soil,
    distance_to,
    get_snake_positions,
    is_regular_target,
    move_to,
    plant_target_entity,
    target_entity_at,
    water_if_dry,
)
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


# Pumpkin farming


def pumpkin_end_x() -> int:
    # Return the inclusive right edge of the pumpkin patch.
    return PUMPKIN_START_X + PUMPKIN_SIZE - 1


def pumpkin_end_y() -> int:
    # Return the inclusive bottom edge of the pumpkin patch.
    return PUMPKIN_START_Y + PUMPKIN_SIZE - 1


def plant_pumpkin() -> bool:
    # Ensure soil and plant a pumpkin on the current tile.
    ensure_soil()
    return plant(Entities.Pumpkin)


def pumpkin_is_ready() -> bool:
    # Maintain the current pumpkin tile and report when it is mature.
    entity = get_entity_type()

    #
    # Living pumpkin.
    #
    if entity == Entities.Pumpkin:
        if can_harvest():
            return True

        water_if_dry(PUMPKIN_WATER_THRESHOLD)
        return False

    #
    # Dead pumpkin.
    #
    if entity == Entities.Dead_Pumpkin:
        if not plant_pumpkin():
            return None

        water_if_dry(PUMPKIN_WATER_THRESHOLD)
        return False

    #
    # Empty tile.
    #
    if entity == None:
        if not plant_pumpkin():
            return None

        water_if_dry(PUMPKIN_WATER_THRESHOLD)
        return False

    #
    # Some other crop is occupying a tile that now
    # belongs to the pumpkin patch.
    #
    if can_harvest():
        harvest()
        if not plant_pumpkin():
            return None

    water_if_dry(PUMPKIN_WATER_THRESHOLD)

    return False


def get_pumpkin_positions():
    # Return all pumpkin-patch positions in continuous snake order.
    return get_snake_positions(PUMPKIN_START_X, PUMPKIN_START_Y, PUMPKIN_SIZE, PUMPKIN_SIZE)


def should_scan_pumpkin_forward(positions) -> bool:
    # Return whether the first pending tile is nearer than the last.
    return field.should_scan_forward(positions, distance_to)


def wait_for_positions(positions) -> bool:
    # Revisit pending tiles until each has produced a mature pumpkin.
    #
    # A position remains pending until we have
    # personally observed a mature living pumpkin
    # there.
    #
    pending = positions

    while len(pending) > 0:
        #
        # Endgame optimization:
        #
        # Only one pumpkin remains unresolved.
        # Go there ONCE and don't move again until
        # that pumpkin succeeds.
        #
        if len(pending) == 1:
            x, y = pending[0]

            move_to(x, y)

            while True:
                readiness = pumpkin_is_ready()

                if readiness == None:
                    return False

                if readiness:
                    return True

            return None

        still_pending = []

        if should_scan_pumpkin_forward(pending):
            for i in range(len(pending)):
                x, y = pending[i]

                move_to(x, y)

                readiness = pumpkin_is_ready()

                if readiness == None:
                    return False

                if not readiness:
                    still_pending.append((x, y))

        else:
            for i in range(len(pending) - 1, -1, -1):
                x, y = pending[i]

                move_to(x, y)

                readiness = pumpkin_is_ready()

                if readiness == None:
                    return False

                if not readiness:
                    #
                    # Preserve normal snake order.
                    #
                    still_pending = [(x, y)] + still_pending

        pending = still_pending

    return True


def farm_pumpkin_patch() -> None:
    # Grow the full patch, then harvest the final mature pumpkin.
    positions = get_pumpkin_positions()

    #
    # Every position begins unresolved.
    #
    # Once a mature pumpkin is seen there, that
    # position drops out permanently.
    #
    if not wait_for_positions(positions):
        return False

    #
    # When this returns, EVERY pumpkin has been
    # observed mature.
    #
    # We're standing on the final one, so harvest
    # immediately. No redundant verification pass.
    #
    if FERTILIZE_PUMPKIN_HARVEST:
        fertilize_before_harvest()

    harvest()

    return True


def grow_pumpkin_row_until_ready(row_y: int) -> bool:
    # Grow one full-world row and return after every tile is mature.
    size = get_world_size()
    pending = []

    for x in range(size):
        pending.append(x)

    while len(pending) > 0:
        if len(pending) == 1:
            move_to(pending[0], row_y)

            while True:
                readiness = pumpkin_is_ready()

                if readiness == None:
                    return False

                if readiness:
                    return True

        still_pending = []

        if distance_to(pending[0], row_y) <= distance_to(pending[-1], row_y):
            for i in range(len(pending)):
                x = pending[i]
                move_to(x, row_y)

                readiness = pumpkin_is_ready()

                if readiness == None:
                    return False

                if not readiness:
                    still_pending.append(x)
        else:
            for i in range(len(pending) - 1, -1, -1):
                x = pending[i]
                move_to(x, row_y)

                readiness = pumpkin_is_ready()

                if readiness == None:
                    return False

                if not readiness:
                    still_pending = [x] + still_pending

        pending = still_pending

    return True


def farm_pumpkin_cycle() -> bool:
    # Grow the full world before one bulk harvest.
    size = get_world_size()
    rows = []

    for row_y in range(size):
        rows.append(row_y)

    results = dispatch_indexed_jobs(rows, grow_pumpkin_row_until_ready)

    for result in results:
        if not result:
            return False

    move_to(size - 1, size - 1)

    if not can_harvest():
        return False

    if FERTILIZE_PUMPKIN_HARVEST:
        fertilize_before_harvest()

    harvest()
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
