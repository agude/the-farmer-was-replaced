import field
from field import (
    ENABLE_CACTUS_PATCH,
    ENABLE_PUMPKIN_PATCH,
    ENABLE_SUNFLOWER_PATCH,
    CACTUS_SIZE,
    CACTUS_START_X,
    CACTUS_START_Y,
    PUMPKIN_SIZE,
    PUMPKIN_START_X,
    PUMPKIN_START_Y,
    SUNFLOWER_HEIGHT,
    SUNFLOWER_START_X,
    SUNFLOWER_START_Y,
    SUNFLOWER_WIDTH,
    dispatch_indexed_jobs,
    ensure_ground_for_entity,
    ensure_soil,
    distance_to,
    get_snake_positions,
    is_regular_target,
    move_to,
    plant_target_entity,
    target_entity_at,
    water_if_dry,
)

# Farming policy and target settings.
# Farming policy and target settings.
BONE_TARGET = 2000000
DINOSAUR_CACTUS_RESERVE = 0
ENABLE_DINOSAUR_FARM = True


CACTUS_REVERSE_SORT = False
CACTUS_WATER_THRESHOLD = 0.2
FERTILIZE_CACTUS_HARVEST = True
FERTILIZE_PUMPKIN_HARVEST = True
FERTILIZE_REGULAR_HARVESTS = False
FERTILIZER_RESERVE = 0
ENABLE_WEIRD_SUBSTANCE_PRODUCTION = True
WEIRD_SUBSTANCE_TARGET = 100000


GOLD_TARGET = 10000000
POWER_TARGET = 100000000000
PUMPKIN_WATER_THRESHOLD = 1
REGULAR_WATER_THRESHOLD = 0.3
SUNFLOWER_WATER_THRESHOLD = 1
WEIRD_SUBSTANCE_RESERVE = 0


MIXED_FARM = "MIXED_FARM"


# Fertilizer policy


def should_produce_weird_substance(
    weird_substance_target=None,
    fertilizer_reserve=None,
    production_enabled=None,
) -> bool:
    if production_enabled == None:
        production_enabled = ENABLE_WEIRD_SUBSTANCE_PRODUCTION

    if not production_enabled:
        return False

    if weird_substance_target == None:
        weird_substance_target = WEIRD_SUBSTANCE_TARGET

    if fertilizer_reserve == None:
        fertilizer_reserve = FERTILIZER_RESERVE

    if num_items(Items.Weird_Substance) >= weird_substance_target:
        return False

    return num_items(Items.Fertilizer) > fertilizer_reserve


def fertilize_before_harvest(
    weird_substance_target=None,
    fertilizer_reserve=None,
    production_enabled=None,
) -> bool:
    if not should_produce_weird_substance(
        weird_substance_target,
        fertilizer_reserve,
        production_enabled,
    ):
        return False

    return use_item(Items.Fertilizer)


# Regular and specialized farming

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


# Persistent row farming


PERSISTENT_STOP_X = 0
PERSISTENT_STOP_Y = 0


def get_persistent_row_groups(rows):
    # Assign rows across the available drones for the lifetime of a run.
    if len(rows) == 0:
        return []

    worker_count = max_drones()
    if worker_count <= 0:
        worker_count = 1
    if worker_count > len(rows):
        worker_count = len(rows)

    groups = []
    for _index in range(worker_count):
        groups.append([])

    for index in range(len(rows)):
        groups[index % worker_count].append(rows[index])

    return groups


def initialize_persistent_farm_signal() -> None:
    # Reserve an empty grassland tile for the shared stop signal.
    move_to(PERSISTENT_STOP_X, PERSISTENT_STOP_Y)

    if get_entity_type() != None:
        # The control tile is intentionally cleared before persistent farming.
        harvest()

    if get_ground_type() == Grounds.Soil:
        till()


def signal_persistent_farm_failure() -> None:
    # Soil at the control tile tells every independent drone to stop.
    move_to(PERSISTENT_STOP_X, PERSISTENT_STOP_Y)

    if get_entity_type() != None:
        harvest()

    if get_ground_type() == Grounds.Grassland:
        till()


def persistent_farm_has_failed() -> bool:
    # Poll the shared farm-state signal between row passes.
    move_to(PERSISTENT_STOP_X, PERSISTENT_STOP_Y)
    return get_ground_type() == Grounds.Soil


