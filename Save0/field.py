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
