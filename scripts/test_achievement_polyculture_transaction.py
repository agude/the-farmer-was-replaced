#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise one bounded achievement polyculture transaction."""

from __future__ import annotations

import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import achievement_polyculture as transaction  # noqa: E402
import planting  # noqa: E402


class Entities:
    Grass = "Grass"
    Bush = "Bush"
    Tree = "Tree"
    Carrot = "Carrot"


class Grounds:
    Grassland = "Grassland"
    Soil = "Soil"


class Items:
    Hay = "Hay"
    Wood = "Wood"
    Carrot = "Carrot"
    Water = "Water"


class TransactionSimulator:
    def __init__(self, companion_entity, companion_position=(4, 3), plant_result=True):
        self.companion_entity = companion_entity
        self.companion_position = companion_position
        self.companions = []
        self.plant_result = plant_result
        self.position = (0, 0)
        self.entities = {}
        self.grounds = {}
        self.events = []
        self.harvest_count = 0
        self.companion_reads = 0
        self.mature = True
        self.fail_companion_plant = False
        self.fail_harvest = False
        self.water_use_calls = 0
        self.fail_water_call = None
        self.messages = []
        self.tick_count = 0
        self.water = {}
        self.inventory = {Items.Water: 1000}

    def install(self) -> None:
        transaction.Entities = Entities
        transaction.Grounds = Grounds
        transaction.Items = Items
        planting.Entities = Entities
        planting.Grounds = Grounds
        transaction.get_entity_type = self.get_entity_type
        transaction.get_ground_type = self.get_ground_type
        planting.get_ground_type = self.get_ground_type
        transaction.get_companion = self.get_companion
        transaction.get_world_size = lambda: 8
        transaction.move_to = self.move_to
        transaction.plant = self.plant
        transaction.till = self.till
        planting.till = self.till
        transaction.can_harvest = self.can_harvest
        transaction.harvest = self.harvest
        transaction.clear = self.clear
        transaction.quick_print = self.quick_print
        transaction.get_water = self.get_water
        transaction.num_items = self.num_items
        transaction.use_item = self.use_item
        transaction.get_tick_count = self.get_tick_count
        transaction.get_cost = self.get_cost

    def move_to(self, x: int, y: int) -> None:
        self.position = (x, y)
        self.events.append(("move", x, y))

    def get_entity_type(self):
        return self.entities.get(self.position)

    def get_water(self) -> int:
        return self.water.get(self.position, 0)

    def num_items(self, item) -> int:
        return self.inventory.get(item, 0)

    def use_item(self, item) -> bool:
        if item == Items.Water:
            self.water_use_calls += 1
            if self.water_use_calls == self.fail_water_call:
                self.inventory[Items.Water] = 0
                return False
        if self.inventory.get(item, 0) <= 0:
            return False
        self.inventory[item] -= 1
        self.water[self.position] = 1
        self.events.append(("water", self.position))
        return True

    def get_tick_count(self) -> int:
        return self.tick_count

    def get_cost(self, _entity):
        return {}

    def get_ground_type(self):
        return self.grounds.get(self.position, Grounds.Grassland)

    def get_companion(self):
        self.companion_reads += 1
        if self.companions:
            return self.companions.pop(0)
        return self.companion_entity, self.companion_position

    def plant(self, entity) -> bool:
        self.events.append(("plant", self.position, entity))
        if self.fail_companion_plant and entity != Entities.Grass:
            return False
        if not self.plant_result:
            return False

        self.entities[self.position] = entity
        return True

    def till(self) -> None:
        self.events.append(("till", self.position))
        if self.get_ground_type() == Grounds.Grassland:
            self.grounds[self.position] = Grounds.Soil
        else:
            self.grounds[self.position] = Grounds.Grassland

    def can_harvest(self) -> bool:
        return self.mature and self.get_entity_type() in (
            Entities.Grass,
            Entities.Carrot,
        )

    def harvest(self) -> bool:
        self.events.append(("harvest", self.position))
        if self.fail_harvest:
            return False
        if self.get_entity_type() is None:
            return False

        self.harvest_count += 1
        self.entities.pop(self.position, None)
        return True

    def clear(self) -> None:
        self.events.append(("clear", self.position))
        self.entities.clear()
        self.position = (0, 0)

    def quick_print(self, message: str) -> None:
        self.messages.append(message)


class InventoryRaceHook:
    def __init__(self, action, target, item, amount) -> None:
        self.action = action
        self.target = target
        self.item = item
        self.amount = amount
        self.consumed = False

    def consume(self, action, target, inventory) -> bool:
        if self.consumed or action != self.action or target != self.target:
            return False

        inventory[self.item] = max(inventory.get(self.item, 0) - self.amount, 0)
        self.consumed = True
        return True


