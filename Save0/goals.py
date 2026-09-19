from farming import get_full_run_cactus_cost
from farming import traverse_dinosaur_cycle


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