def supervise_persistent_farm_workers(worker_handles) -> bool:
    # A persistent worker returning means its farming loop failed.
    for worker in worker_handles:
        if has_finished(worker):
            return False

    return True


def wait_for_persistent_farm_workers(worker_handles) -> None:
    # Join every child after the stop signal makes its loop terminate.
    for worker in worker_handles:
        wait_for(worker)


def stop_persistent_farm_workers(worker_handles) -> None:
    # Signal all children before waiting so no worker remains active.
    signal_persistent_farm_failure()
    wait_for_persistent_farm_workers(worker_handles)


def run_persistent_row_jobs(rows, child_loop, parent_cycle) -> bool:
    # Start child loops once, then let the parent perform its own row group.
    groups = get_persistent_row_groups(rows)
    if len(groups) == 0:
        return False

    initialize_persistent_farm_signal()
    parent_rows = []
    worker_handles = []

    for index in range(len(groups) - 1):
        worker = spawn_drone(child_loop, groups[index])

        if worker == None:
            for row_y in groups[index]:
                parent_rows.append(row_y)
        else:
            worker_handles.append(worker)

    for row_y in groups[len(groups) - 1]:
        parent_rows.append(row_y)

    while True:
        if not parent_cycle(parent_rows):
            stop_persistent_farm_workers(worker_handles)
            return False

        if not supervise_persistent_farm_workers(worker_handles):
            stop_persistent_farm_workers(worker_handles)
            return False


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


def harvest_grass_row(row_y: int, preserve_stop_tile: bool = False) -> None:
    # Harvest one complete row and leave the drone at its row start.
    size = get_world_size()
    move_to(0, row_y)
    change_hat(random_color_hat())

    for x in range(size):
        if preserve_stop_tile and x == PERSISTENT_STOP_X and row_y == PERSISTENT_STOP_Y:
            continue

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


def tend_hay_rows(rows) -> bool:
    # Complete one pass over the rows owned by the current drone.
    if persistent_farm_has_failed():
        return False

    for row_y in rows:
        harvest_grass_row(row_y, True)

    return True


def run_hay_rows(rows) -> bool:
    # Keep one drone on its assigned hay rows for the entire run.
    while True:
        if not tend_hay_rows(rows):
            return False


def farm_hay_continuously() -> bool:
    # Start one persistent worker group for each available drone.
    rows = []
    size = get_world_size()

    for row_y in range(size):
        rows.append(row_y)

    return run_persistent_row_jobs(rows, run_hay_rows, tend_hay_rows)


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
    return get_tree_bush_target(x, y)


def get_tree_bush_target(x: int, y: int):
    # Return the checkerboard entity for a Tree-and-Bush field.
    if (x + y) % 2 == 0:
        return Entities.Tree

    return Entities.Bush


def get_tree_bush_row_jobs(world_size: int):
    # Return one row job for every coordinate row in the field.
    rows = []

    for row_y in range(world_size):
        rows.append(row_y)

    return rows


def get_weird_substance_target(x: int, y: int, world_size: int):
    # Use Carrot centers so each application infects four neighboring Trees.
    if is_weird_substance_center(x, y, world_size):
        return Entities.Carrot

    return get_tree_bush_target(x, y)


def maintain_tree_bush_tile(target) -> bool:
    # Prepare one field tile and report whether it is mature.
    entity = get_entity_type()

    if entity != target:
        if entity != None:
            # Harvesting here intentionally clears an incorrect occupant.
            harvest()
            if get_entity_type() != None:
                return None

        if not ensure_ground_for_entity(target):
            return None

        if not plant(target):
            return None

        if get_entity_type() != target:
            return None

    water_if_dry(REGULAR_WATER_THRESHOLD)
    return can_harvest()


def prepare_weird_substance_row(row_y: int) -> bool:
    # Prepare and mature one row of the Weird Substance field.
    size = get_world_size()
    pending = []

    for x in range(size):
        pending.append(x)

    while len(pending) > 0:
        still_pending = []

        for x in pending:
            move_to(x, row_y)
            target = get_weird_substance_target(x, row_y, size)
            readiness = maintain_tree_bush_tile(target)

            if readiness == None:
                return False

            if not readiness:
                still_pending.append(x)

        pending = still_pending

    return True