class AllGrassFarmSimulator:
    def __init__(self, world_size=8, inventory=None) -> None:
        self.world_size = world_size
        self.position = (0, 0)
        self.entities = {}
        self.grounds = {}
        self.maturity = {}
        self.water = {}
        self.inventory = inventory if inventory is not None else {}
        self.events = []
        self.race_hook = None

        for x in range(world_size):
            for y in range(world_size):
                position = (x, y)
                self.entities[position] = Entities.Grass
                self.grounds[position] = Grounds.Grassland
                self.maturity[position] = True

    def install(self) -> None:
        transaction.Entities = Entities
        transaction.Grounds = Grounds
        transaction.Items = Items
        planting.Entities = Entities
        planting.Grounds = Grounds
        transaction.get_entity_type = self.get_entity_type
        transaction.get_ground_type = self.get_ground_type
        planting.get_ground_type = self.get_ground_type
        transaction.move_to = self.move_to
        transaction.plant = self.plant
        transaction.till = self.till
        planting.till = self.till
        transaction.can_harvest = self.can_harvest
        transaction.harvest = self.harvest
        transaction.get_water = self.get_water
        transaction.num_items = self.num_items
        transaction.use_item = self.use_item
        transaction.get_cost = self.get_cost

    def set_inventory_race(self, action, target, item, amount=1) -> None:
        self.race_hook = InventoryRaceHook(action, target, item, amount)

    def move_to(self, x: int, y: int) -> None:
        self.position = (x, y)
        self.events.append(("move", self.position))

    def get_entity_type(self):
        return self.entities.get(self.position)

    def get_ground_type(self):
        return self.grounds.get(self.position)

    def get_water(self) -> int:
        return self.water.get(self.position, 0)

    def num_items(self, item) -> int:
        return self.inventory.get(item, 0)

    def get_cost(self, entity):
        if entity == Entities.Carrot:
            return {Items.Hay: 1}
        return {}

    def consume_race_before(self, action, target) -> None:
        if self.race_hook is not None and self.race_hook.consume(action, target, self.inventory):
            self.events.append(("race-consume", action, target))

    def plant(self, entity) -> bool:
        self.consume_race_before("plant", entity)
        self.events.append(("plant", self.position, entity))

        for item, amount in self.get_cost(entity).items():
            if self.inventory.get(item, 0) < amount:
                return False
            self.inventory[item] -= amount

        self.entities[self.position] = entity
        self.maturity[self.position] = False
        return True

    def use_item(self, item) -> bool:
        self.consume_race_before("use_item", item)
        if self.inventory.get(item, 0) <= 0:
            return False

        self.inventory[item] -= 1
        self.water[self.position] = 1
        self.events.append(("water", self.position))
        return True

    def till(self) -> None:
        self.events.append(("till", self.position))
        if self.get_ground_type() == Grounds.Grassland:
            self.grounds[self.position] = Grounds.Soil
            if self.entities.get(self.position) == Entities.Grass:
                self.entities.pop(self.position)
                self.maturity.pop(self.position)
            return

        self.grounds[self.position] = Grounds.Grassland

    def can_harvest(self) -> bool:
        return self.maturity.get(self.position, False) and self.get_entity_type() in (
            Entities.Grass,
            Entities.Bush,
            Entities.Tree,
            Entities.Carrot,
        )

    def harvest(self) -> bool:
        entity = self.get_entity_type()
        self.events.append(("harvest", self.position))
        if entity is None:
            return False

        if self.maturity.get(self.position, False):
            output_items = {
                Entities.Grass: Items.Hay,
                Entities.Bush: Items.Wood,
                Entities.Tree: Items.Wood,
                Entities.Carrot: Items.Carrot,
            }
            output_item = output_items[entity]
            self.inventory[output_item] = self.inventory.get(output_item, 0) + 1

        self.entities.pop(self.position, None)
        self.maturity.pop(self.position, None)
        return True


class MixedModeStressSimulator(AllGrassFarmSimulator):
    def __init__(self, world_size=16) -> None:
        super().__init__(world_size, {Items.Hay: 20, Items.Water: 0})
        self.companion_requests = {}
        self.companion_reads_by_primary = {}
        self.supply_visits = 0
        self.carrot_plant_attempts = 0
        self.injected_races = 0
        self.messages = []
        self.full_field_scans = 0

        for primary in ((3, 3), (11, 3)):
            companion_position = (primary[0] + 1, primary[1])
            self.companion_requests[primary] = [
                (Entities.Carrot, companion_position),
                (Entities.Bush, companion_position),
            ]

    def install(self) -> None:
        super().install()
        transaction.get_world_size = lambda: self.world_size
        transaction.get_companion = self.get_companion
        transaction.get_tick_count = self.get_tick_count
        transaction.quick_print = self.quick_print

    def move_to(self, x: int, y: int) -> None:
        super().move_to(x, y)
        for primary in self.companion_requests:
            if (x, y) == transaction.get_primary_supply_position(*primary):
                self.supply_visits += 1

    def get_companion(self):
        primary = self.position
        requests = self.companion_requests[primary]
        request_index = self.companion_reads_by_primary.get(primary, 0)
        self.companion_reads_by_primary[primary] = request_index + 1
        return requests[request_index % len(requests)]

    def get_tick_count(self) -> int:
        return len(self.events)

    def plant(self, entity) -> bool:
        if entity == Entities.Carrot:
            self.carrot_plant_attempts += 1
            if self.carrot_plant_attempts % 17 == 0:
                self.inventory[Items.Hay] = 0
                self.injected_races += 1

        planted = super().plant(entity)
        if planted:
            self.maturity[self.position] = True
        return planted

    def quick_print(self, message: str) -> None:
        self.messages.append(message)


