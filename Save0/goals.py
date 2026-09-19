from farming import CACTUS_REVERSE_SORT
from farming import POWER_TARGET
from farming import can_afford_cost
from farming import farm_cactus_cycle
from farming import farm_carrot_cycle
from farming import farm_hay_cycle
from farming import farm_mazes
from farming import farm_pumpkin_cycle
from farming import farm_sunflower_cycle
from farming import farm_tree_cycle
from farming import get_full_run_cactus_cost
from farming import get_maze_substance_cost
from farming import get_planting_budget
from farming import get_required_inventory
from farming import get_top_hat_cost
from farming import traverse_dinosaur_cycle
from field import ensure_ground_for_entity
from field import move_to


# Achievement configuration
# Constants shared by achievement and leaderboard runners.

ACHIEVEMENT_HAY_TARGET = 200000000
ACHIEVEMENT_CARROT_TARGET = 200000000
ACHIEVEMENT_PUMPKIN_TARGET = 20000000
ACHIEVEMENT_CACTUS_TARGET = 20000000
ACHIEVEMENT_BONES_TARGET = 1000000
ACHIEVEMENT_GOLD_TARGET = 2000000


DEBUG_OUTPUT = False
BENCHMARK_MODE = False
ENABLE_MAZE_PLACEMENT_PROBE = False


MAZE_REGION_SIZE = 4
MAZE_REGION_COLUMNS = 8
MAZE_REGION_ROWS = 4
MAZE_REGION_COUNT = 32


# Achievement metrics
# Import-safe measurements for achievement runner throughput.


def start_item_measurement(item) -> int:
    # Capture the inventory balance before the runner starts producing.
    return num_items(item)


def get_item_delta(item, starting_amount: int) -> int:
    # Subtract the starting balance so existing inventory is not counted.
    return num_items(item) - starting_amount


def start_time_measurement():
    # Capture the game clock at the same boundary as the item measurement.
    return get_time()


def get_elapsed_time(starting_time):
    # Treat clock wrap and a stalled clock as zero usable elapsed time.
    elapsed_time = get_time() - starting_time

    if elapsed_time <= 0:
        return 0

    return elapsed_time


def get_items_per_minute(item_delta: int, elapsed_time) -> float:
    # Avoid a division by zero when a measurement window has no duration.
    if elapsed_time <= 0:
        return 0

    return item_delta * 60 / elapsed_time


# Healer goal
# Import-safe operations for the finite Healer achievement runner.


def clear_neighbor(direction, opposite) -> bool:
    if not move(direction):
        return False

    cleared = True
    if get_entity_type() != None:
        # An unguarded harvest intentionally clears the neighboring plant.
        harvest()
        cleared = get_entity_type() == None

    if not move(opposite):
        return False

    return cleared


def isolate_healer_tile() -> bool:
    return (
        clear_neighbor(East, West)
        and clear_neighbor(North, South)
        and clear_neighbor(West, East)
        and clear_neighbor(South, North)
    )


def prepare_healer_tile() -> bool:
    entity = get_entity_type()

    if entity == Entities.Grass:
        return True

    if entity != None:
        # Harvesting an unready entity intentionally clears only this tile.
        harvest()
        if get_entity_type() != None:
            quick_print("Healer failed: isolated tile could not be cleared")
            return False

    if get_ground_type() != Grounds.Grassland:
        till()
        if get_ground_type() != Grounds.Grassland:
            quick_print("Healer failed: isolated tile is not Grassland")
            return False

    if not plant(Entities.Grass):
        quick_print("Healer failed: could not plant the test grass")
        return False

    if get_entity_type() != Entities.Grass:
        quick_print("Healer failed: test plant was not established")
        return False

    return True


def run_healer() -> bool:
    if num_items(Items.Fertilizer) <= 0:
        quick_print("Healer failed: Fertilizer is unavailable")
        return False

    if num_items(Items.Weird_Substance) <= 0:
        quick_print("Healer failed: Weird Substance is unavailable")
        return False

    if not prepare_healer_tile():
        return False

    if not isolate_healer_tile():
        quick_print("Healer failed: test plant could not be isolated")
        return False

    if get_entity_type() != Entities.Grass:
        quick_print("Healer failed: test plant was not established")
        return False

    if not use_item(Items.Fertilizer):
        quick_print("Healer failed: could not use Fertilizer")
        return False

    if get_entity_type() != Entities.Grass:
        quick_print("Healer failed: Fertilizer changed the test plant")
        return False

    if not use_item(Items.Weird_Substance):
        quick_print("Healer failed: could not use Weird Substance")
        return False

    if get_entity_type() != Entities.Grass:
        quick_print("Healer failed: Weird Substance changed the test plant")
        return False

    quick_print("Healer complete")
    return True


# Dinosaur Master goal
# Finite full-field Dinosaur Master harvest burst.


def get_achievement_apple_cost() -> int:
    cost = get_cost(Entities.Apple)

    if cost == None:
        return 0

    for item in cost:
        if item == Items.Cactus and cost[item] > 0:
            return cost[item]

    return 0


def can_start_dinosaur_run(size: int, apple_cost: int) -> bool:
    if size < 2 or size % 2 != 0:
        return False

    if num_unlocked(Unlocks.Dinosaurs) == 0:
        return False

    run_cost = get_full_run_cactus_cost(size, apple_cost)
    return num_items(Items.Cactus) >= run_cost


def fill_dinosaur_tail(size: int) -> bool:
    # The completed tail proves itself by blocking the next Hamiltonian move.
    return not traverse_dinosaur_cycle(size)


def run_achievement_dinosaur_once() -> bool:
    size = get_world_size()
    apple_cost = get_achievement_apple_cost()

    if apple_cost <= 0 or not can_start_dinosaur_run(size, apple_cost):
        return False

    starting_bones = num_items(Items.Bone)
    clear()
    change_hat(Hats.Dinosaur_Hat)

    if get_entity_type() != Entities.Apple:
        change_hat(Hats.Straw_Hat)
        return False

    if not fill_dinosaur_tail(size):
        change_hat(Hats.Straw_Hat)
        return False

    # Removing the hat credits the entire completed dinosaur tail at once.
    change_hat(Hats.Straw_Hat)
    return num_items(Items.Bone) - starting_bones >= ACHIEVEMENT_BONES_TARGET


# Hay Master and Carrot Master polyculture goals


# Pure coordinate layout for achievement polyculture workers.


HAY_MODE = "Hay"
CARROT_MODE = "Carrot"

PRIMARY_ROLE = "primary"
COMPANION_ROLE = "companion"
GUARD_ROLE = "guard"

TEMPLATE_SIZE = 8
MAX_TRANSACTION_ATTEMPTS = 3
MAX_PRIMARY_PLANT_ATTEMPTS = 3
MAX_PRIMARY_WAIT_CHECKS = 1000000
MAX_STAGNANT_PRIMARY_CHECKS = 1000
PRIMARY_SETUP_SUCCESS = 1
PRIMARY_SETUP_FAILURE = 0
PRIMARY_INPUT_FAILURE = -1
COMPANION_SETUP_SUCCESS = 1
COMPANION_SETUP_RETRY = 0
COMPANION_SETUP_FATAL = -1
COMPANION_SETUP_REPORTED_FATAL = -2
TRANSACTION_COMPLETE = 1
TRANSACTION_RETRY = 0
TRANSACTION_FATAL = -1
RESULT_OUTCOME = 0
RESULT_PRIMARY_X = 1
RESULT_PRIMARY_Y = 2
RESULT_MODE = 3
RESULT_PHASE = 4
RESULT_REPORTED = 5
RETRY_DIAGNOSTIC_INTERVAL = 10
MAX_CONSECUTIVE_RETRIES = 100


def is_supported_mode(mode) -> bool:
    return mode == HAY_MODE or mode == CARROT_MODE