def prepare_weird_substance_field() -> bool:
    # Prepare and mature the complete field before infection begins.
    rows = get_tree_bush_row_jobs(get_world_size())
    results = dispatch_indexed_jobs(rows, prepare_weird_substance_row)

    for result in results:
        if not result:
            return False

    return True


def apply_weird_substance_mask() -> int:
    # Apply as much of the safe mask as usable seed inventory permits.
    centers = get_weird_substance_centers(get_world_size())
    application_count = get_weird_substance_application_count(
        num_items(Items.Weird_Substance),
        WEIRD_SUBSTANCE_RESERVE,
        len(centers),
    )

    successful_applications = 0

    for index in range(application_count):
        row, column = centers[index]
        move_to(column, row)

        if get_entity_type() != Entities.Carrot:
            return successful_applications

        if not use_item(Items.Weird_Substance):
            return successful_applications

        successful_applications += 1

    return successful_applications


def harvest_weird_substance_row(row_y: int) -> bool:
    # Harvest every mature Weird Substance field tile exactly once.
    size = get_world_size()

    for x in range(size):
        move_to(x, row_y)

        if not can_harvest():
            return False

        harvest()

        if get_entity_type() != None:
            return False

    return True


def harvest_weird_substance_field() -> bool:
    # Harvest the complete field and join every row worker first.
    rows = get_tree_bush_row_jobs(get_world_size())
    results = dispatch_indexed_jobs(rows, harvest_weird_substance_row)

    for result in results:
        if not result:
            return False

    return True


def farm_weird_substance_cycle() -> bool:
    # Prepare, infect, harvest, and account for one complete field cycle.
    starting_amount = num_items(Items.Weird_Substance)

    if not prepare_weird_substance_field():
        quick_print("Weird Substance preparation failed")
        return False

    seeds_before_application = num_items(Items.Weird_Substance)
    expected_applications = get_weird_substance_application_count(
        seeds_before_application,
        WEIRD_SUBSTANCE_RESERVE,
        len(get_weird_substance_centers(get_world_size())),
    )
    successful_applications = apply_weird_substance_mask()
    after_application = num_items(Items.Weird_Substance)
    seed_count = seeds_before_application - after_application

    if (
        expected_applications <= 0
        or successful_applications != expected_applications
        or seed_count != successful_applications
    ):
        quick_print(
            "Weird Substance infection failed: applied="
            + str(successful_applications)
            + ", expected="
            + str(expected_applications)
        )
        return False

    if not harvest_weird_substance_field():
        quick_print("Weird Substance harvest failed")
        return False

    final_amount = num_items(Items.Weird_Substance)
    inventory_delta = final_amount - starting_amount

    if inventory_delta <= 0:
        quick_print(
            "Weird Substance cycle failed: seeds="
            + str(seed_count)
            + ", delta="
            + str(inventory_delta)
        )
        return False

    return True


def tend_tree_row(row_y: int, preserve_stop_tile: bool = False) -> bool:
    # Tend one complete checkerboard row and return after one pass.
    size = get_world_size()
    move_to(0, row_y)

    for x in range(size):
        if preserve_stop_tile and x == PERSISTENT_STOP_X and row_y == PERSISTENT_STOP_Y:
            continue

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


def tend_tree_rows(rows) -> bool:
    # Complete one pass over the rows owned by the current drone.
    if persistent_farm_has_failed():
        return False

    for row_y in rows:
        if not tend_tree_row(row_y, True):
            return False

    return True


def run_tree_rows(rows) -> bool:
    # Keep one drone on its assigned tree-and-bush rows for the entire run.
    while True:
        if not tend_tree_rows(rows):
            signal_persistent_farm_failure()
            return False


def farm_tree_continuously() -> bool:
    # Start one persistent worker group for each available drone.
    rows = []
    size = get_world_size()

    for row_y in range(size):
        rows.append(row_y)

    return run_persistent_row_jobs(rows, run_tree_rows, tend_tree_rows)


# Weird Substance infection geometry