def test_all_grass_startup_preserves_independent_tile_state() -> None:
    inventory = {Items.Hay: 2}
    simulator = AllGrassFarmSimulator(inventory=inventory)

    if len(simulator.entities) != 64:
        raise AssertionError("all-Grass startup did not model every 8x8 tile")
    if any(entity != Entities.Grass for entity in simulator.entities.values()):
        raise AssertionError("all-Grass startup contains an empty tile")

    simulator.move_to(2, 5)
    if simulator.get_ground_type() != Grounds.Grassland:
        raise AssertionError("natural Grass did not start on Grassland")
    if simulator.get_entity_type() != Entities.Grass:
        raise AssertionError("natural Grass was not attached to its coordinate")
    if simulator.get_water() != 0:
        raise AssertionError("water state leaked into startup tiles")
    if simulator.num_items(Items.Hay) != 2:
        raise AssertionError("inventory state is not independent from tile state")

    simulator.maturity[simulator.position] = False
    if simulator.can_harvest():
        raise AssertionError("maturity state did not control harvest readiness")
    if simulator.get_entity_type() != Entities.Grass:
        raise AssertionError("maturity update changed entity state")


def test_all_grass_tilling_and_harvesting_are_tile_local() -> None:
    simulator = AllGrassFarmSimulator(inventory={Items.Hay: 0})

    simulator.move_to(1, 1)
    simulator.till()
    if simulator.get_ground_type() != Grounds.Soil:
        raise AssertionError("tilling did not convert the current tile to Soil")
    if simulator.get_entity_type() is not None:
        raise AssertionError("tilling did not remove natural Grass from the current tile")

    simulator.move_to(2, 2)
    if simulator.get_entity_type() != Entities.Grass:
        raise AssertionError("tilling modified a different tile")
    if not simulator.harvest():
        raise AssertionError("natural Grass could not be harvested")
    if simulator.inventory[Items.Hay] != 1:
        raise AssertionError("Grass did not produce Hay")
    if simulator.get_entity_type() is not None:
        raise AssertionError("harvesting did not clear only the current tile")
    if simulator.grounds[(1, 1)] != Grounds.Soil:
        raise AssertionError("harvesting changed a previously tilled tile")


def test_all_grass_harvest_outputs_match_entities() -> None:
    simulator = AllGrassFarmSimulator(inventory={Items.Hay: 0, Items.Wood: 0, Items.Carrot: 0})
    expected_outputs = (
        (Entities.Bush, Items.Wood),
        (Entities.Tree, Items.Wood),
        (Entities.Carrot, Items.Carrot),
    )
    output_counts = {Items.Wood: 0, Items.Carrot: 0}

    for index, (entity, output_item) in enumerate(expected_outputs, start=1):
        position = (index, 0)
        simulator.entities[position] = entity
        simulator.maturity[position] = True
        simulator.move_to(*position)
        if not simulator.harvest():
            raise AssertionError(f"{entity} could not be harvested")
        output_counts[output_item] += 1
        if simulator.inventory[output_item] != output_counts[output_item]:
            raise AssertionError(f"{entity} produced the wrong output")


def test_inventory_race_hook_runs_at_action_boundary() -> None:
    simulator = AllGrassFarmSimulator(inventory={Items.Hay: 1, Items.Water: 1})
    simulator.move_to(3, 3)
    simulator.till()
    simulator.set_inventory_race("plant", Entities.Carrot, Items.Hay)

    if simulator.plant(Entities.Carrot):
        raise AssertionError("Carrot plant race did not consume the shared Hay")
    if simulator.inventory[Items.Hay] != 0:
        raise AssertionError("plant race did not consume inventory immediately before plant")
    if simulator.events[-2:] != [
        ("race-consume", "plant", Entities.Carrot),
        ("plant", (3, 3), Entities.Carrot),
    ]:
        raise AssertionError("plant race hook did not run at the plant boundary")

    simulator.move_to(4, 4)
    simulator.set_inventory_race("use_item", Items.Water, Items.Water)
    if simulator.use_item(Items.Water):
        raise AssertionError("Water use race did not consume the shared Water")
    if simulator.get_water() != 0:
        raise AssertionError("failed Water use changed tile water state")
    if simulator.events[-1] != ("race-consume", "use_item", Items.Water):
        raise AssertionError("use_item race hook did not run at the use boundary")


def test_hay_primary_reuses_natural_grass() -> None:
    simulator = TransactionSimulator(Entities.Grass)
    simulator.entities[(3, 3)] = Entities.Grass
    simulator.install()
    simulator.move_to(3, 3)

    if not transaction.establish_primary(3, 3, Entities.Grass):
        raise AssertionError("Hay primary did not reuse natural Grass")
    if any(event[0] in ("harvest", "till") for event in simulator.events):
        raise AssertionError("Hay primary setup modified an already suitable tile")