def get_region_anchor(x: int, y: int):
    return (x // TEMPLATE_SIZE) * TEMPLATE_SIZE, (y // TEMPLATE_SIZE) * TEMPLATE_SIZE


def get_primary_position(x: int, y: int):
    anchor_x, anchor_y = get_region_anchor(x, y)
    center_offset = TEMPLATE_SIZE // 2 - 1
    return anchor_x + center_offset, anchor_y + center_offset


def get_primary_supply_position(primary_x: int, primary_y: int):
    anchor_x, anchor_y = get_region_anchor(primary_x, primary_y)
    guard_offset = TEMPLATE_SIZE - 1
    return anchor_x + guard_offset, anchor_y + guard_offset


def is_primary_tile(x: int, y: int, mode) -> bool:
    center_offset = TEMPLATE_SIZE // 2 - 1
    return (
        is_supported_mode(mode)
        and x % TEMPLATE_SIZE == center_offset
        and y % TEMPLATE_SIZE == center_offset
    )


def is_template_companion_tile(x: int, y: int, mode) -> bool:
    if not is_supported_mode(mode):
        return False

    local_x = x % TEMPLATE_SIZE
    local_y = y % TEMPLATE_SIZE
    center_offset = TEMPLATE_SIZE // 2 - 1
    distance = abs(local_x - center_offset) + abs(local_y - center_offset)
    return distance > 0 and distance <= 3


def get_layout_role(x: int, y: int, mode):
    if is_primary_tile(x, y, mode):
        return PRIMARY_ROLE

    if is_template_companion_tile(x, y, mode):
        return COMPANION_ROLE

    return GUARD_ROLE


def get_primary_owner(x: int, y: int, mode):
    if not is_supported_mode(mode) or x < 0 or y < 0:
        return None

    return get_primary_position(x, y)


def is_supply_tile(x: int, y: int, mode) -> bool:
    if not is_supported_mode(mode) or x < 0 or y < 0:
        return False

    guard_offset = TEMPLATE_SIZE - 1
    return x % TEMPLATE_SIZE == guard_offset and y % TEMPLATE_SIZE == guard_offset


def get_supply_owner(x: int, y: int, mode):
    if not is_supply_tile(x, y, mode):
        return None

    return get_primary_position(x, y)


def is_allowed_companion_coordinate(
    x: int,
    y: int,
    primary_x: int,
    primary_y: int,
    mode,
) -> bool:
    if not is_template_companion_tile(x, y, mode):
        return False

    return get_primary_owner(x, y, mode) == (primary_x, primary_y)


def get_primary_positions(world_size: int, mode):
    positions = []

    for x in range(world_size):
        for y in range(world_size):
            if is_primary_tile(x, y, mode):
                positions.append((x, y))

    return positions


def get_companion_positions_for_primary(
    primary_x: int,
    primary_y: int,
    world_size: int,
    mode,
):
    positions = []

    anchor_x, anchor_y = get_region_anchor(primary_x, primary_y)

    for x in range(anchor_x, anchor_x + TEMPLATE_SIZE):
        for y in range(anchor_y, anchor_y + TEMPLATE_SIZE):
            if x >= world_size or y >= world_size:
                continue

            if is_allowed_companion_coordinate(x, y, primary_x, primary_y, mode):
                positions.append((x, y))

    return positions


def get_primary_entity(mode):
    if mode == HAY_MODE:
        return Entities.Grass

    if mode == CARROT_MODE:
        return Entities.Carrot

    return None


def water_after_planting() -> bool:
    if get_water() >= 1 or num_items(Items.Water) <= 0:
        return True

    use_item(Items.Water)
    return True


def is_supported_companion_entity(entity) -> bool:
    return (
        entity == Entities.Grass
        or entity == Entities.Bush
        or entity == Entities.Tree
        or entity == Entities.Carrot
    )


def plant_entity_for_transaction(entity) -> bool:
    if not ensure_ground_for_entity(entity):
        return False

    if not plant(entity):
        return False

    return water_after_planting()


def report_input_replenishment_failure(primary_x: int, primary_y: int, item) -> int:
    quick_print(
        "Polyculture input replenishment failed: primary=("
        + str(primary_x)
        + ","
        + str(primary_y)
        + ") item="
        + str(item)
        + " phase=input-replenishment"
    )
    return PRIMARY_INPUT_FAILURE


def report_companion_cost_failure(
    primary_x: int,
    primary_y: int,
    companion_x: int,
    companion_y: int,
    expected_entity,
    observed_entity,
    item,
) -> int:
    quick_print(
        "Polyculture companion setup failed: primary=("
        + str(primary_x)
        + ","
        + str(primary_y)
        + ") companion=("
        + str(companion_x)
        + ","
        + str(companion_y)
        + ") expected="
        + str(expected_entity)
        + " observed="
        + str(observed_entity)
        + " item="
        + str(item)
        + " phase=companion-setup"
    )
    return COMPANION_SETUP_REPORTED_FATAL


def plant_hay_supply(primary_x: int, primary_y: int) -> bool:
    supply_x, supply_y = get_primary_supply_position(primary_x, primary_y)
    move_to(supply_x, supply_y)

    current_entity = get_entity_type()
    if current_entity == Entities.Grass and get_ground_type() == Grounds.Grassland:
        return True

    if current_entity != None:
        # An unguarded harvest intentionally removes a conflicting supply crop.
        harvest()
        if get_entity_type() != None:
            return False

    if not ensure_ground_for_entity(Entities.Grass):
        return False
    return plant(Entities.Grass)


def replenish_hay(primary_x: int, primary_y: int, missing_amount: int) -> bool:
    target_amount = num_items(Items.Hay) + missing_amount

    while num_items(Items.Hay) < target_amount:
        if not plant_hay_supply(primary_x, primary_y):
            return False
        if not wait_for_primary(Entities.Grass) or not harvest():
            return False

    move_to(primary_x, primary_y)
    return True


def validate_primary_cost(primary_x: int, primary_y: int, cost) -> bool:
    if cost == None:
        return report_input_replenishment_failure(primary_x, primary_y, None)

    for item in cost:
        amount = cost[item]
        if amount == None or amount < 0:
            return report_input_replenishment_failure(primary_x, primary_y, item)
        if num_items(item) >= amount:
            continue
        if item != Items.Hay:
            return report_input_replenishment_failure(primary_x, primary_y, item)

    return True


def ensure_primary_inputs(primary_x: int, primary_y: int, primary_entity) -> bool:
    cost = get_cost(primary_entity)
    validation_result = validate_primary_cost(primary_x, primary_y, cost)
    if validation_result != PRIMARY_SETUP_SUCCESS:
        return validation_result

    for item in cost:
        missing_amount = cost[item] - num_items(item)
        if missing_amount <= 0:
            continue
        if not replenish_hay(primary_x, primary_y, missing_amount):
            return report_input_replenishment_failure(primary_x, primary_y, item)

    move_to(primary_x, primary_y)
    return True


def plant_primary_for_transaction(primary_x: int, primary_y: int, primary_entity) -> bool:
    if primary_entity != Entities.Carrot:
        return plant_entity_for_transaction(primary_entity)

    for _attempt in range(MAX_PRIMARY_PLANT_ATTEMPTS):
        input_result = ensure_primary_inputs(primary_x, primary_y, primary_entity)
        if input_result != PRIMARY_SETUP_SUCCESS:
            return input_result

        move_to(primary_x, primary_y)
        if not ensure_ground_for_entity(primary_entity):
            return False
        if plant(primary_entity):
            return water_after_planting()
        if get_entity_type() != None:
            return False

    return False


def establish_primary_result(primary_x: int, primary_y: int, primary_entity):
    current_entity = get_entity_type()

    if current_entity == primary_entity:
        return PRIMARY_SETUP_SUCCESS

    if current_entity != None:
        # An unguarded harvest intentionally clears the owned primary tile.
        harvest()
        if get_entity_type() != None:
            return PRIMARY_SETUP_FAILURE

    return plant_primary_for_transaction(primary_x, primary_y, primary_entity)


def establish_primary(primary_x: int, primary_y: int, primary_entity) -> bool:
    return establish_primary_result(primary_x, primary_y, primary_entity) == PRIMARY_SETUP_SUCCESS


def get_transaction_companion(primary_x: int, primary_y: int, mode):
    companion = get_companion()

    if companion == None:
        return None

    companion_entity = companion[0]
    companion_x, companion_y = companion[1]

    if not is_supported_companion_entity(companion_entity):
        return False

    if not is_allowed_companion_coordinate(
        companion_x,
        companion_y,
        primary_x,
        primary_y,
        mode,
    ):
        return False

    return companion_entity, companion_x, companion_y


def wait_for_primary(primary_entity) -> bool:
    starting_tick = get_tick_count()
    last_tick = starting_tick
    stagnant_checks = 0

    for _check in range(MAX_PRIMARY_WAIT_CHECKS):
        if get_entity_type() != primary_entity:
            return False
        if can_harvest():
            return True

        current_tick = get_tick_count()
        if current_tick == last_tick:
            stagnant_checks += 1
        else:
            last_tick = current_tick
            stagnant_checks = 0

        if stagnant_checks >= MAX_STAGNANT_PRIMARY_CHECKS:
            return False

    return False


def wait_for_companion_entity(entity) -> bool:
    for _check in range(MAX_TRANSACTION_ATTEMPTS):
        if get_entity_type() == entity:
            return True

    return False


def wait_for_companion_harvest(entity) -> bool:
    starting_tick = get_tick_count()
    last_tick = starting_tick
    stagnant_checks = 0

    for _check in range(MAX_PRIMARY_WAIT_CHECKS):
        if get_entity_type() != entity:
            return False
        if can_harvest():
            return True

        current_tick = get_tick_count()
        if current_tick == last_tick:
            stagnant_checks += 1
        else:
            last_tick = current_tick
            stagnant_checks = 0

        if stagnant_checks >= MAX_STAGNANT_PRIMARY_CHECKS:
            return False

    return False


def replace_companion_entity(
    primary_x: int,
    primary_y: int,
    companion_x: int,
    companion_y: int,
    entity,
) -> int:
    current_entity = get_entity_type()

    if current_entity == entity:
        return COMPANION_SETUP_SUCCESS

    cost = get_cost(entity)
    if cost == None:
        return report_companion_cost_failure(
            primary_x,
            primary_y,
            companion_x,
            companion_y,
            entity,
            current_entity,
            None,
        )

    for item in cost:
        amount = cost[item]
        if amount == None or amount < 0:
            return report_companion_cost_failure(
                primary_x,
                primary_y,
                companion_x,
                companion_y,
                entity,
                current_entity,
                item,
            )
        available_amount = num_items(item)
        if available_amount >= amount:
            continue
        if item != Items.Hay:
            return COMPANION_SETUP_RETRY
        if not replenish_hay(primary_x, primary_y, amount - available_amount):
            return COMPANION_SETUP_RETRY
        move_to(companion_x, companion_y)

    if current_entity != None:
        # An unguarded harvest intentionally removes an unready old companion.
        harvest()

        if get_entity_type() != None:
            return COMPANION_SETUP_FATAL

    if not ensure_ground_for_entity(entity):
        return COMPANION_SETUP_FATAL

    if not plant(entity):
        if get_entity_type() == None:
            return COMPANION_SETUP_RETRY
        return COMPANION_SETUP_FATAL

    water_after_planting()
    return COMPANION_SETUP_SUCCESS


def report_transaction_failure(
    primary_x: int,
    primary_y: int,
    companion_x,
    companion_y,
    expected_entity,
    observed_entity,
    phase,
) -> bool:
    quick_print(
        "Polyculture transaction failed: primary=("
        + str(primary_x)
        + ","
        + str(primary_y)
        + ") companion=("
        + str(companion_x)
        + ","
        + str(companion_y)
        + ") expected="
        + str(expected_entity)
        + " observed="
        + str(observed_entity)
        + " phase="
        + phase
    )
    return False


def make_transaction_result(
    outcome,
    primary_x: int,
    primary_y: int,
    mode,
    phase,
    reported=False,
):
    return (outcome, primary_x, primary_y, mode, phase, reported)


def make_transaction_failure_result(
    primary_x: int,
    primary_y: int,
    mode,
    companion_x,
    companion_y,
    expected_entity,
    observed_entity,
    phase,
    outcome,
    report_failure,
):
    if report_failure:
        report_transaction_failure(
            primary_x,
            primary_y,
            companion_x,
            companion_y,
            expected_entity,
            observed_entity,
            phase,
        )
    return make_transaction_result(
        outcome,
        primary_x,
        primary_y,
        mode,
        phase,
        report_failure,
    )


def perform_polculture_transaction_result(
    primary_x: int,
    primary_y: int,
    mode,
    report_failure=False,
):
    if not is_primary_tile(primary_x, primary_y, mode):
        return make_transaction_failure_result(
            primary_x,
            primary_y,
            mode,
            None,
            None,
            get_primary_entity(mode),
            None,
            "primary-position",
            TRANSACTION_FATAL,
            report_failure,
        )

    primary_entity = get_primary_entity(mode)

    for _attempt in range(MAX_TRANSACTION_ATTEMPTS):
        move_to(primary_x, primary_y)

        primary_setup_result = establish_primary_result(
            primary_x,
            primary_y,
            primary_entity,
        )
        if primary_setup_result != PRIMARY_SETUP_SUCCESS:
            if primary_setup_result == PRIMARY_INPUT_FAILURE:
                return make_transaction_result(
                    TRANSACTION_FATAL,
                    primary_x,
                    primary_y,
                    mode,
                    "input-replenishment",
                    True,
                )
            return make_transaction_failure_result(
                primary_x,
                primary_y,
                mode,
                None,
                None,
                primary_entity,
                get_entity_type(),
                "primary-setup",
                TRANSACTION_RETRY,
                report_failure,
            )

        companion = get_transaction_companion(primary_x, primary_y, mode)

        if companion == None:
            if not can_harvest() or not harvest():
                return make_transaction_failure_result(
                    primary_x,
                    primary_y,
                    mode,
                    None,
                    None,
                    None,
                    get_entity_type(),
                    "companion-request",
                    TRANSACTION_RETRY,
                    report_failure,
                )
            continue

        if not companion:
            if not can_harvest() or not harvest():
                return make_transaction_failure_result(
                    primary_x,
                    primary_y,
                    mode,
                    None,
                    None,
                    None,
                    get_entity_type(),
                    "companion-request",
                    TRANSACTION_RETRY,
                    report_failure,
                )
            continue

        companion_entity, companion_x, companion_y = companion
        move_to(companion_x, companion_y)

        companion_setup_result = replace_companion_entity(
            primary_x,
            primary_y,
            companion_x,
            companion_y,
            companion_entity,
        )
        if companion_setup_result != COMPANION_SETUP_SUCCESS:
            if companion_setup_result == COMPANION_SETUP_REPORTED_FATAL:
                return make_transaction_result(
                    TRANSACTION_FATAL,
                    primary_x,
                    primary_y,
                    mode,
                    "companion-setup",
                    True,
                )
            if companion_setup_result == COMPANION_SETUP_RETRY:
                if _attempt < MAX_TRANSACTION_ATTEMPTS - 1:
                    move_to(primary_x, primary_y)
                    continue
            return make_transaction_failure_result(
                primary_x,
                primary_y,
                mode,
                companion_x,
                companion_y,
                companion_entity,
                get_entity_type(),
                "companion-setup",
                TRANSACTION_RETRY,
                report_failure,
            )

        if not wait_for_companion_entity(companion_entity):
            return make_transaction_failure_result(
                primary_x,
                primary_y,
                mode,
                companion_x,
                companion_y,
                companion_entity,
                get_entity_type(),
                "companion-readiness",
                TRANSACTION_RETRY,
                report_failure,
            )

        move_to(primary_x, primary_y)

        if not wait_for_primary(primary_entity):
            return make_transaction_failure_result(
                primary_x,
                primary_y,
                mode,
                companion_x,
                companion_y,
                companion_entity,
                get_entity_type(),
                "primary-readiness",
                TRANSACTION_RETRY,
                report_failure,
            )

        if not harvest():
            return make_transaction_failure_result(
                primary_x,
                primary_y,
                mode,
                companion_x,
                companion_y,
                companion_entity,
                get_entity_type(),
                "primary-harvest",
                TRANSACTION_RETRY,
                report_failure,
            )

        if mode == CARROT_MODE:
            move_to(companion_x, companion_y)

            if not wait_for_companion_harvest(companion_entity) or not harvest():
                return make_transaction_failure_result(
                    primary_x,
                    primary_y,
                    mode,
                    companion_x,
                    companion_y,
                    companion_entity,
                    get_entity_type(),
                    "companion-harvest",
                    TRANSACTION_RETRY,
                    report_failure,
                )

            move_to(primary_x, primary_y)

        primary_replant_result = plant_primary_for_transaction(
            primary_x,
            primary_y,
            primary_entity,
        )
        if primary_replant_result != PRIMARY_SETUP_SUCCESS:
            if primary_replant_result == PRIMARY_INPUT_FAILURE:
                return make_transaction_result(
                    TRANSACTION_FATAL,
                    primary_x,
                    primary_y,
                    mode,
                    "input-replenishment",
                    True,
                )
            return make_transaction_failure_result(
                primary_x,
                primary_y,
                mode,
                companion_x,
                companion_y,
                companion_entity,
                get_entity_type(),
                "primary-replant",
                TRANSACTION_RETRY,
                report_failure,
            )

        return make_transaction_result(
            TRANSACTION_COMPLETE,
            primary_x,
            primary_y,
            mode,
            "complete",
        )

    return make_transaction_failure_result(
        primary_x,
        primary_y,
        mode,
        None,
        None,
        primary_entity,
        get_entity_type(),
        "retry-limit",
        TRANSACTION_RETRY,
        report_failure,
    )


def perform_polculture_transaction(primary_x: int, primary_y: int, mode) -> bool:
    result = perform_polculture_transaction_result(primary_x, primary_y, mode, True)
    return result[RESULT_OUTCOME] == TRANSACTION_COMPLETE


def get_polculture_worker_jobs(world_size: int, mode):
    positions = get_primary_positions(world_size, mode)
    capacity = max_drones()

    if capacity <= 0:
        capacity = 1

    if len(positions) < capacity:
        capacity = len(positions)

    jobs = []
    for index in range(capacity):
        primary_x, primary_y = positions[index]
        jobs.append((primary_x, primary_y, mode))

    return jobs


def get_polculture_startup_requirements(world_size: int, mode):
    jobs = get_polculture_worker_jobs(world_size, mode)
    if len(jobs) == 0:
        return None

    primary_entity = get_primary_entity(mode)
    if primary_entity == None:
        return None

    primary_cost = get_cost(primary_entity)
    companion_costs = [
        get_cost(Entities.Grass),
        get_cost(Entities.Bush),
        get_cost(Entities.Tree),
        get_cost(Entities.Carrot),
    ]
    if primary_cost == None:
        return None

    for companion_cost in companion_costs:
        if companion_cost == None:
            return None

    worker_count = len(jobs)
    required = get_carrot_transaction_requirements(primary_cost, companion_costs)

    for item in primary_cost:
        required[item] = required[item] + primary_cost[item]

    for item in required:
        required[item] = required[item] * worker_count

    return required


def get_carrot_startup_requirements(world_size: int):
    return get_polculture_startup_requirements(world_size, CARROT_MODE)


def get_hay_startup_requirements(world_size: int):
    return get_polculture_startup_requirements(world_size, HAY_MODE)


def report_startup_preflight_failure(mode, item, required, available) -> None:
    quick_print(
        "Polyculture startup preflight failed: mode="
        + str(mode)
        + " item="
        + str(item)
        + " required="
        + str(required)
        + " available="
        + str(available)
        + " phase=startup-preflight"
    )


def can_fund_polculture_startup(world_size: int, mode) -> bool:
    required = get_polculture_startup_requirements(world_size, mode)
    if required == None:
        report_startup_preflight_failure(mode, None, None, None)
        return False

    for item in required:
        available = num_items(item)
        if available < required[item]:
            report_startup_preflight_failure(mode, item, required[item], available)
            return False

    return True


def can_fund_carrot_startup(world_size: int) -> bool:
    return can_fund_polculture_startup(world_size, CARROT_MODE)


def can_fund_hay_startup(world_size: int) -> bool:
    return can_fund_polculture_startup(world_size, HAY_MODE)


def get_carrot_transaction_requirements(primary_cost, companion_costs):
    required = {}
    companion_requirements = {}

    for item in primary_cost:
        required[item] = primary_cost[item]

    for companion_cost in companion_costs:
        for item in companion_cost:
            companion_amount = companion_cost[item]
            if (
                item not in companion_requirements
                or companion_amount > companion_requirements[item]
            ):
                companion_requirements[item] = companion_amount

    for item in companion_requirements:
        if item in required:
            required[item] = required[item] + companion_requirements[item]
        else:
            required[item] = companion_requirements[item]

    return required


def report_worker_result(result) -> None:
    if len(result) > RESULT_REPORTED and result[RESULT_REPORTED]:
        return

    quick_print(
        "Polyculture worker failed: mode="
        + str(result[RESULT_MODE])
        + " primary=("
        + str(result[RESULT_PRIMARY_X])
        + ","
        + str(result[RESULT_PRIMARY_Y])
        + ") phase="
        + str(result[RESULT_PHASE])
    )


def report_worker_retry(result, retry_count: int) -> None:
    quick_print(
        "Polyculture worker retry: mode="
        + str(result[RESULT_MODE])
        + " primary=("
        + str(result[RESULT_PRIMARY_X])
        + ","
        + str(result[RESULT_PRIMARY_Y])
        + ") phase="
        + str(result[RESULT_PHASE])
        + " retry="
        + str(retry_count)
    )


def run_polculture_worker_until_complete(job) -> bool:
    primary_x, primary_y, mode = job
    retry_count = 0

    while True:
        result = perform_polculture_transaction_result(primary_x, primary_y, mode)
        outcome = result[RESULT_OUTCOME]

        if outcome == TRANSACTION_COMPLETE:
            return True

        if outcome == TRANSACTION_FATAL:
            report_worker_result(result)
            return False

        retry_count += 1
        if retry_count > MAX_CONSECUTIVE_RETRIES:
            quick_print(
                "Polyculture worker retry limit: mode="
                + str(mode)
                + " primary=("
                + str(primary_x)
                + ","
                + str(primary_y)
                + ") phase="
                + str(result[RESULT_PHASE])
                + " retry="
                + str(retry_count)
            )
            return False

        if retry_count == 1 or retry_count % RETRY_DIAGNOSTIC_INTERVAL == 0:
            report_worker_retry(result, retry_count)

        # Repair the owned region before retrying; this also prevents a zero-cost busy loop.
        move_to(primary_x, primary_y)


def run_polculture_worker_for_cycles(job, cycle_count: int) -> bool:
    for _cycle in range(cycle_count):
        if not run_polculture_worker_until_complete(job):
            return False

    return True


def run_polculture_worker(job) -> bool:
    while True:
        if not run_polculture_worker_until_complete(job):
            return False


def start_polculture_workers(jobs):
    parent_jobs = []
    worker_handles = []

    for index in range(len(jobs) - 1):
        worker = spawn_drone(run_polculture_worker, jobs[index])

        if worker == None:
            parent_jobs.append(jobs[index])
        else:
            worker_handles.append((worker, jobs[index]))

    parent_jobs.append(jobs[len(jobs) - 1])
    return parent_jobs, worker_handles


def report_polculture_child_failure(job, worker_result) -> None:
    primary_x, primary_y, mode = job
    quick_print(
        "Polyculture child failed: mode="
        + str(mode)
        + " primary=("
        + str(primary_x)
        + ","
        + str(primary_y)
        + ") result="
        + str(worker_result)
    )


def supervise_polculture_workers(worker_handles) -> bool:
    for handle, job in worker_handles:
        if not has_finished(handle):
            continue

        worker_result = wait_for(handle)
        report_polculture_child_failure(job, worker_result)
        return False

    return True


def run_polculture_workers(world_size: int, mode) -> bool:
    jobs = get_polculture_worker_jobs(world_size, mode)

    if len(jobs) == 0:
        return False

    parent_jobs, worker_handles = start_polculture_workers(jobs)

    while True:
        for index in range(len(parent_jobs)):
            primary_x, primary_y, primary_mode = parent_jobs[index]

            if not run_polculture_worker_until_complete((primary_x, primary_y, primary_mode)):
                return False
            if not supervise_polculture_workers(worker_handles):
                return False


# Reusable maze goals
MAZE_WORLD_WIDTH = MAZE_REGION_COLUMNS * MAZE_REGION_SIZE
MAZE_WORLD_HEIGHT = MAZE_REGION_ROWS * MAZE_REGION_SIZE
MAZE_REUSE_LIMIT = 300
MAZE_RECOVERY_ATTEMPTS = 2

MAZE_WORKER_COMPLETE = "complete"
MAZE_WORKER_RESOURCE_EXHAUSTED = "resource_exhausted"
MAZE_WORKER_RELOCATIONS_EXHAUSTED = "relocations_exhausted"
MAZE_WORKER_BLOCKED = "blocked"
MAZE_WORKER_TREASURE_MISSING = "treasure_missing"


def get_maze_layout_dimensions(world_size=None, maze_size=None):
    if world_size == None and maze_size == None:
        return MAZE_REGION_COLUMNS, MAZE_REGION_ROWS, MAZE_REGION_COUNT

    if world_size == None:
        world_size = MAZE_WORLD_WIDTH
    if maze_size == None:
        maze_size = MAZE_REGION_SIZE
    if world_size <= 0 or maze_size <= 0:
        return 0, 0, 0

    columns = world_size // maze_size
    rows = world_size // maze_size
    return columns, rows, columns * rows


def is_valid_maze_index(maze_index: int, world_size=None, maze_size=None) -> bool:
    _columns, _rows, maze_count = get_maze_layout_dimensions(world_size, maze_size)
    return maze_index >= 0 and maze_index < maze_count


def get_maze_anchor(maze_index: int, world_size=None, maze_size=None):
    if not is_valid_maze_index(maze_index, world_size, maze_size):
        return None

    columns, _rows, _maze_count = get_maze_layout_dimensions(world_size, maze_size)
    if maze_size == None:
        maze_size = MAZE_REGION_SIZE

    column = maze_index % columns
    row = maze_index // columns
    return column * maze_size, row * maze_size


def get_maze_bounds(maze_index: int, world_size=None, maze_size=None):
    anchor = get_maze_anchor(maze_index, world_size, maze_size)
    if anchor == None:
        return None

    if maze_size == None:
        maze_size = MAZE_REGION_SIZE
    anchor_x, anchor_y = anchor
    last_x = anchor_x + maze_size - 1
    last_y = anchor_y + maze_size - 1
    return anchor_x, anchor_y, last_x, last_y


def get_maze_bounds_for_creation(
    creation_x: int,
    creation_y: int,
    maze_size: int,
    world_size: int,
):
    if maze_size <= 0 or world_size < maze_size:
        return None
    if creation_x < 0 or creation_y < 0:
        return None
    if creation_x >= world_size or creation_y >= world_size:
        return None

    lower_x = creation_x - maze_size // 2
    lower_y = creation_y - maze_size // 2

    if lower_x < 0:
        lower_x = 0
    if lower_y < 0:
        lower_y = 0

    if lower_x + maze_size > world_size:
        lower_x = world_size - maze_size
    if lower_y + maze_size > world_size:
        lower_y = world_size - maze_size

    return (
        lower_x,
        lower_y,
        lower_x + maze_size - 1,
        lower_y + maze_size - 1,
    )


def get_safe_maze_creation_coordinate(
    lower_x: int,
    lower_y: int,
    maze_size: int,
    world_size: int,
):
    if maze_size <= 0 or lower_x < 0 or lower_y < 0:
        return None
    if lower_x + maze_size > world_size or lower_y + maze_size > world_size:
        return None

    return lower_x + maze_size // 2, lower_y + maze_size // 2


def get_maze_start_position(maze_index: int, world_size=None, maze_size=None):
    bounds = get_maze_bounds(maze_index, world_size, maze_size)
    if bounds == None:
        return None

    if world_size == None:
        world_size = MAZE_WORLD_WIDTH
    if maze_size == None:
        maze_size = MAZE_REGION_SIZE
    return get_safe_maze_creation_coordinate(
        bounds[0],
        bounds[1],
        maze_size,
        world_size,
    )


def get_maze_index(x: int, y: int, world_size=None, maze_size=None):
    columns, rows, _maze_count = get_maze_layout_dimensions(world_size, maze_size)
    if maze_size == None:
        maze_size = MAZE_REGION_SIZE
    layout_width = columns * maze_size
    layout_height = rows * maze_size
    if x < 0 or y < 0 or x >= layout_width or y >= layout_height:
        return None

    column = x // maze_size
    row = y // maze_size
    maze_index = row * columns + column

    if not is_valid_maze_index(maze_index, world_size, maze_size):
        return None

    return maze_index


def is_maze_coordinate(x: int, y: int, maze_index: int, world_size=None, maze_size=None) -> bool:
    return get_maze_index(x, y, world_size, maze_size) == maze_index


def get_maze_worker_jobs(worker_count: int, world_size=None, maze_size=None):
    if worker_count <= 0:
        return []

    _columns, _rows, maze_count = get_maze_layout_dimensions(world_size, maze_size)
    if worker_count > maze_count:
        worker_count = maze_count

    jobs = []
    for maze_index in range(worker_count):
        start_x, start_y = get_maze_start_position(maze_index, world_size, maze_size)
        jobs.append((maze_index, start_x, start_y))

    return jobs


def get_maze_directions():
    return [North, East, South, West]


def get_maze_probe_coordinates(world_size: int):
    if world_size <= 0:
        return []

    midpoint = world_size // 2
    candidates = [
        (0, 0),
        (world_size - 1, 0),
        (0, world_size - 1),
        (world_size - 1, world_size - 1),
        (midpoint, midpoint),
        (0, midpoint),
        (world_size - 1, midpoint),
        (midpoint, 0),
        (midpoint, world_size - 1),
    ]
    coordinates = []

    for coordinate in candidates:
        if coordinate not in coordinates:
            coordinates.append(coordinate)

    return coordinates


def get_opposite_direction(direction):
    if direction == North:
        return South

    if direction == East:
        return West

    if direction == South:
        return North

    return East


def get_neighbor_position(x: int, y: int, direction):
    if direction == North:
        return x, y + 1

    if direction == East:
        return x + 1, y

    if direction == South:
        return x, y - 1

    return x - 1, y


def add_maze_tile(maze_map, x: int, y: int) -> None:
    position = (x, y)
    if position in maze_map["edges"]:
        return

    maze_map["tiles"].append(position)
    maze_map["edges"][position] = {}


def record_maze_edge(maze_map, x: int, y: int, direction, neighbor_x: int, neighbor_y: int) -> None:
    position = (x, y)
    neighbor = (neighbor_x, neighbor_y)
    opposite = get_opposite_direction(direction)
    maze_map["edges"][position][direction] = neighbor
    maze_map["edges"][neighbor][opposite] = position


def map_maze(maze_index: int, start_x: int, start_y: int, world_size=None, maze_size=None):
    bounds = get_maze_bounds(maze_index, world_size, maze_size)
    if bounds == None:
        return None

    if not is_maze_coordinate(start_x, start_y, maze_index, world_size, maze_size):
        return None

    maze_map = {"tiles": [], "edges": {}}
    add_maze_tile(maze_map, start_x, start_y)
    directions = get_maze_directions()
    stack = [(start_x, start_y, None, 0)]

    while len(stack) > 0:
        current_x, current_y, back_direction, direction_index = stack[len(stack) - 1]

        if direction_index >= len(directions):
            stack.pop()
            if len(stack) > 0 and not move(back_direction):
                return None
            continue

        direction = directions[direction_index]
        stack[len(stack) - 1] = (
            current_x,
            current_y,
            back_direction,
            direction_index + 1,
        )
        neighbor_x, neighbor_y = get_neighbor_position(current_x, current_y, direction)

        if not is_maze_coordinate(
            neighbor_x,
            neighbor_y,
            maze_index,
            world_size,
            maze_size,
        ):
            continue

        if not move(direction):
            continue

        neighbor_position = (neighbor_x, neighbor_y)
        was_discovered = neighbor_position in maze_map["edges"]
        add_maze_tile(maze_map, neighbor_x, neighbor_y)
        record_maze_edge(maze_map, current_x, current_y, direction, neighbor_x, neighbor_y)

        if was_discovered:
            if not move(get_opposite_direction(direction)):
                return None
            continue

        stack.append((neighbor_x, neighbor_y, get_opposite_direction(direction), 0))

    return maze_map


def map_observed_maze_bounds():
    start_x = get_pos_x()
    start_y = get_pos_y()
    directions = get_maze_directions()
    visited = [(start_x, start_y)]
    stack = [(start_x, start_y, None, 0)]
    lower_x = start_x
    lower_y = start_y
    upper_x = start_x
    upper_y = start_y

    while len(stack) > 0:
        current_x, current_y, back_direction, direction_index = stack[len(stack) - 1]

        if direction_index >= len(directions):
            stack.pop()
            if len(stack) > 0 and not move(back_direction):
                return None
            continue

        direction = directions[direction_index]
        stack[len(stack) - 1] = (
            current_x,
            current_y,
            back_direction,
            direction_index + 1,
        )

        if not can_move(direction):
            continue
        if not move(direction):
            return None

        neighbor_x = get_pos_x()
        neighbor_y = get_pos_y()
        if neighbor_x < lower_x:
            lower_x = neighbor_x
        if neighbor_y < lower_y:
            lower_y = neighbor_y
        if neighbor_x > upper_x:
            upper_x = neighbor_x
        if neighbor_y > upper_y:
            upper_y = neighbor_y

        neighbor = (neighbor_x, neighbor_y)
        if neighbor in visited:
            if not move(get_opposite_direction(direction)):
                return None
            continue

        visited.append(neighbor)
        stack.append((neighbor_x, neighbor_y, get_opposite_direction(direction), 0))

    return lower_x, lower_y, upper_x, upper_y


def create_probe_maze(creation_x: int, creation_y: int, substance_cost: int) -> bool:
    move_to(creation_x, creation_y)
    # Probe setup owns only the creation tile; clear() would reset the farm.
    harvest()
    if get_entity_type() != None:
        return False

    if not ensure_ground_for_entity(Entities.Bush):
        return False
    if not plant(Entities.Bush):
        return False

    return use_item(Items.Weird_Substance, substance_cost)


def run_maze_placement_probe() -> bool:
    world_size = get_world_size()
    substance_cost = get_reusable_maze_substance_cost()
    if world_size <= 0 or substance_cost <= 0:
        return False

    coordinates = get_maze_probe_coordinates(world_size)
    for index in range(len(coordinates)):
        creation_x, creation_y = coordinates[index]
        if num_items(Items.Weird_Substance) < substance_cost:
            return False
        if not create_probe_maze(creation_x, creation_y, substance_cost):
            return False

        bounds = map_observed_maze_bounds()
        if bounds == None:
            return False

        quick_print(
            "Maze probe creation=("
            + str(creation_x)
            + ","
            + str(creation_y)
            + ") bounds=("
            + str(bounds[0])
            + ","
            + str(bounds[1])
            + ","
            + str(bounds[2])
            + ","
            + str(bounds[3])
            + ")"
        )

    # Remove all probe mazes after collecting the diagnostic bounds.
    clear()
    return True


def find_shortest_path(maze_map, start_x: int, start_y: int, target_x: int, target_y: int):
    start = (start_x, start_y)
    target = (target_x, target_y)
    edges = maze_map["edges"]

    if start not in edges or target not in edges:
        return None

    if start == target:
        return []

    queue = [start]
    queue_index = 0
    parents = {start: None}
    parent_directions = {}
    directions = get_maze_directions()

    while queue_index < len(queue):
        current = queue[queue_index]
        queue_index += 1

        if current == target:
            break

        for direction in directions:
            if direction not in edges[current]:
                continue

            neighbor = edges[current][direction]
            if neighbor in parents:
                continue

            parents[neighbor] = current
            parent_directions[neighbor] = direction
            queue.append(neighbor)

    if target not in parents:
        return None

    path = []
    current = target
    while current != start:
        path.insert(0, parent_directions[current])
        current = parents[current]

    return path


def find_treasure_path(maze_map, start_x: int, start_y: int):
    treasure_x, treasure_y = measure()
    return find_shortest_path(maze_map, start_x, start_y, treasure_x, treasure_y)


def follow_maze_path(path) -> bool:
    for direction in path:
        if not move(direction):
            return False

    return True


def get_reusable_maze_substance_cost() -> int:
    maze_level = num_unlocked(Unlocks.Mazes)
    if maze_level <= 0:
        return 0

    return MAZE_REGION_SIZE * 2 ** (maze_level - 1)


def get_reusable_maze_substance_budget(relocation_limit: int):
    if relocation_limit < 0:
        return None

    substance_cost = get_reusable_maze_substance_cost()
    if substance_cost <= 0:
        return None

    return substance_cost * (relocation_limit + 1)


def can_fund_reusable_maze(relocation_limit: int) -> bool:
    budget = get_reusable_maze_substance_budget(relocation_limit)
    if budget == None:
        return False

    return num_items(Items.Weird_Substance) >= budget


def create_reusable_maze(
    maze_index: int,
    substance_cost: int,
    world_size=None,
    maze_size=None,
) -> bool:
    start = get_maze_start_position(maze_index, world_size, maze_size)
    if start == None:
        return False

    start_x, start_y = start
    move_to(start_x, start_y)

    current_entity = get_entity_type()
    if current_entity != None:
        # Remove a stale hedge or crop without resetting another worker's maze.
        harvest()
        if get_entity_type() != None:
            return False

    if not ensure_ground_for_entity(Entities.Bush):
        return False

    if not plant(Entities.Bush):
        return False

    return use_item(Items.Weird_Substance, substance_cost)


def make_maze_worker_result(completed_relocations: int, reason):
    return {"completed": completed_relocations, "reason": reason}


def run_reusable_maze_worker(maze_index: int, relocation_limit=MAZE_REUSE_LIMIT):
    budget = get_reusable_maze_substance_budget(relocation_limit)
    if budget == None or num_items(Items.Weird_Substance) < budget:
        return make_maze_worker_result(0, MAZE_WORKER_RESOURCE_EXHAUSTED)

    substance_cost = get_reusable_maze_substance_cost()
    maze_size = MAZE_REGION_SIZE
    world_size = get_world_size()
    if not is_valid_maze_index(maze_index, world_size, maze_size):
        return make_maze_worker_result(0, MAZE_WORKER_BLOCKED)

    if not create_reusable_maze(maze_index, substance_cost, world_size, maze_size):
        return make_maze_worker_result(0, MAZE_WORKER_RESOURCE_EXHAUSTED)

    start_x, start_y = get_maze_start_position(maze_index, world_size, maze_size)
    maze_map = map_maze(maze_index, start_x, start_y, world_size, maze_size)
    if maze_map == None:
        return make_maze_worker_result(0, MAZE_WORKER_BLOCKED)

    current_x, current_y = start_x, start_y
    completed_relocations = 0

    for _relocation in range(relocation_limit):
        path_found = False
        for _recovery in range(MAZE_RECOVERY_ATTEMPTS + 1):
            path = find_treasure_path(maze_map, current_x, current_y)
            if path != None and follow_maze_path(path):
                path_found = True
                break

            current_x = get_pos_x()
            current_y = get_pos_y()
            maze_map = map_maze(
                maze_index,
                current_x,
                current_y,
                world_size,
                maze_size,
            )
            if maze_map == None:
                break

        if not path_found:
            if path == None:
                return make_maze_worker_result(
                    completed_relocations,
                    MAZE_WORKER_RELOCATIONS_EXHAUSTED,
                )
            return make_maze_worker_result(completed_relocations, MAZE_WORKER_BLOCKED)

        if get_entity_type() != Entities.Treasure:
            return make_maze_worker_result(
                completed_relocations,
                MAZE_WORKER_TREASURE_MISSING,
            )

        if not use_item(Items.Weird_Substance, substance_cost):
            return make_maze_worker_result(
                completed_relocations,
                MAZE_WORKER_RESOURCE_EXHAUSTED,
            )

        completed_relocations += 1
        current_x = get_pos_x()
        current_y = get_pos_y()

    final_path = find_treasure_path(maze_map, current_x, current_y)
    if final_path == None:
        return make_maze_worker_result(
            completed_relocations,
            MAZE_WORKER_RELOCATIONS_EXHAUSTED,
        )

    if not follow_maze_path(final_path):
        return make_maze_worker_result(completed_relocations, MAZE_WORKER_BLOCKED)

    if get_entity_type() != Entities.Treasure:
        return make_maze_worker_result(
            completed_relocations,
            MAZE_WORKER_TREASURE_MISSING,
        )

    if not harvest():
        return make_maze_worker_result(completed_relocations, MAZE_WORKER_TREASURE_MISSING)

    return make_maze_worker_result(completed_relocations, MAZE_WORKER_COMPLETE)


def report_maze_worker_failure(job, result) -> None:
    maze_index, _start_x, _start_y = job
    quick_print(
        "Maze worker "
        + str(maze_index)
        + " stopped after "
        + str(result["completed"])
        + " relocations: "
        + result["reason"]
    )


def run_maze_worker(job) -> bool:
    while True:
        result = run_reusable_maze_worker(job[0])
        if result["reason"] != MAZE_WORKER_COMPLETE:
            report_maze_worker_failure(job, result)
            return False


def start_maze_workers(jobs):
    parent_jobs = []
    worker_handles = []

    for index in range(len(jobs) - 1):
        worker = spawn_drone(run_maze_worker, jobs[index])
        if worker == None:
            parent_jobs.append(jobs[index])
        else:
            worker_handles.append(worker)

    parent_jobs.append(jobs[len(jobs) - 1])
    return parent_jobs, worker_handles


def run_maze_parent_jobs(parent_jobs):
    active_jobs = []
    for job in parent_jobs:
        active_jobs.append(job)

    while len(active_jobs) > 0:
        for index in range(len(active_jobs) - 1, -1, -1):
            job = active_jobs[index]
            result = run_reusable_maze_worker(job[0])
            if result["reason"] == MAZE_WORKER_COMPLETE:
                continue

            report_maze_worker_failure(job, result)
            active_jobs.pop(index)

    return False


def run_maze_workers() -> bool:
    world_size = get_world_size()
    maze_size = MAZE_REGION_SIZE
    jobs = get_maze_worker_jobs(max_drones(), world_size, maze_size)
    if len(jobs) == 0:
        return False

    parent_jobs, _worker_handles = start_maze_workers(jobs)
    return run_maze_parent_jobs(parent_jobs)


# Top Hat goal
POWER_LOW_WATERMARK = POWER_TARGET // 10
POWER_HIGH_WATERMARK = POWER_TARGET
POWER_OBSERVED_CONSUMPTION = 0
POWER_STOCKPILE_ESTABLISHED = False
POWER_REFILL_ACTIVE = False
NO_PROGRESS_LIMIT = 2
WAIT_DIAGNOSTIC_INTERVAL = 10
ACTION_NONE = "none"
ACTION_PRODUCER = "producer"
ACTION_WAIT = "wait"
ACTION_BLOCKED = "blocked"
LAST_ACTION_RESULT = (ACTION_NONE, False)
WAIT_ACTION_COUNT = 0


def get_cost_amount(cost, item) -> int:
    if item in cost:
        return cost[item]

    return 0


def set_action_result(action, succeeded) -> None:
    global LAST_ACTION_RESULT

    LAST_ACTION_RESULT = (action, succeeded)


def get_last_action_result():
    return LAST_ACTION_RESULT


def needs_item(cost, item) -> bool:
    return num_items(item) < get_cost_amount(cost, item)


def get_power_low_watermark() -> int:
    return POWER_LOW_WATERMARK + POWER_OBSERVED_CONSUMPTION


def get_power_target(cost) -> int:
    target = get_cost_amount(cost, Items.Power)

    if target < POWER_HIGH_WATERMARK:
        target = POWER_HIGH_WATERMARK

    return target + POWER_OBSERVED_CONSUMPTION


def is_power_stockpile_complete(cost) -> bool:
    if POWER_STOCKPILE_ESTABLISHED and not needs_item(cost, Items.Power):
        return True

    return num_items(Items.Power) >= get_power_target(cost)


def update_power_refill_state(cost) -> bool:
    # Preserve an established stockpile until the low watermark is crossed.
    global POWER_REFILL_ACTIVE
    global POWER_STOCKPILE_ESTABLISHED

    power_amount = num_items(Items.Power)
    power_target = get_power_target(cost)

    if not POWER_STOCKPILE_ESTABLISHED:
        if power_amount >= power_target:
            POWER_STOCKPILE_ESTABLISHED = True
            POWER_REFILL_ACTIVE = False
        else:
            POWER_REFILL_ACTIVE = True
        return POWER_REFILL_ACTIVE

    if POWER_REFILL_ACTIVE:
        if power_amount >= power_target:
            POWER_REFILL_ACTIVE = False
        return POWER_REFILL_ACTIVE

    if power_amount < get_power_low_watermark() or needs_item(cost, Items.Power):
        POWER_REFILL_ACTIVE = True

    return POWER_REFILL_ACTIVE


def add_protected_balance(protected_inventory, item, amount) -> None:
    if amount > 0:
        protected_inventory[item] = amount


def get_protected_inventory(cost, stage):
    # Protect only completed earlier stages while funding the current stage.
    protected_inventory = {}

    if stage != Items.Power and is_power_stockpile_complete(cost):
        add_protected_balance(
            protected_inventory,
            Items.Power,
            get_power_low_watermark(),
        )

    if stage != Items.Cactus and not (
        stage == Items.Weird_Substance and not needs_item(cost, Items.Cactus)
    ):
        if not needs_item(cost, Items.Cactus):
            add_protected_balance(
                protected_inventory,
                Items.Cactus,
                get_cost_amount(cost, Items.Cactus),
            )

    if stage != Items.Gold and not needs_item(cost, Items.Gold):
        add_protected_balance(
            protected_inventory,
            Items.Gold,
            get_cost_amount(cost, Items.Gold),
        )

    if stage not in (Items.Carrot, Items.Pumpkin, Items.Cactus):
        if (
            is_power_stockpile_complete(cost)
            and not needs_item(cost, Items.Cactus)
            and not needs_item(cost, Items.Gold)
            and not needs_item(cost, Items.Carrot)
        ):
            add_protected_balance(
                protected_inventory,
                Items.Carrot,
                get_cost_amount(cost, Items.Carrot),
            )

    if stage == Items.Hay and not needs_item(cost, Items.Wood):
        add_protected_balance(
            protected_inventory,
            Items.Wood,
            get_cost_amount(cost, Items.Wood),
        )

    return protected_inventory


def merge_costs(first_cost, second_cost):
    # Combine live budgets for mixed tree and bush rows.
    if first_cost == None or second_cost == None:
        return None

    merged = {}

    for item in first_cost:
        merged[item] = first_cost[item]

    for item in second_cost:
        if item in merged:
            merged[item] = merged[item] + second_cost[item]
        else:
            merged[item] = second_cost[item]

    return merged


def get_entity_cycle_budget(entity, width, height):
    return get_planting_budget(entity, width, height)


def get_tree_cycle_budget(width, height):
    tree_tiles = 0
    bush_tiles = 0

    for x in range(width):
        for y in range(height):
            if (x + y) % 2:
                tree_tiles += 1
            else:
                bush_tiles += 1

    tree_budget = get_entity_cycle_budget(Entities.Tree, tree_tiles, 1)
    bush_budget = get_entity_cycle_budget(Entities.Bush, bush_tiles, 1)
    return merge_costs(tree_budget, bush_budget)


def get_missing_input(cycle_budget, protected_inventory):
    required = get_required_inventory({}, protected_inventory, cycle_budget)

    if required == None:
        return None

    for item in required:
        if num_items(item) < required[item]:
            return item

    return None


def can_run_budget(cycle_budget, protected_inventory) -> bool:
    if cycle_budget == None:
        return False

    return can_afford_cost({}, protected_inventory, cycle_budget)


def can_run_sunflowers(cost, size, stage=None) -> bool:
    if stage == None:
        stage = Items.Power

    budget = get_entity_cycle_budget(Entities.Sunflower, size, size)
    return can_run_budget(budget, get_protected_inventory(cost, stage))


def can_run_carrots(cost, size, stage=None) -> bool:
    if stage == None:
        stage = Items.Carrot

    budget = get_entity_cycle_budget(Entities.Carrot, size, size)
    return can_run_budget(budget, get_protected_inventory(cost, stage))


def can_run_pumpkins(cost, size, stage=None) -> bool:
    if stage == None:
        stage = Items.Cactus

    budget = get_entity_cycle_budget(Entities.Pumpkin, size, size)
    return can_run_budget(budget, get_protected_inventory(cost, stage))


def can_run_cactus(cost, size, stage=None) -> bool:
    if stage == None:
        stage = Items.Cactus

    budget = get_entity_cycle_budget(Entities.Cactus, size, size)
    return can_run_budget(budget, get_protected_inventory(cost, stage))


def can_run_trees(cost, size, stage=None) -> bool:
    if stage == None:
        stage = Items.Wood

    budget = get_tree_cycle_budget(size, size)
    return can_run_budget(budget, get_protected_inventory(cost, stage))


def can_run_maze(cost) -> bool:
    maze_cost = get_maze_substance_cost()

    if maze_cost <= 0:
        return False

    gold_target = get_cost_amount(cost, Items.Gold)
    substance_reserve = get_cost_amount(cost, Items.Weird_Substance)
    return num_items(Items.Gold) < gold_target and num_items(Items.Weird_Substance) >= (
        maze_cost + substance_reserve
    )


def get_weird_substance_target(cost) -> int:
    # Fund one immediate maze and preserve any explicit final reserve.
    substance_reserve = get_cost_amount(cost, Items.Weird_Substance)
    if Items.Gold not in cost or num_items(Items.Gold) >= get_cost_amount(
        cost,
        Items.Gold,
    ):
        return substance_reserve

    maze_cost = get_maze_substance_cost()

    if maze_cost < 0:
        maze_cost = 0

    return maze_cost + substance_reserve


def run_cactus_action(cost, size, weird_substance_target=None) -> bool:
    if weird_substance_target == None:
        weird_substance_target = get_weird_substance_target(cost)

    return farm_cactus_cycle(
        0,
        0,
        size,
        size,
        CACTUS_REVERSE_SORT,
        weird_substance_target,
        0,
        True,
    )


def make_producer_result(succeeded, reason):
    # Keep failure details separate from the public boolean producer contract.
    return (succeeded, reason)


def has_dependency(dependency_path, item) -> bool:
    for path_item in dependency_path:
        if path_item == item:
            return True

    return False


def extend_dependency_path(dependency_path, item):
    extended_path = []

    for path_item in dependency_path:
        extended_path.append(path_item)

    extended_path.append(item)
    return extended_path


def get_operation_result(item, succeeded):
    if succeeded:
        return make_producer_result(True, "")

    return make_producer_result(
        False,
        "producer operation failed for " + str(item),
    )


def resolve_item_producer(item, cost, stage, dependency_path):
    # Resolve one finite production action while tracking the full path.
    if has_dependency(dependency_path, item):
        return make_producer_result(
            False,
            "dependency cycle at " + str(item),
        )

    if stage == None:
        stage = item

    path = extend_dependency_path(dependency_path, item)
    size = get_world_size()

    if item == Items.Hay:
        return get_operation_result(item, farm_hay_cycle())

    if item == Items.Wood:
        if can_run_trees(cost, size, stage):
            return get_operation_result(item, farm_tree_cycle())

        budget = get_tree_cycle_budget(size, size)
        protected_inventory = get_protected_inventory(cost, stage)
        missing_item = get_missing_input(budget, protected_inventory)
        if missing_item == None:
            return make_producer_result(
                False,
                "unavailable feedstock for " + str(item),
            )

        return resolve_item_producer(missing_item, cost, stage, path)

    if item == Items.Carrot:
        if can_run_carrots(cost, size, stage):
            return get_operation_result(item, farm_carrot_cycle())

        budget = get_entity_cycle_budget(Entities.Carrot, size, size)
        protected_inventory = get_protected_inventory(cost, stage)
        missing_item = get_missing_input(budget, protected_inventory)
        if missing_item == None:
            return make_producer_result(
                False,
                "unavailable feedstock for " + str(item),
            )

        return resolve_item_producer(missing_item, cost, stage, path)

    if item == Items.Pumpkin:
        if can_run_pumpkins(cost, size, stage):
            return get_operation_result(item, farm_pumpkin_cycle())

        budget = get_entity_cycle_budget(Entities.Pumpkin, size, size)
        protected_inventory = get_protected_inventory(cost, stage)
        missing_item = get_missing_input(budget, protected_inventory)
        if missing_item == None:
            return make_producer_result(
                False,
                "unavailable feedstock for " + str(item),
            )

        return resolve_item_producer(missing_item, cost, stage, path)

    if item == Items.Cactus:
        if can_run_cactus(cost, size, stage):
            return get_operation_result(
                item,
                run_cactus_action(
                    cost,
                    size,
                    get_weird_substance_target(cost),
                ),
            )

        budget = get_entity_cycle_budget(Entities.Cactus, size, size)
        protected_inventory = get_protected_inventory(cost, stage)
        missing_item = get_missing_input(budget, protected_inventory)
        if missing_item == None:
            return make_producer_result(
                False,
                "unavailable feedstock for " + str(item),
            )

        return resolve_item_producer(missing_item, cost, stage, path)

    if item == Items.Power:
        if can_run_sunflowers(cost, size, stage):
            return get_operation_result(item, farm_sunflower_cycle())

        budget = get_entity_cycle_budget(Entities.Sunflower, size, size)
        protected_inventory = get_protected_inventory(cost, stage)
        missing_item = get_missing_input(budget, protected_inventory)
        if missing_item == None:
            return make_producer_result(
                False,
                "unavailable feedstock for " + str(item),
            )

        return resolve_item_producer(missing_item, cost, stage, path)

    if item == Items.Weird_Substance:
        weird_substance_target = get_weird_substance_target(cost)
        if num_items(Items.Weird_Substance) >= weird_substance_target:
            return make_producer_result(
                False,
                "Weird Substance target already satisfied",
            )

        if num_items(Items.Fertilizer) <= 0:
            return make_producer_result(
                False,
                "missing fertilizer for Weird Substance",
            )

        if can_run_cactus(cost, size, stage):
            return get_operation_result(
                item,
                run_cactus_action(cost, size, weird_substance_target),
            )

        budget = get_entity_cycle_budget(Entities.Cactus, size, size)
        protected_inventory = get_protected_inventory(cost, stage)
        missing_item = get_missing_input(budget, protected_inventory)
        if missing_item == None:
            return make_producer_result(
                False,
                "unavailable feedstock for " + str(item),
            )

        return resolve_item_producer(missing_item, cost, stage, path)

    if item == Items.Gold:
        if can_run_maze(cost):
            return get_operation_result(
                item,
                farm_mazes(
                    get_cost_amount(cost, Items.Gold),
                    get_cost_amount(cost, Items.Weird_Substance),
                ),
            )

        if num_items(Items.Fertilizer) > 0:
            return resolve_item_producer(
                Items.Weird_Substance,
                cost,
                stage,
                path,
            )

        return make_producer_result(
            False,
            "missing fertilizer for Gold dependency",
        )

    return make_producer_result(
        False,
        "no producer for required item " + str(item),
    )


def run_item_producer(item, cost, blocked_item=None, stage=None) -> bool:
    # Preserve the boolean API while reporting structured resolver failures.
    dependency_path = []

    if blocked_item != None:
        dependency_path.append(blocked_item)

    result = resolve_item_producer(item, cost, stage, dependency_path)

    if not result[0]:
        quick_print("Top Hat producer blocked: " + result[1])

    return result[0]


def run_selected_producer(item, cost) -> bool:
    # Keep producer failures visible to the next planner iteration.
    result = run_item_producer(item, cost)
    set_action_result(ACTION_PRODUCER, result)

    if not result:
        quick_print("Top Hat producer failed for " + str(item))

    return result


def run_fallback_action(cost, blocked_item) -> bool:
    # Keep useful independent work moving after a blocked dependency.
    fallback_items = [Items.Wood, Items.Hay, Items.Carrot]

    for item in fallback_items:
        if item == blocked_item or not needs_item(cost, item):
            continue

        if run_selected_producer(item, cost):
            return True

    return False


def run_required_action(item, cost) -> bool:
    if run_selected_producer(item, cost):
        return True

    return run_fallback_action(cost, item)


def should_wait_for_fertilizer(cost) -> bool:
    # Wait only for a Gold dependency that can become maze-fundable.
    if not needs_item(cost, Items.Gold):
        return False

    if get_maze_substance_cost() <= 0 or can_run_maze(cost):
        return False

    return num_items(Items.Fertilizer) <= 0


def run_wait_action() -> bool:
    # Advance time once and rate-limit unattended wait diagnostics.
    global WAIT_ACTION_COUNT

    do_a_flip()
    WAIT_ACTION_COUNT += 1
    set_action_result(ACTION_WAIT, True)

    if WAIT_ACTION_COUNT == 1 or WAIT_ACTION_COUNT % WAIT_DIAGNOSTIC_INTERVAL == 0:
        quick_print("Top Hat planner waiting for fertilizer")

    return True


def perform_next_action(cost) -> bool:
    # Select one bounded action using current protected balances.
    if update_power_refill_state(cost):
        return run_required_action(Items.Power, cost)

    if needs_item(cost, Items.Cactus) or needs_item(cost, Items.Weird_Substance):
        if needs_item(cost, Items.Cactus):
            return run_required_action(Items.Cactus, cost)

        return run_required_action(Items.Weird_Substance, cost)

    if needs_item(cost, Items.Gold):
        if run_required_action(Items.Gold, cost):
            return True

        if should_wait_for_fertilizer(cost):
            return run_wait_action()

        return False

    if (
        is_power_stockpile_complete(cost)
        and not needs_item(cost, Items.Cactus)
        and not needs_item(cost, Items.Gold)
        and needs_item(cost, Items.Carrot)
    ):
        return run_required_action(Items.Carrot, cost)

    if needs_item(cost, Items.Wood):
        return run_required_action(Items.Wood, cost)

    if needs_item(cost, Items.Hay):
        return run_required_action(Items.Hay, cost)

    set_action_result(ACTION_BLOCKED, False)
    quick_print("Top Hat planner has no selected action")
    return False


def get_inventory_snapshot(cost):
    # Track all production resources plus any live-cost keys.
    snapshot = []
    tracked_items = [
        Items.Hay,
        Items.Wood,
        Items.Carrot,
        Items.Pumpkin,
        Items.Cactus,
        Items.Power,
        Items.Weird_Substance,
        Items.Gold,
        Items.Fertilizer,
    ]

    for item in tracked_items:
        snapshot.append((item, num_items(item)))

    for item in cost:
        if item not in tracked_items:
            snapshot.append((item, num_items(item)))

    return snapshot


def get_snapshot_amount(snapshot, item) -> int:
    for snapshot_item, amount in snapshot:
        if snapshot_item == item:
            return amount

    return 0


def record_power_consumption(before, after) -> None:
    # Retain the largest observed net power drop as a future reserve.
    global POWER_OBSERVED_CONSUMPTION

    before_power = get_snapshot_amount(before, Items.Power)
    after_power = get_snapshot_amount(after, Items.Power)
    consumption = before_power - after_power

    if consumption > POWER_OBSERVED_CONSUMPTION:
        POWER_OBSERVED_CONSUMPTION = consumption


def farm_top_hat() -> bool:
    # Reconcile live costs one bounded action at a time before unlocking.
    global WAIT_ACTION_COUNT
    global POWER_OBSERVED_CONSUMPTION
    global POWER_REFILL_ACTIVE
    global POWER_STOCKPILE_ESTABLISHED

    POWER_OBSERVED_CONSUMPTION = 0
    POWER_REFILL_ACTIVE = False
    POWER_STOCKPILE_ESTABLISHED = False

    if num_unlocked(Unlocks.Top_Hat) > 0:
        return True

    cost = get_top_hat_cost()

    if cost == None:
        quick_print("Top Hat cost unavailable")
        return False

    update_power_refill_state(cost)
    no_progress_count = 0
    WAIT_ACTION_COUNT = 0

    while True:
        cost = get_top_hat_cost()

        if cost == None:
            quick_print("Top Hat cost unavailable")
            return False

        if can_afford_cost(cost):
            if unlock(Unlocks.Top_Hat):
                return True

            quick_print("Top Hat unlock failed")
            return False

        before = get_inventory_snapshot(cost)
        set_action_result(ACTION_NONE, False)
        perform_next_action(cost)

        refreshed_cost = get_top_hat_cost()
        if refreshed_cost == None:
            quick_print("Top Hat cost unavailable")
            return False

        after = get_inventory_snapshot(refreshed_cost)
        record_power_consumption(before, after)

        if LAST_ACTION_RESULT[0] == ACTION_WAIT:
            no_progress_count = 0
        elif before == after:
            no_progress_count += 1
        else:
            no_progress_count = 0

        if no_progress_count >= NO_PROGRESS_LIMIT:
            quick_print("Top Hat planner made no progress")
            return False


# Named goal selectors and their executable strategies.
HAY_MASTER = "hay_master"
CARROT_MASTER = "carrot_master"
DINOSAUR_MASTER = "dinosaur_master"
MAZE_MASTER = "maze_master"
HEALER = "healer"
MAZE_PLACEMENT_PROBE = "maze_placement_probe"
TOP_HAT = "top_hat"


def run_hay_master() -> bool:
    starting_hay = start_item_measurement(Items.Hay)
    world_size = get_world_size()
    startup_ready = can_fund_hay_startup(world_size)

    while True:
        if not startup_ready:
            quick_print("Hay achievement startup preflight failed")
            return False

        if not run_polculture_workers(world_size, HAY_MODE):
            produced_hay = get_item_delta(Items.Hay, starting_hay)
            quick_print("Hay achievement cycle failed after " + str(produced_hay) + " hay")
            return False


def run_carrot_master() -> bool:
    starting_carrots = start_item_measurement(Items.Carrot)
    world_size = get_world_size()
    startup_ready = can_fund_carrot_startup(world_size)

    while True:
        if not startup_ready:
            quick_print("Carrot achievement startup preflight failed")
            return False

        if not run_polculture_workers(world_size, CARROT_MODE):
            produced_carrots = get_item_delta(Items.Carrot, starting_carrots)
            quick_print(
                "Carrot achievement cycle failed after " + str(produced_carrots) + " carrots"
            )
            return False


def run_dinosaur_master() -> bool:
    succeeded = run_achievement_dinosaur_once()
    if not succeeded:
        quick_print("Dinosaur achievement run failed")
    return succeeded


def run_maze_master() -> bool:
    starting_gold = start_item_measurement(Items.Gold)
    starting_time = start_time_measurement()

    while True:
        if not run_maze_workers():
            produced_gold = get_item_delta(Items.Gold, starting_gold)
            elapsed_seconds = get_elapsed_time(starting_time)
            gold_per_minute = get_items_per_minute(produced_gold, elapsed_seconds)
            quick_print(
                "Maze achievement workers stopped after "
                + str(produced_gold)
                + " gold and "
                + str(elapsed_seconds)
                + " seconds at "
                + str(gold_per_minute)
                + " gold/min"
            )
            return False


def run_healer_goal() -> bool:
    return run_healer()


def run_maze_placement_probe_goal() -> bool:
    if not ENABLE_MAZE_PLACEMENT_PROBE:
        return True

    succeeded = run_maze_placement_probe()
    if not succeeded:
        quick_print("Maze placement probe failed")
    return succeeded


def run_top_hat_goal() -> bool:
    return farm_top_hat()


def run_goal(goal) -> bool:
    if goal == HAY_MASTER:
        return run_hay_master()
    if goal == CARROT_MASTER:
        return run_carrot_master()
    if goal == DINOSAUR_MASTER:
        return run_dinosaur_master()
    if goal == MAZE_MASTER:
        return run_maze_master()
    if goal == HEALER:
        return run_healer_goal()
    if goal == MAZE_PLACEMENT_PROBE:
        return run_maze_placement_probe_goal()
    if goal == TOP_HAT:
        return run_top_hat_goal()

    quick_print("Unsupported goal: " + str(goal))
    return False