def get_weird_substance_application_count(
    inventory: int,
    reserve: int,
    center_count: int,
) -> int:
    # Limit applications to both usable inventory and safe Carrot centers.
    usable_seed = inventory - reserve

    if usable_seed <= 0:
        return 0

    if usable_seed > center_count:
        return center_count

    return usable_seed


def is_weird_substance_center(x: int, y: int, world_size: int) -> bool:
    # Identify Carrot centers without rebuilding the complete center list.
    if world_size < 4 or world_size % 4 != 0:
        return False

    if y % 2 != 0:
        return False

    return x % 4 == y % 4 + 1


def get_weird_substance_footprint(row: int, column: int, world_size: int):
    # Return the five wrapped cells toggled by one Weird Substance use.
    return [
        (row, column),
        ((row - 1) % world_size, column),
        ((row + 1) % world_size, column),
        (row, (column - 1) % world_size),
        (row, (column + 1) % world_size),
    ]


def has_distinct_cells(cells) -> bool:
    # Return whether a footprint contains five different cells.
    if len(cells) != 5:
        return False

    for index in range(len(cells)):
        if cells[index] in cells[:index]:
            return False

    return True


def footprint_overlaps(first_cells, second_cells) -> bool:
    # Return whether two application footprints share a cell.
    for cell in first_cells:
        if cell in second_cells:
            return True

    return False


def get_weird_substance_centers(world_size: int):
    # Return non-overlapping Carrot centers; Bush centers would create mazes.
    if world_size < 4 or world_size % 4 != 0:
        return []

    centers = []
    used_cells = []
    row_index = 0

    for row in range(0, world_size, 2):
        first_column = (row_index % 2) * 2 + 1
        row_centers = []
        row_cells = []

        for column in range(first_column, world_size, 4):
            footprint = get_weird_substance_footprint(row, column, world_size)

            if not has_distinct_cells(footprint):
                break

            if footprint_overlaps(footprint, row_cells):
                break

            row_centers.append((row, column))
            row_cells += footprint

        if len(row_centers) == 0:
            break

        if footprint_overlaps(row_cells, used_cells):
            break

        centers += row_centers
        used_cells += row_cells
        row_index += 1

    return centers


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


# Dinosaur farming


def get_apple_cactus_cost() -> int:
    # Return zero when the Apple cost is unavailable or malformed.
    cost = get_cost(Entities.Apple)

    if cost == None:
        return 0

    for item in cost:
        if item == Items.Cactus:
            cactus_cost = cost[item]

            if cactus_cost > 0:
                return cactus_cost

    return 0


def get_full_run_cactus_cost(world_size: int, apple_cost: int) -> int:
    # Budget one apple for every tile in the field.
    return world_size * world_size * apple_cost


def can_fund_dinosaur_run(run_cost: int) -> bool:
    # Keep the configured cactus reserve untouched.
    return num_items(Items.Cactus) >= (run_cost + DINOSAUR_CACTUS_RESERVE)


def move_steps(direction, count: int) -> bool:
    # Let the failed move provide the termination signal.
    for _i in range(count):
        if not move(direction):
            return False

    return True


def traverse_dinosaur_cycle(world_size: int) -> bool:
    # Stream the fixed Hamiltonian cycle until the tail blocks movement.
    while True:
        if not move_steps(North, world_size - 1):
            return False

        for column in range(1, world_size):
            if not move_steps(East, 1):
                return False

            if column % 2:
                if not move_steps(South, world_size - 2):
                    return False

            else:
                if not move_steps(North, world_size - 2):
                    return False

        if not move_steps(South, 1):
            return False

        if not move_steps(West, world_size - 1):
            return False


def grow_full_dinosaur_tail(world_size: int) -> None:
    # Follow the cycle until the completed tail blocks the next move.
    traverse_dinosaur_cycle(world_size)


def run_dinosaur_once(world_size: int) -> bool:
    # Clear only after farm_dinosaurs has completed all safety checks.
    clear()
    change_hat(Hats.Dinosaur_Hat)

    if get_entity_type() != Entities.Apple:
        change_hat(Hats.Straw_Hat)
        return False

    grow_full_dinosaur_tail(world_size)
    change_hat(Hats.Straw_Hat)
    return True