def test_carrot_primary_converts_natural_grass() -> None:
    simulator = TransactionSimulator(Entities.Grass)
    simulator.entities[(3, 3)] = Entities.Grass
    simulator.install()
    simulator.move_to(3, 3)

    if not transaction.establish_primary(3, 3, Entities.Carrot):
        raise AssertionError("Carrot primary did not clear natural Grass")
    if simulator.entities.get((3, 3)) != Entities.Carrot:
        raise AssertionError("Carrot primary was not planted")
    if simulator.grounds.get((3, 3)) != Grounds.Soil:
        raise AssertionError("Carrot primary did not ensure Soil")
    if [event[0] for event in simulator.events].count("harvest") != 1:
        raise AssertionError("Carrot primary did not clear natural Grass exactly once")


def test_conflicting_owned_primaries_are_replaced() -> None:
    for conflicting_entity in (Entities.Bush, Entities.Tree, Entities.Carrot):
        simulator = TransactionSimulator(conflicting_entity)
        simulator.entities[(3, 3)] = conflicting_entity
        simulator.install()
        simulator.move_to(3, 3)

        if not transaction.establish_primary(3, 3, Entities.Grass):
            raise AssertionError(f"{conflicting_entity} primary was not replaceable")
        if simulator.entities.get((3, 3)) != Entities.Grass:
            raise AssertionError(f"{conflicting_entity} primary was not replaced")
        harvests = [event for event in simulator.events if event == ("harvest", (3, 3))]
        if len(harvests) != 1:
            raise AssertionError(f"{conflicting_entity} primary was not cleared once")


def test_primary_clear_failure_reports_observed_entity() -> None:
    simulator = TransactionSimulator(Entities.Bush)
    simulator.entities[(3, 3)] = Entities.Bush
    simulator.fail_harvest = True
    simulator.install()

    if transaction.perform_polculture_transaction(3, 3, transaction.HAY_MODE):
        raise AssertionError("failed primary clear reported success")
    if len(simulator.messages) != 1:
        raise AssertionError(f"primary clear failure was not reported once: {simulator.messages}")
    message = simulator.messages[0]
    for expected in ("primary=(3,3)", "expected=Grass", "observed=Bush", "phase=primary-setup"):
        if expected not in message:
            raise AssertionError(f"primary clear diagnostic omitted {expected}: {message}")


def test_polyculture_production_never_calls_clear() -> None:
    source = (SAVE_DIRECTORY / "achievement_polyculture.py").read_text()
    if "clear(" in source:
        raise AssertionError("polyculture production uses farm-wide clear")


def test_watering_races_are_nonfatal_for_both_modes() -> None:
    for mode in (transaction.HAY_MODE, transaction.CARROT_MODE):
        for failure_call in (1, 2):
            simulator = TransactionSimulator(Entities.Carrot)
            simulator.inventory[Items.Water] = 2
            simulator.fail_water_call = failure_call
            simulator.install()

            if not transaction.perform_polculture_transaction(3, 3, mode):
                raise AssertionError(f"Water race failed {mode} transaction on call {failure_call}")
            if simulator.messages:
                raise AssertionError(
                    f"Water race produced a transaction failure: {simulator.messages}"
                )
            if simulator.water_use_calls < failure_call:
                raise AssertionError("Water race did not reach its selected use_item call")


