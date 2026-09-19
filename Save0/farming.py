import field
from fertilizing import fertilize_before_harvest
from farm_config import (
    ENABLE_CACTUS_PATCH,
    ENABLE_PUMPKIN_PATCH,
    ENABLE_SUNFLOWER_PATCH,
    POWER_TARGET,
    CACTUS_REVERSE_SORT,
    CACTUS_SIZE,
    CACTUS_START_X,
    CACTUS_START_Y,
    CACTUS_WATER_THRESHOLD,
    FERTILIZE_CACTUS_HARVEST,
    FERTILIZE_PUMPKIN_HARVEST,
    FERTILIZE_REGULAR_HARVESTS,
    PUMPKIN_SIZE,
    PUMPKIN_START_X,
    PUMPKIN_START_Y,
    PUMPKIN_WATER_THRESHOLD,
    REGULAR_WATER_THRESHOLD,
    SUNFLOWER_HEIGHT,
    SUNFLOWER_START_X,
    SUNFLOWER_START_Y,
    SUNFLOWER_WATER_THRESHOLD,
    SUNFLOWER_WIDTH,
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


# Cactus farming


def cactus_end_x() -> int:
    # Return the inclusive right edge of the cactus patch.
    return CACTUS_START_X + CACTUS_SIZE - 1


def cactus_end_y() -> int:
    # Return the inclusive top edge of the cactus patch.
    return CACTUS_START_Y + CACTUS_SIZE - 1


def plant_cactus() -> bool:
    # Ensure soil and plant a cactus on the current tile.
    ensure_soil()
    return plant(Entities.Cactus)


def maintain_cactus_tile() -> bool:
    # Prepare the current tile and report whether its cactus is mature.
    entity = get_entity_type()

    if entity == Entities.Cactus:
        if can_harvest():
            return True

        water_if_dry(CACTUS_WATER_THRESHOLD)
        return False

    if entity == Entities.Dead_Pumpkin or entity == None:
        if not plant_cactus():
            return None

        water_if_dry(CACTUS_WATER_THRESHOLD)
        return False

    # Wait for an existing crop to mature before converting this tile.
    if not can_harvest():
        water_if_dry(CACTUS_WATER_THRESHOLD)
        return False

    harvest()
    if not plant_cactus():
        return None

    water_if_dry(CACTUS_WATER_THRESHOLD)

    return False


def get_cactus_positions():
    # Return all cactus-patch positions in continuous snake order.
    return get_snake_positions(CACTUS_START_X, CACTUS_START_Y, CACTUS_SIZE, CACTUS_SIZE)


def should_scan_cactus_forward(positions) -> bool:
    # Return whether the first position is nearer than the last.
    return field.should_scan_forward(positions, distance_to)


def wait_for_cactuses(positions) -> bool:
    # Revisit positions until every cactus is fully grown.
    pending = positions

    while len(pending) > 0:
        still_pending = []

        if should_scan_cactus_forward(pending):
            for i in range(len(pending)):
                x, y = pending[i]

                move_to(x, y)

                readiness = maintain_cactus_tile()

                if readiness == None:
                    return False

                if not readiness:
                    still_pending.append((x, y))

        else:
            for i in range(len(pending) - 1, -1, -1):
                x, y = pending[i]

                move_to(x, y)

                readiness = maintain_cactus_tile()

                if readiness == None:
                    return False

                if not readiness:
                    still_pending = [(x, y)] + still_pending

        pending = still_pending

    return True


def sort_cactus_row(y: int, start_x=CACTUS_START_X, end_x=None, reverse=False) -> None:
    # Sort one row west to east with an early-terminating cocktail sort.
    if end_x == None:
        end_x = cactus_end_x()

    left_x = start_x
    right_x = end_x

    while left_x < right_x:
        swapped = False

        for x in range(left_x, right_x):
            move_to(x, y)

            if (not reverse and measure() > measure(East)) or (
                reverse and measure() < measure(East)
            ):
                swap(East)
                swapped = True

        right_x -= 1

        if not swapped:
            return

        swapped = False

        for x in range(right_x, left_x, -1):
            move_to(x, y)

            if (not reverse and measure() < measure(West)) or (
                reverse and measure() > measure(West)
            ):
                swap(West)
                swapped = True

        left_x += 1

        if not swapped:
            return


def sort_cactus_rows(
    start_x=CACTUS_START_X,
    start_y=CACTUS_START_Y,
    width=CACTUS_SIZE,
    height=CACTUS_SIZE,
    reverse=False,
) -> None:
    # Sort every row west to east with adjacent swaps.
    end_x = start_x + width - 1

    for y in range(start_y, start_y + height):
        sort_cactus_row(y, start_x, end_x, reverse)


def sort_cactus_column(x: int, start_y=CACTUS_START_Y, end_y=None, reverse=False) -> None:
    # Sort one column south to north with an early-terminating cocktail sort.
    if end_y == None:
        end_y = cactus_end_y()

    bottom_y = start_y
    top_y = end_y

    while bottom_y < top_y:
        swapped = False

        for y in range(bottom_y, top_y):
            move_to(x, y)

            if (not reverse and measure() > measure(North)) or (
                reverse and measure() < measure(North)
            ):
                swap(North)
                swapped = True

        top_y -= 1

        if not swapped:
            return

        swapped = False

        for y in range(top_y, bottom_y, -1):
            move_to(x, y)

            if (not reverse and measure() < measure(South)) or (
                reverse and measure() > measure(South)
            ):
                swap(South)
                swapped = True

        bottom_y += 1

        if not swapped:
            return


def sort_cactus_columns(
    start_x=CACTUS_START_X,
    start_y=CACTUS_START_Y,
    width=CACTUS_SIZE,
    height=CACTUS_SIZE,
    reverse=False,
) -> None:
    # Sort every column south to north with adjacent swaps.
    end_y = start_y + height - 1

    for x in range(start_x, start_x + width):
        sort_cactus_column(x, start_y, end_y, reverse)


def sort_cactuses() -> None:
    # Arrange the patch in the order required for bulk harvesting.
    sort_cactus_rows()
    sort_cactus_columns()


def grow_cactus_row_job(job) -> bool:
    # Grow one explicit row in an arbitrary cactus region.
    row_y, start_x, start_y, width, height, _ = job
    pending = []

    for x in range(start_x, start_x + width):
        pending.append(x)

    while len(pending) > 0:
        if len(pending) == 1:
            move_to(pending[0], row_y)

            while True:
                readiness = maintain_cactus_tile()

                if readiness == None:
                    return False

                if readiness:
                    return True

        still_pending = []

        if distance_to(pending[0], row_y) <= distance_to(pending[-1], row_y):
            for i in range(len(pending)):
                x = pending[i]
                move_to(x, row_y)
                readiness = maintain_cactus_tile()

                if readiness == None:
                    return False

                if not readiness:
                    still_pending.append(x)
        else:
            for i in range(len(pending) - 1, -1, -1):
                x = pending[i]
                move_to(x, row_y)
                readiness = maintain_cactus_tile()

                if readiness == None:
                    return False

                if not readiness:
                    still_pending = [x] + still_pending

        pending = still_pending

    return True


def sort_cactus_row_job(job) -> bool:
    # Sort one explicit row in an arbitrary cactus region.
    row_y, start_x, start_y, width, height, reverse = job
    sort_cactus_row(row_y, start_x, start_x + width - 1, reverse)
    return True


def sort_cactus_column_job(job) -> bool:
    # Sort one explicit column in an arbitrary cactus region.
    column_x, start_x, start_y, width, height, reverse = job
    sort_cactus_column(column_x, start_y, start_y + height - 1, reverse)
    return True


def harvest_cactus(
    weird_substance_target=None,
    fertilizer_reserve=None,
    production_enabled=None,
) -> bool:
    # Fertilize and harvest the mature cactus at the current tile.
    if not can_harvest():
        return False

    if FERTILIZE_CACTUS_HARVEST:
        fertilize_before_harvest(
            weird_substance_target,
            fertilizer_reserve,
            production_enabled,
        )

    harvest()
    return True


def farm_cactus_cycle(
    start_x=CACTUS_START_X,
    start_y=CACTUS_START_Y,
    width=CACTUS_SIZE,
    height=CACTUS_SIZE,
    reverse=False,
    weird_substance_target=None,
    fertilizer_reserve=None,
    production_enabled=None,
) -> bool:
    # Grow, sort, and bulk-harvest one explicit cactus region.
    if width <= 0 or height <= 0:
        return False

    row_jobs = []
    column_jobs = []

    for row_y in range(start_y, start_y + height):
        row_jobs.append((row_y, start_x, start_y, width, height, reverse))

    for column_x in range(start_x, start_x + width):
        column_jobs.append((column_x, start_x, start_y, width, height, reverse))

    growth_results = dispatch_indexed_jobs(row_jobs, grow_cactus_row_job)

    for result in growth_results:
        if not result:
            return False

    row_results = dispatch_indexed_jobs(row_jobs, sort_cactus_row_job)

    for result in row_results:
        if not result:
            return False

    column_results = dispatch_indexed_jobs(column_jobs, sort_cactus_column_job)

    for result in column_results:
        if not result:
            return False

    move_to(start_x, start_y)
    return harvest_cactus(
        weird_substance_target,
        fertilizer_reserve,
        production_enabled,
    )


def farm_cactus_patch() -> bool:
    # Grow, sort, and bulk-harvest the cactus patch.
    return farm_cactus_cycle(
        CACTUS_START_X,
        CACTUS_START_Y,
        CACTUS_SIZE,
        CACTUS_SIZE,
        CACTUS_REVERSE_SORT,
    )


# Sunflower farming


SUNFLOWER_MIN_PETALS = 7
SUNFLOWER_MAX_PETALS = 15
SUNFLOWER_MIN_REMAINING = 9


def sunflower_end_x() -> int:
    # Return the inclusive right edge of the sunflower patch.
    return SUNFLOWER_START_X + SUNFLOWER_WIDTH - 1


def sunflower_end_y() -> int:
    # Return the inclusive top edge of the sunflower patch.
    return SUNFLOWER_START_Y + SUNFLOWER_HEIGHT - 1


def get_sunflower_positions():
    # Return patch positions in continuous snake order.
    return get_snake_positions(
        SUNFLOWER_START_X,
        SUNFLOWER_START_Y,
        SUNFLOWER_WIDTH,
        SUNFLOWER_HEIGHT,
    )


def should_scan_sunflower_forward(positions) -> bool:
    # Return whether the first position is nearer than the last.
    return field.should_scan_forward(positions, distance_to)


def plant_sunflower() -> bool:
    # Plant and water a sunflower on the current tile.
    ensure_soil()
    if not plant(Entities.Sunflower):
        return False

    water_if_dry(SUNFLOWER_WATER_THRESHOLD)
    return True


def prepare_sunflower_tile() -> bool:
    # Replace a previous crop, or report that it must mature first.
    entity = get_entity_type()

    if entity == Entities.Sunflower:
        water_if_dry(SUNFLOWER_WATER_THRESHOLD)
        return True

    if entity == Entities.Dead_Pumpkin or entity == None:
        return plant_sunflower()

    if not can_harvest():
        water_if_dry(SUNFLOWER_WATER_THRESHOLD)
        return None

    harvest()
    return plant_sunflower()


def plant_and_measure_sunflowers(positions):
    # Plant every sunflower and measure each one exactly once.
    positions_by_petals = [[], [], [], [], [], [], [], [], []]
    pending = positions

    while len(pending) > 0:
        still_pending = []

        if should_scan_sunflower_forward(pending):
            for i in range(len(pending)):
                x, y = pending[i]

                move_to(x, y)

                preparation = prepare_sunflower_tile()

                if preparation:
                    petals = measure()
                    positions_by_petals[petals - SUNFLOWER_MIN_PETALS].append((x, y))
                elif preparation == None:
                    still_pending.append((x, y))
                else:
                    return None

        else:
            for i in range(len(pending) - 1, -1, -1):
                x, y = pending[i]

                move_to(x, y)

                preparation = prepare_sunflower_tile()

                if preparation:
                    petals = measure()
                    positions_by_petals[petals - SUNFLOWER_MIN_PETALS].append((x, y))
                elif preparation == None:
                    still_pending = [(x, y)] + still_pending
                else:
                    return None

        pending = still_pending

    return positions_by_petals


def wait_for_sunflowers(positions) -> None:
    # Revisit positions until every sunflower is mature.
    pending = positions

    while len(pending) > 0:
        still_pending = []

        if should_scan_sunflower_forward(pending):
            for i in range(len(pending)):
                x, y = pending[i]

                move_to(x, y)

                if not can_harvest():
                    water_if_dry(SUNFLOWER_WATER_THRESHOLD)
                    still_pending.append((x, y))

        else:
            for i in range(len(pending) - 1, -1, -1):
                x, y = pending[i]

                move_to(x, y)

                if not can_harvest():
                    water_if_dry(SUNFLOWER_WATER_THRESHOLD)
                    still_pending = [(x, y)] + still_pending

        pending = still_pending


def harvest_sunflowers(positions_by_petals, harvest_count):
    # Harvest the highest-petal batch while leaving nine flowers behind.
    harvested_positions = []

    for petals in range(SUNFLOWER_MAX_PETALS, SUNFLOWER_MIN_PETALS - 1, -1):
        positions = positions_by_petals[petals - SUNFLOWER_MIN_PETALS]

        for i in range(len(positions)):
            if len(harvested_positions) >= harvest_count:
                return harvested_positions

            x, y = positions[i]

            move_to(x, y)
            harvest()
            harvested_positions.append((x, y))

    return harvested_positions


def replant_sunflowers(positions) -> None:
    # Replant the harvested batch after all harvests finish.
    for i in range(len(positions)):
        x, y = positions[i]

        move_to(x, y)
        plant_sunflower()


def needs_power() -> bool:
    # Return whether the farm should harvest another sunflower cycle.
    return num_items(Items.Power) < POWER_TARGET


def farm_sunflower_patch() -> bool:
    # Replenish power with one complete measured-petal harvest cycle.
    if not needs_power():
        return None

    positions = get_sunflower_positions()
    positions_by_petals = plant_and_measure_sunflowers(positions)

    if positions_by_petals == None:
        return False

    wait_for_sunflowers(positions)
    harvest_count = len(positions) - SUNFLOWER_MIN_REMAINING
    harvested_positions = harvest_sunflowers(positions_by_petals, harvest_count)
    replant_sunflowers(harvested_positions)
    return True


def measure_sunflower_when_ready() -> int:
    # Poll one planted sunflower until it is mature, then measure it.
    while True:
        if can_harvest():
            return measure()

        water_if_dry(SUNFLOWER_WATER_THRESHOLD)


def grow_sunflower_row(row_y: int):
    # Plant, mature, and measure one explicit full-world row.
    size = get_world_size()
    pending = []

    for x in range(size):
        pending.append(x)

    while len(pending) > 0:
        still_pending = []

        for i in range(len(pending)):
            x = pending[i]
            move_to(x, row_y)
            preparation = prepare_sunflower_tile()

            if preparation:
                continue

            if preparation == None:
                still_pending.append(x)
            else:
                return None

        pending = still_pending

    positions_by_petals = [[], [], [], [], [], [], [], [], []]

    for x in range(size):
        move_to(x, row_y)
        petals = measure_sunflower_when_ready()
        positions_by_petals[petals - SUNFLOWER_MIN_PETALS].append((x, row_y))

    return positions_by_petals


def combine_row_measurements(row_measurements):
    # Merge every worker's petal buckets without rescanning the farm.
    positions_by_petals = [[], [], [], [], [], [], [], [], []]

    for row in row_measurements:
        for petals in range(len(positions_by_petals)):
            for position in row[petals]:
                positions_by_petals[petals].append(position)

    return positions_by_petals


def harvest_sunflower_position(position) -> bool:
    # Harvest one selected sunflower position.
    x, y = position
    move_to(x, y)
    harvest()
    return True


def replant_sunflower_position(position) -> bool:
    # Replant one selected sunflower position after harvesting completes.
    x, y = position
    move_to(x, y)
    return plant_sunflower()


def harvest_tier_in_parallel(positions) -> bool:
    # Harvest equal-petal positions together and wait before the next tier.
    results = dispatch_indexed_jobs(positions, harvest_sunflower_position)

    for result in results:
        if not result:
            return False

    return True


def replant_positions_in_parallel(positions) -> bool:
    # Replant only after every selected harvest has completed.
    results = dispatch_indexed_jobs(positions, replant_sunflower_position)

    for result in results:
        if not result:
            return False

    return True


def harvest_full_sunflower_tiers(positions_by_petals, harvest_count):
    # Harvest globally from highest petal count while leaving nine flowers.
    harvested_positions = []

    for petals in range(SUNFLOWER_MAX_PETALS, SUNFLOWER_MIN_PETALS - 1, -1):
        positions = positions_by_petals[petals - SUNFLOWER_MIN_PETALS]
        tier_positions = []

        for position in positions:
            if len(harvested_positions) + len(tier_positions) >= harvest_count:
                break

            tier_positions.append(position)

        if len(tier_positions) > 0:
            if not harvest_tier_in_parallel(tier_positions):
                return None

            for position in tier_positions:
                harvested_positions.append(position)

        if len(harvested_positions) >= harvest_count:
            return harvested_positions

    return harvested_positions


def farm_sunflower_cycle() -> bool:
    # Run one finite full-field power cycle and leave nine flowers mature.
    size = get_world_size()
    if size * size < SUNFLOWER_MIN_REMAINING + 1:
        return False

    rows = []

    for row_y in range(size):
        rows.append(row_y)

    row_measurements = dispatch_indexed_jobs(rows, grow_sunflower_row)

    for row in row_measurements:
        if row == None:
            return False

    positions_by_petals = combine_row_measurements(row_measurements)
    harvest_count = size * size - SUNFLOWER_MIN_REMAINING
    harvested_positions = harvest_full_sunflower_tiers(
        positions_by_petals,
        harvest_count,
    )

    if harvested_positions == None:
        return False

    return replant_positions_in_parallel(harvested_positions)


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