def farm_dinosaurs() -> bool:
    # Run isolated full-field dinosaur cycles until the bone target is met.
    if not ENABLE_DINOSAUR_FARM:
        return False

    if num_items(Items.Bone) >= BONE_TARGET:
        return True

    if num_unlocked(Unlocks.Dinosaurs) == 0:
        return False

    apple_cost = get_apple_cactus_cost()

    if apple_cost <= 0:
        return False

    world_size = get_world_size()

    if world_size < 2 or world_size % 2:
        return False

    run_cost = get_full_run_cactus_cost(world_size, apple_cost)

    if not can_fund_dinosaur_run(run_cost):
        return False

    while num_items(Items.Bone) < BONE_TARGET:
        if not can_fund_dinosaur_run(run_cost):
            return False

        if not run_dinosaur_once(world_size):
            return False

    return True


# Fresh maze farming


def get_maze_substance_cost() -> int:
    # Return the full-field cost, or zero when mazes are unavailable.
    maze_level = num_unlocked(Unlocks.Mazes)

    if maze_level == 0:
        return 0

    world_size = get_world_size()
    return world_size * 2 ** (maze_level - 1)


def can_fund_maze(substance_cost: int, substance_reserve: int) -> bool:
    # Keep the caller's Weird Substance reserve untouched.
    return num_items(Items.Weird_Substance) >= (substance_cost + substance_reserve)


def create_maze(substance_cost: int) -> bool:
    # Turn the current tile into a fresh full-field maze.
    if not ensure_ground_for_entity(Entities.Bush):
        return False

    if not plant(Entities.Bush):
        return False

    return use_item(Items.Weird_Substance, substance_cost)


def solve_maze() -> bool:
    # Follow the right wall through a fresh maze without crossing hedges.
    directions = [North, East, South, West]
    facing = 0

    while get_entity_type() != Entities.Treasure:
        right = (facing + 1) % 4

        if move(directions[right]):
            facing = right
            continue

        if move(directions[facing]):
            continue

        left = (facing - 1) % 4

        if move(directions[left]):
            facing = left
            continue

        reverse = (facing + 2) % 4

        if not move(directions[reverse]):
            return False

        facing = reverse

    if get_entity_type() != Entities.Treasure:
        return False

    harvest()
    return True


def farm_mazes(gold_target=None, substance_reserve=None) -> bool:
    # Create fresh mazes until the caller's target or reserve is reached.
    if gold_target == None:
        gold_target = GOLD_TARGET

    if substance_reserve == None:
        substance_reserve = WEIRD_SUBSTANCE_RESERVE

    if num_items(Items.Gold) >= gold_target:
        return True

    substance_cost = get_maze_substance_cost()

    if substance_cost == 0:
        return False

    if not can_fund_maze(substance_cost, substance_reserve):
        return False

    # Reset the farm before producing a full-field maze.
    clear()
    completed_maze = False

    while num_items(Items.Gold) < gold_target:
        substance_cost = get_maze_substance_cost()

        if substance_cost == 0:
            return completed_maze

        if not can_fund_maze(substance_cost, substance_reserve):
            return completed_maze

        if not create_maze(substance_cost):
            return False

        if not solve_maze():
            return False

        completed_maze = True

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


# Live resource-cost helpers


def get_valid_cost(target, allow_empty=False):
    # Return a live cost map, or report why it is unusable.
    cost = get_cost(target)

    if cost == None:
        quick_print("Missing resource cost")
        return None

    if len(cost) == 0:
        if allow_empty:
            return cost

        quick_print("Missing resource cost")
        return None

    for item in cost:
        amount = cost[item]

        if amount == None or amount <= 0:
            quick_print("Malformed resource cost")
            return None

    return cost


def get_top_hat_cost():
    # Read the current Top Hat requirement from the installed game.
    return get_valid_cost(Unlocks.Top_Hat)


def get_planting_budget(entity, width: int, height: int):
    # Scale a live per-tile planting cost by explicit region geometry.
    cost = get_valid_cost(entity, True)

    if cost == None or width <= 0 or height <= 0:
        if cost != None:
            quick_print("Invalid planting region")
        return None

    tile_count = width * height
    budget = {}

    for item in cost:
        budget[item] = cost[item] * tile_count

    return budget


