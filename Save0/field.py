# Configured field geometry and target selection.
ENABLE_CACTUS_PATCH = False
ENABLE_PUMPKIN_PATCH = False
ENABLE_TREE_BUSH_STRIP = False
ENABLE_GRASS_STRIP = True
ENABLE_CARROT_FILL = False
ENABLE_SUNFLOWER_PATCH = False


CACTUS_START_X = 0
CACTUS_START_Y = 17
CACTUS_SIZE = 15


PUMPKIN_START_X = 15
PUMPKIN_START_Y = 0
PUMPKIN_SIZE = 17


SUNFLOWER_START_X = 15
SUNFLOWER_START_Y = 17
SUNFLOWER_WIDTH = 4
SUNFLOWER_HEIGHT = 4


# Navigation


def distance_to(target_x: int, target_y: int) -> int:
    # Return wraparound Manhattan distance to a target position.
    size = get_world_size()

    dx = target_x - get_pos_x()
    if dx < 0:
        dx = -dx

    dy = target_y - get_pos_y()
    if dy < 0:
        dy = -dy

    if size - dx < dx:
        dx = size - dx

    if size - dy < dy:
        dy = size - dy

    return dx + dy


def move_axis(
    target: int,
    current: int,
    size: int,
    positive_direction,
    negative_direction,
) -> None:
    # Move along one wrapped axis using the shorter direction.
    positive_steps = (target - current) % size

    if positive_steps <= size // 2:
        direction = positive_direction
        steps = positive_steps
    else:
        direction = negative_direction
        steps = size - positive_steps

    for _ in range(steps):
        move(direction)


def move_to(target_x: int, target_y: int) -> None:
    # Move to a target using the shortest wrapped path on each axis.
    size = get_world_size()

    move_axis(target_x, get_pos_x(), size, East, West)
    move_axis(target_y, get_pos_y(), size, North, South)


# Ground preparation and planting


def get_required_ground(entity):
    if entity == Entities.Grass or entity == Entities.Bush or entity == Entities.Tree:
        return Grounds.Grassland

    if (
        entity == Entities.Carrot
        or entity == Entities.Pumpkin
        or entity == Entities.Cactus
        or entity == Entities.Sunflower
    ):
        return Grounds.Soil

    return None


def ensure_ground_for_entity(entity) -> bool:
    required_ground = get_required_ground(entity)
    if required_ground == None:
        return False

    if get_ground_type() != required_ground:
        till()

    return get_ground_type() == required_ground


def ensure_soil() -> None:
    # Keep the existing generic helper for crop modules that only plant Soil crops.
    if get_ground_type() != Grounds.Soil:
        till()


def plant_target_entity(target) -> bool:
    # Plant the layout-selected entity on the current tile.
    if get_entity_type() == target:
        return True

    if not ensure_ground_for_entity(target):
        return False

    return plant(target)


# Watering


def water_if_dry(water_threshold: float = 0.2) -> None:
    # Water the current tile when its moisture is below the threshold.
    if get_water() < water_threshold:
        use_item(Items.Water)


# Shared rectangular traversal


def get_snake_positions(start_x: int, start_y: int, width: int, height: int):
    # Return a continuous west-to-east snake through a rectangular region.
    positions = []

    if width <= 0 or height <= 0:
        return positions

    for x in range(start_x, start_x + width):
        column = x - start_x

        if column % 2 == 0:
            for y in range(start_y, start_y + height):
                positions.append((x, y))
        else:
            for y in range(start_y + height - 1, start_y - 1, -1):
                positions.append((x, y))

    return positions


def should_scan_forward(positions, distance_function=None) -> bool:
    # Choose the endpoint with the shorter wrapped route from the drone.
    if len(positions) == 0:
        return True

    if distance_function == None:
        distance_function = distance_to

    first_x, first_y = positions[0]
    last_x, last_y = positions[len(positions) - 1]

    return distance_function(first_x, first_y) <= distance_function(last_x, last_y)


# Indexed drone dispatch


def dispatch_indexed_jobs(job_values, task):
    # Reserve one job for the parent drone so every dispatch has a fallback.
    results = []
    workers = []

    for _ in range(len(job_values)):
        results.append(None)

    if len(job_values) == 0:
        return results

    for index in range(len(job_values) - 1):
        job_value = job_values[index]
        worker = spawn_drone(task, job_value)

        if worker == None:
            # A failed spawn still completes its assigned job immediately.
            results[index] = task(job_value)
        else:
            workers.append((index, worker))

    parent_index = len(job_values) - 1
    results[parent_index] = task(job_values[parent_index])

    # Do not let dependent phases begin until every worker has completed.
    for index, worker in workers:
        results[index] = wait_for(worker)

    return results


# Configured farm layout


TREE_BUSH_END_X = 2
GRASS_START_X = 0
GRASS_END_X = 31


def is_cactus_region(x: int, y: int) -> bool:
    # Return whether coordinates lie inside the cactus patch geometry.
    return (
        x >= CACTUS_START_X
        and x < CACTUS_START_X + CACTUS_SIZE
        and y >= CACTUS_START_Y
        and y < CACTUS_START_Y + CACTUS_SIZE
    )


def is_pumpkin_region(x: int, y: int) -> bool:
    # Return whether coordinates lie inside the pumpkin patch geometry.
    return (
        x >= PUMPKIN_START_X
        and x < PUMPKIN_START_X + PUMPKIN_SIZE
        and y >= PUMPKIN_START_Y
        and y < PUMPKIN_START_Y + PUMPKIN_SIZE
    )


def is_sunflower_region(x: int, y: int) -> bool:
    # Return whether coordinates lie inside the sunflower patch geometry.
    return (
        x >= SUNFLOWER_START_X
        and x < SUNFLOWER_START_X + SUNFLOWER_WIDTH
        and y >= SUNFLOWER_START_Y
        and y < SUNFLOWER_START_Y + SUNFLOWER_HEIGHT
    )


def target_entity_at(x: int, y: int):
    # Return the highest-priority enabled target for coordinates.
    if ENABLE_CACTUS_PATCH and is_cactus_region(x, y):
        return Entities.Cactus

    if ENABLE_PUMPKIN_PATCH and is_pumpkin_region(x, y):
        return Entities.Pumpkin

    if ENABLE_SUNFLOWER_PATCH and is_sunflower_region(x, y):
        return Entities.Sunflower

    if ENABLE_TREE_BUSH_STRIP and x <= TREE_BUSH_END_X:
        if (x + y) % 2:
            return Entities.Tree

        return Entities.Bush

    if ENABLE_GRASS_STRIP and x >= GRASS_START_X and x <= GRASS_END_X:
        return Entities.Grass

    if ENABLE_CARROT_FILL:
        return Entities.Carrot

    return None


def is_regular_target(target) -> bool:
    # Return whether a target belongs to the regular farming loop.
    return (
        target != None
        and target != Entities.Cactus
        and target != Entities.Pumpkin
        and target != Entities.Sunflower
    )
