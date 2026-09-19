from farming import get_full_run_cactus_cost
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