class CarrotSequenceSimulator(TransactionSimulator):
    def __init__(self) -> None:
        super().__init__(Entities.Grass)
        self.companions = [
            (Entities.Grass, (4, 3)),
            (Entities.Bush, (5, 3)),
            (Entities.Tree, (4, 4)),
            (Entities.Bush, (5, 4)),
            (Entities.Tree, (4, 5)),
            (Entities.Bush, (5, 5)),
            (Entities.Tree, (4, 6)),
        ]
        self.inventory = {
            Items.Hay: 2,
            Items.Wood: 0,
            Items.Carrot: 0,
            Items.Water: 1000,
        }
        self.input_was_exhausted = False
        self.supply_harvests_before_exhaustion = None
        self.supply_visits = 0
        self.supply_visits_before_exhaustion = None
        self.supply_harvests = 0
        self.harvest_outputs = []
        self.inject_hay_race = False
        self.hay_race_consumptions = 0
        self.inject_companion_hay_race = False
        self.companion_hay_race_consumptions = 0
        self.companion_plant_attempts = 0
        self.carrot_plant_attempts = 0
        self.carrot_cost_reads = 0
        self.primary_harvests = 0

    def get_cost(self, entity):
        if entity == Entities.Carrot:
            self.carrot_cost_reads += 1
            return {Items.Hay: 1}
        return {}

    def move_to(self, x: int, y: int) -> None:
        super().move_to(x, y)
        if (x, y) == (7, 7):
            self.supply_visits += 1

    def plant(self, entity) -> bool:
        if entity == Entities.Carrot:
            self.carrot_plant_attempts += 1
            if self.inject_hay_race:
                self.inventory[Items.Hay] = max(self.inventory.get(Items.Hay, 0) - 1, 0)
                self.inject_hay_race = False
                self.hay_race_consumptions += 1
                self.events.append(("worker-b-consume", Items.Hay))
            if self.position != (3, 3):
                self.companion_plant_attempts += 1
                if self.inject_companion_hay_race:
                    self.inventory[Items.Hay] = max(self.inventory.get(Items.Hay, 0) - 1, 0)
                    self.inject_companion_hay_race = False
                    self.companion_hay_race_consumptions += 1
                    self.events.append(("worker-b-consume-companion", Items.Hay))

        costs = {
            Entities.Grass: {},
            Entities.Bush: {},
            Entities.Tree: {},
            Entities.Carrot: {Items.Hay: 1},
        }
        for item in costs[entity]:
            if self.inventory.get(item, 0) < costs[entity][item]:
                return False
            self.inventory[item] -= costs[entity][item]

        self.events.append(("plant", self.position, entity))
        self.entities[self.position] = entity
        if self.inventory[Items.Hay] == 0:
            self.input_was_exhausted = True
            if self.supply_harvests_before_exhaustion is None:
                self.supply_harvests_before_exhaustion = self.supply_harvests
            if self.supply_visits_before_exhaustion is None:
                self.supply_visits_before_exhaustion = self.supply_visits
        return True

    def can_harvest(self) -> bool:
        return self.get_entity_type() in (
            Entities.Grass,
            Entities.Bush,
            Entities.Tree,
            Entities.Carrot,
        )

    def harvest(self) -> bool:
        entity = self.get_entity_type()
        self.events.append(("harvest", self.position))
        if entity is None:
            return False

        if self.position == (3, 3):
            self.primary_harvests += 1
        self.entities.pop(self.position, None)
        output_items = {
            Entities.Grass: Items.Hay,
            Entities.Bush: Items.Wood,
            Entities.Tree: Items.Wood,
            Entities.Carrot: Items.Carrot,
        }
        output_item = output_items[entity]
        self.inventory[output_item] += 1
        self.harvest_outputs.append((entity, output_item))
        if self.position == (7, 7):
            self.supply_harvests += 1
        return True


class TemporaryCompanionShortageSimulator(CarrotSequenceSimulator):
    def __init__(self) -> None:
        super().__init__()
        self.companion_shortage_injections = 0
        self.companion_shortage_restorations = 0

    def num_items(self, item) -> int:
        if item == Items.Hay and self.position == (4, 3):
            if self.companion_shortage_injections == 0:
                self.inventory[Items.Hay] = 0
                self.companion_shortage_injections += 1
                return 0
            if self.companion_shortage_restorations == 0:
                self.inventory[Items.Hay] = 1
                self.companion_shortage_restorations += 1
        return super().num_items(item)


class UnsupportedInputSimulator(TransactionSimulator):
    def get_cost(self, entity):
        if entity == Entities.Carrot:
            return {Items.Wood: 1}
        return {}


class InvalidCompanionCostSimulator(TransactionSimulator):
    def get_cost(self, entity):
        if entity == Entities.Carrot:
            return {Items.Hay: -1}
        return {}


def test_all_companion_entity_types() -> None:
    companion_entities = (
        Entities.Grass,
        Entities.Bush,
        Entities.Tree,
        Entities.Carrot,
    )

    for companion_entity in companion_entities:
        simulator = TransactionSimulator(companion_entity)
        simulator.install()

        if not transaction.perform_polculture_transaction(3, 3, transaction.HAY_MODE):
            raise AssertionError(f"transaction rejected {companion_entity}")
        if simulator.harvest_count != 1:
            raise AssertionError("transaction did not harvest the primary exactly once")
        if simulator.get_entity_type() != Entities.Grass:
            raise AssertionError("transaction did not restore the primary grass")


def test_ground_conversion_matches_requested_entity() -> None:
    grass_companion = TransactionSimulator(Entities.Grass)
    grass_companion.install()
    if not transaction.perform_polculture_transaction(3, 3, transaction.HAY_MODE):
        raise AssertionError("grass companion transaction failed")
    if any(event[0] == "till" for event in grass_companion.events if isinstance(event, tuple)):
        raise AssertionError("grass companion converted an already suitable grassland tile")

    carrot_companion = TransactionSimulator(Entities.Carrot)
    carrot_companion.install()
    if not transaction.perform_polculture_transaction(3, 3, transaction.HAY_MODE):
        raise AssertionError("carrot companion transaction failed")
    if not any(event[0] == "till" for event in carrot_companion.events):
        raise AssertionError("soil companion did not convert its ground")


def test_newly_planted_entities_are_watered_once() -> None:
    simulator = TransactionSimulator(Entities.Grass)
    simulator.install()

    if not transaction.plant_entity_for_transaction(Entities.Grass):
        raise AssertionError("newly planted entity was not established")
    if [event for event in simulator.events if event[0] == "water"] != [("water", (0, 0))]:
        raise AssertionError("newly planted entity was not watered once")