def get_required_inventory(cost, protected_inventory=None, cycle_budget=None):
    # Combine a live cost with protected balances and the next cycle budget.
    if cost == None:
        quick_print("Missing required inventory cost")
        return None

    required = {}

    for item in cost:
        required[item] = cost[item]

    if protected_inventory != None:
        for item in protected_inventory:
            if item in required:
                required[item] = required[item] + protected_inventory[item]
            else:
                required[item] = protected_inventory[item]

    if cycle_budget != None:
        for item in cycle_budget:
            if item in required:
                required[item] = required[item] + cycle_budget[item]
            else:
                required[item] = cycle_budget[item]

    return required


def can_afford_cost(cost, protected_inventory=None, cycle_budget=None) -> bool:
    # Check live inventory against protected balances and one cycle budget.
    required = get_required_inventory(cost, protected_inventory, cycle_budget)

    if required == None:
        return False

    for item in required:
        if num_items(item) < required[item]:
            return False

    return True


def farm_weird_substance_bootstrap() -> bool:
    # Use one bounded fertilizer cactus cycle only when seed inventory is empty.
    if num_items(Items.Weird_Substance) > WEIRD_SUBSTANCE_RESERVE:
        return True

    if not should_produce_weird_substance():
        quick_print("Weird Substance bootstrap unavailable")
        return False

    starting_amount = num_items(Items.Weird_Substance)
    completed = farm_cactus_cycle(
        CACTUS_START_X,
        CACTUS_START_Y,
        CACTUS_SIZE,
        CACTUS_SIZE,
        CACTUS_REVERSE_SORT,
        WEIRD_SUBSTANCE_TARGET,
        FERTILIZER_RESERVE,
        ENABLE_WEIRD_SUBSTANCE_PRODUCTION,
    )

    if not completed:
        quick_print("Weird Substance bootstrap failed")
        return False

    final_amount = num_items(Items.Weird_Substance)

    if final_amount <= starting_amount:
        quick_print("Weird Substance bootstrap made no progress")
        return False

    if final_amount <= WEIRD_SUBSTANCE_RESERVE:
        quick_print("Weird Substance bootstrap did not create usable seed")
        return False

    return True


# Generic farming dispatch


def farm_weird_substance() -> bool:
    # Repeat bounded Tree-heavy cycles until the configured target is reached.
    if not ENABLE_WEIRD_SUBSTANCE_PRODUCTION:
        quick_print("Weird Substance production disabled")
        return False

    if num_items(Items.Weird_Substance) >= WEIRD_SUBSTANCE_TARGET:
        return True

    while num_items(Items.Weird_Substance) < WEIRD_SUBSTANCE_TARGET:
        if num_items(Items.Weird_Substance) <= WEIRD_SUBSTANCE_RESERVE:
            if not farm_weird_substance_bootstrap():
                return False

            continue

        if not farm_weird_substance_cycle():
            return False

    return True


def farm(target) -> bool:
    # Run the configured producer continuously until it reports failure.
    if (
        target != Items.Hay
        and target != Items.Wood
        and target != Items.Carrot
        and target != Items.Pumpkin
        and target != Items.Cactus
        and target != Items.Power
        and target != Items.Bone
        and target != Items.Gold
        and target != Items.Weird_Substance
        and target != MIXED_FARM
    ):
        quick_print("Unsupported farming target")
        return False

    if target == MIXED_FARM:
        run_mixed_farm()
        return True

    if target == Items.Bone:
        result = farm_dinosaurs()
        if not result:
            quick_print("Farming cycle failed")
        return result

    if target == Items.Gold:
        result = farm_mazes()
        if not result:
            quick_print("Farming cycle failed")
        return result

    if target == Items.Weird_Substance:
        return farm_weird_substance()
    if target == Items.Hay:
        result = farm_hay_continuously()
        if not result:
            quick_print("Farming cycle failed")
        return result
    if target == Items.Wood:
        result = farm_tree_continuously()
        if not result:
            quick_print("Farming cycle failed")
        return result
    if target == Items.Carrot:
        producer = farm_carrot_cycle
    elif target == Items.Pumpkin:
        producer = farm_pumpkin_cycle
    elif target == Items.Cactus:
        producer = farm_cactus_patch
    else:
        producer = farm_sunflower_cycle

    while True:
        if not producer():
            quick_print("Farming cycle failed")
            return False