class SlowGrowthSimulator(TransactionSimulator):
    def __init__(self, checks_until_ready: int) -> None:
        super().__init__(Entities.Grass)
        self.checks_until_ready = checks_until_ready
        self.entities[(0, 0)] = Entities.Grass

    def can_harvest(self) -> bool:
        if self.checks_until_ready > 0:
            self.checks_until_ready -= 1
            self.tick_count += 1
            return False
        return True


def test_slow_growth_wait_uses_crop_readiness_and_ticks() -> None:
    simulator = SlowGrowthSimulator(30001)
    simulator.install()

    if not transaction.wait_for_primary(Entities.Grass):
        raise AssertionError("slow-growing primary hit a false readiness timeout")


def test_stuck_growth_has_a_bounded_failure() -> None:
    simulator = SlowGrowthSimulator(0)
    simulator.install()

    transaction.can_harvest = lambda: False
    if transaction.wait_for_primary(Entities.Grass):
        raise AssertionError("stuck primary reported readiness")


def test_different_existing_companion_is_replaced() -> None:
    simulator = TransactionSimulator(Entities.Carrot)
    simulator.entities[(4, 3)] = Entities.Tree
    simulator.install()

    if not transaction.perform_polculture_transaction(3, 3, transaction.HAY_MODE):
        raise AssertionError("transaction did not replace the old companion")
    if ("harvest", (4, 3)) not in simulator.events:
        raise AssertionError("old companion was not harvested before replacement")
    if simulator.entities.get((4, 3)) != Entities.Carrot:
        raise AssertionError("requested companion was not established")


def test_changing_companion_requests_complete_one_hundred_transactions() -> None:
    simulator = TransactionSimulator(Entities.Grass)
    positions = [(4, 3), (5, 3), (4, 4), (5, 4)]
    entities = (Entities.Grass, Entities.Bush, Entities.Tree, Entities.Carrot)

    for index in range(100):
        position = positions[index % len(positions)]
        entity = entities[(index + index // len(positions)) % len(entities)]
        simulator.companions.append((entity, position))

    simulator.install()
    completed = 0
    for _transaction in range(100):
        if not transaction.perform_polculture_transaction(3, 3, transaction.HAY_MODE):
            raise AssertionError(f"changing companion failed at transaction {completed}")
        completed += 1

    if completed != 100:
        raise AssertionError("not all changing companion transactions completed")


def test_companion_failure_reports_transaction_state() -> None:
    simulator = TransactionSimulator(Entities.Carrot)
    simulator.fail_companion_plant = True
    simulator.install()

    if transaction.perform_polculture_transaction(3, 3, transaction.HAY_MODE):
        raise AssertionError("failed companion plant reported success")
    if len(simulator.messages) != 1:
        raise AssertionError(f"companion failure was not reported once: {simulator.messages}")
    if simulator.companion_reads != transaction.MAX_TRANSACTION_ATTEMPTS:
        raise AssertionError("persistent companion failure was not bounded")

    message = simulator.messages[0]
    for expected in (
        "primary=(3,3)",
        "companion=(4,3)",
        "expected=Carrot",
        "observed=None",
        "phase=companion-setup",
    ):
        if expected not in message:
            raise AssertionError(f"diagnostic omitted {expected}: {message}")


def test_failed_plant_does_not_harvest_primary() -> None:
    simulator = TransactionSimulator(Entities.Carrot, plant_result=False)
    simulator.install()

    if transaction.perform_polculture_transaction(3, 3, transaction.CARROT_MODE):
        raise AssertionError("unaffordable primary plant reported success")
    if simulator.harvest_count != 0:
        raise AssertionError("failed primary plant harvested a crop")


def test_out_of_region_request_is_rejected() -> None:
    simulator = TransactionSimulator(Entities.Carrot, companion_position=(7, 3))
    simulator.install()

    if transaction.perform_polculture_transaction(3, 3, transaction.HAY_MODE):
        raise AssertionError("out-of-template companion request was accepted")
    if any(event[0] == "plant" and event[1] == (7, 3) for event in simulator.events):
        raise AssertionError("out-of-region companion was planted")


def test_invalid_request_can_reroll_own_primary() -> None:
    simulator = TransactionSimulator(Entities.Bush)
    simulator.companions = [(Entities.Carrot, (7, 3)), (Entities.Bush, (4, 3))]
    simulator.install()

    if not transaction.perform_polculture_transaction(3, 3, transaction.HAY_MODE):
        raise AssertionError("valid companion after bounded reroll was rejected")
    if simulator.harvest_count != 2:
        raise AssertionError("reroll did not harvest only the owned primary")


def test_carrot_worker_replenishes_hay_after_unfavorable_companions() -> None:
    simulator = CarrotSequenceSimulator()
    simulator.install()

    if not transaction.run_polculture_worker_for_cycles(
        (3, 3, transaction.CARROT_MODE),
        7,
    ):
        raise AssertionError("Carrot worker stopped after unfavorable companions")
    if not simulator.input_was_exhausted:
        raise AssertionError("Carrot test never exhausted its initial Hay reserve")
    if simulator.supply_harvests_before_exhaustion != 0:
        raise AssertionError("Carrot worker visited its supply before Hay was exhausted")
    if simulator.supply_visits_before_exhaustion != 0:
        raise AssertionError("Carrot worker used supply-tile work with sufficient Hay")
    if simulator.supply_harvests == 0:
        raise AssertionError("Carrot worker never used its reserved Hay supply tile")
    for entity, output_item in simulator.harvest_outputs:
        expected_output = {
            Entities.Grass: Items.Hay,
            Entities.Bush: Items.Wood,
            Entities.Tree: Items.Wood,
            Entities.Carrot: Items.Carrot,
        }[entity]
        if output_item != expected_output:
            raise AssertionError(f"{entity} produced the wrong item: {output_item}")


def test_unsupported_carrot_input_reports_replenishment_phase() -> None:
    simulator = UnsupportedInputSimulator(Entities.Grass)
    simulator.install()

    if transaction.perform_polculture_transaction(3, 3, transaction.CARROT_MODE):
        raise AssertionError("unsupported Carrot input reported success")
    if len(simulator.messages) != 1:
        raise AssertionError(f"unsupported input was not reported once: {simulator.messages}")
    message = simulator.messages[0]
    if "phase=input-replenishment" not in message:
        raise AssertionError(f"unsupported input was not reported clearly: {message}")
    if "item=Wood" not in message:
        raise AssertionError(f"unsupported input diagnostic is incomplete: {message}")


def test_carrot_plant_race_replenishes_owned_hay_supply() -> None:
    simulator = CarrotSequenceSimulator()
    simulator.inventory[Items.Hay] = 1
    simulator.inject_hay_race = True
    simulator.install()

    if not transaction.perform_polculture_transaction(3, 3, transaction.CARROT_MODE):
        raise AssertionError("Carrot worker did not recover from contested planting")
    if simulator.hay_race_consumptions != 1:
        raise AssertionError("Carrot test did not inject one shared Hay consumption")
    if simulator.carrot_plant_attempts < 2:
        raise AssertionError("Carrot contention did not cause a real failed plant call")
    if simulator.supply_harvests == 0:
        raise AssertionError("Carrot contention did not replenish Hay from the owned supply")
    for event in simulator.events:
        if event[0] == "move" and not (0 <= event[1] < 8 and 0 <= event[2] < 8):
            raise AssertionError(f"Carrot contention left the owned region: {event}")


def test_sufficient_carrot_planting_uses_direct_live_cost_path() -> None:
    simulator = CarrotSequenceSimulator()
    simulator.inventory[Items.Hay] = 1
    simulator.install()

    if not transaction.plant_primary_for_transaction(3, 3, Entities.Carrot):
        raise AssertionError("sufficient Carrot inventory did not plant directly")
    if simulator.carrot_cost_reads != 1:
        raise AssertionError("sufficient Carrot path reread its live cost")
    if simulator.carrot_plant_attempts != 1:
        raise AssertionError("sufficient Carrot path retried an uncontended plant")
    if simulator.supply_visits != 0 or simulator.supply_harvests != 0:
        raise AssertionError("sufficient Carrot path visited its supply tile")


def test_companion_plant_race_retries_and_rereads_request_in_both_modes() -> None:
    for mode in (transaction.HAY_MODE, transaction.CARROT_MODE):
        simulator = CarrotSequenceSimulator()
        simulator.companions = [
            (Entities.Carrot, (4, 3)),
            (Entities.Bush, (5, 3)),
        ]
        if mode == transaction.HAY_MODE:
            simulator.inventory[Items.Hay] = 1
        else:
            simulator.inventory[Items.Hay] = 2
        simulator.inject_companion_hay_race = True
        simulator.install()

        if not transaction.perform_polculture_transaction(3, 3, mode):
            raise AssertionError(f"companion race failed {mode} transaction")
        if simulator.companion_hay_race_consumptions != 1:
            raise AssertionError("companion test did not inject one shared Hay consumption")
        if simulator.companion_plant_attempts != 1:
            raise AssertionError("companion race did not make one failed Carrot plant call")
        if simulator.companion_reads < 2:
            raise AssertionError(
                f"companion retry reused a stale request: reads={simulator.companion_reads}"
            )
        if ("plant", (5, 3), Entities.Bush) not in simulator.events:
            raise AssertionError("companion retry did not use the reread request")
        if simulator.primary_harvests != 1:
            raise AssertionError("companion retry harvested the primary more than once")


def test_companion_precheck_shortage_retries_worker_in_both_modes() -> None:
    for mode in (transaction.HAY_MODE, transaction.CARROT_MODE):
        simulator = TemporaryCompanionShortageSimulator()
        simulator.companions = []
        simulator.companion_entity = Entities.Carrot
        simulator.companion_position = (4, 3)
        if mode == transaction.HAY_MODE:
            simulator.inventory[Items.Hay] = 1
        else:
            simulator.inventory[Items.Hay] = 2
        simulator.install()

        if not transaction.run_polculture_worker_for_cycles((3, 3, mode), 1):
            raise AssertionError(f"companion precheck shortage stopped {mode} worker")
        if simulator.companion_shortage_injections != 1:
            raise AssertionError("companion precheck did not inject one shortage")
        if simulator.companion_shortage_restorations != 1:
            raise AssertionError("companion precheck did not recover its shortage")
        if simulator.companion_reads < 2:
            raise AssertionError(
                f"companion precheck retry reused a stale request: reads={simulator.companion_reads}"
            )


def test_invalid_companion_cost_is_fatal_and_identifies_item() -> None:
    simulator = InvalidCompanionCostSimulator(Entities.Carrot)
    simulator.install()

    if transaction.perform_polculture_transaction(3, 3, transaction.HAY_MODE):
        raise AssertionError("invalid companion cost reported success")
    if len(simulator.messages) != 1:
        raise AssertionError(f"invalid companion cost was not reported once: {simulator.messages}")
    message = simulator.messages[0]
    for expected in ("companion=(4,3)", "expected=Carrot", "item=Hay", "phase=companion-setup"):
        if expected not in message:
            raise AssertionError(f"invalid companion diagnostic omitted {expected}: {message}")


def test_mixed_mode_contention_completes_two_workers_for_one_thousand_cycles() -> None:
    for mode in (transaction.HAY_MODE, transaction.CARROT_MODE):
        simulator = MixedModeStressSimulator()
        if mode == transaction.CARROT_MODE:
            for primary in simulator.companion_requests:
                companion_position = (primary[0] + 1, primary[1])
                simulator.companion_requests[primary] = [
                    (Entities.Bush, companion_position),
                    (Entities.Tree, companion_position),
                ]
        simulator.install()
        jobs = [(3, 3, mode), (11, 3, mode)]
        successful_transactions = 0

        for _cycle in range(1000):
            for job in jobs:
                if not transaction.run_polculture_worker_for_cycles(job, 1):
                    raise AssertionError(
                        f"{mode} stress worker failed at cycle {_cycle}: "
                        f"inventory={simulator.inventory} messages={simulator.messages[-5:]}"
                    )
                successful_transactions += 1

        if successful_transactions != 2000:
            raise AssertionError(f"{mode} stress count changed: {successful_transactions}")
        if simulator.injected_races == 0:
            raise AssertionError(f"{mode} stress injected no plant contention")
        if mode == transaction.CARROT_MODE and simulator.supply_visits == 0:
            raise AssertionError(f"{mode} stress never exercised owned Hay replenishment")
        if any("failed" in message for message in simulator.messages):
            raise AssertionError(f"{mode} stress lost a worker: {simulator.messages}")


def test_uncontended_stress_plant_has_no_supply_or_field_scan() -> None:
    simulator = MixedModeStressSimulator()
    simulator.install()
    simulator.inventory[Items.Hay] = 10

    if not transaction.plant_primary_for_transaction(3, 3, Entities.Carrot):
        raise AssertionError("uncontended stress Carrot plant failed")
    if simulator.supply_visits != 0:
        raise AssertionError("uncontended stress plant visited a supply tile")
    if simulator.full_field_scans != 0:
        raise AssertionError("uncontended stress plant performed a field scan")


def main() -> None:
    test_all_grass_startup_preserves_independent_tile_state()
    test_all_grass_tilling_and_harvesting_are_tile_local()
    test_all_grass_harvest_outputs_match_entities()
    test_inventory_race_hook_runs_at_action_boundary()
    test_hay_primary_reuses_natural_grass()
    test_carrot_primary_converts_natural_grass()
    test_conflicting_owned_primaries_are_replaced()
    test_primary_clear_failure_reports_observed_entity()
    test_polyculture_production_never_calls_clear()
    test_watering_races_are_nonfatal_for_both_modes()
    test_all_companion_entity_types()
    test_ground_conversion_matches_requested_entity()
    test_newly_planted_entities_are_watered_once()
    test_slow_growth_wait_uses_crop_readiness_and_ticks()
    test_stuck_growth_has_a_bounded_failure()
    test_different_existing_companion_is_replaced()
    test_changing_companion_requests_complete_one_hundred_transactions()
    test_companion_failure_reports_transaction_state()
    test_failed_plant_does_not_harvest_primary()
    test_out_of_region_request_is_rejected()
    test_invalid_request_can_reroll_own_primary()
    test_carrot_worker_replenishes_hay_after_unfavorable_companions()
    test_unsupported_carrot_input_reports_replenishment_phase()
    test_carrot_plant_race_replenishes_owned_hay_supply()
    test_sufficient_carrot_planting_uses_direct_live_cost_path()
    test_companion_plant_race_retries_and_rereads_request_in_both_modes()
    test_companion_precheck_shortage_retries_worker_in_both_modes()
    test_invalid_companion_cost_is_fatal_and_identifies_item()
    test_mixed_mode_contention_completes_two_workers_for_one_thousand_cycles()
    test_uncontended_stress_plant_has_no_supply_or_field_scan()
    print(
        "Passed bounded polyculture companion, ground, failure, ownership, reroll, and sustainability tests"
    )


if __name__ == "__main__":
    main()
