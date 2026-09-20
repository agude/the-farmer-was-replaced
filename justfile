ruff_version := "0.16.0"
python_version := "3.12.3"

default:
    @just --list

# Install the Python interpreter used by repository checks. Ruff remains a
# pinned, isolated uvx tool because this repository is not a Python package.
sync:
    uv python install {{python_version}}

# Run every read-only static check used by CI.
lint:
    uv run scripts/sync_game_api.py --check
    uvx ruff@{{ruff_version}} check .
    uvx ruff@{{ruff_version}} format --check .
    uv run scripts/check_game_code.py
    uv run scripts/check_skills.py

format:
    uvx ruff@{{ruff_version}} format .
    uvx ruff@{{ruff_version}} check --fix scripts

# Refresh committed API metadata after the game regenerates its editor stub.
api-sync:
    uv run scripts/sync_game_api.py

# Run the CPython cactus-sort harness against simulated game operations.
cactus-test:
    uv run scripts/test_cactus_sort.py

# Run regression tests for unsupported game-language syntax.
game-code-checker-test:
    uv run scripts/test_check_game_code.py

# Run the CPython layout classifier harness.
farm-layout-test:
    uv run scripts/test_farm_layout.py

# Run the CPython sunflower lifecycle harness.
sunflower-test:
    uv run scripts/test_sunflowers.py

# Run the CPython maze solver harness.
maze-test:
    uv run scripts/test_maze.py

# Run the CPython achievement maze layout harness.
achievement-maze-test:
    uv run scripts/test_achievement_maze.py

# Run the CPython achievement maze mapping harness.
achievement-maze-mapping-test:
    uv run scripts/test_achievement_maze_mapping.py

# Run the CPython reusable achievement maze harness.
achievement-maze-reuse-test:
    uv run scripts/test_achievement_maze_reuse.py

# Run the CPython parallel achievement maze worker harness.
achievement-maze-workers-test:
    uv run scripts/test_achievement_maze_workers.py

# Run the static Fastest Reset simulation launcher harness.
reset-simulation-test:
    uv run scripts/test_reset_simulation.py

# Run the CPython reset progression controller harness.
reset-progression-test:
    uv run scripts/test_reset_progression.py

# Run the reduced-cost end-to-end reset progression harness.
reset-end-to-end-test:
    uv run scripts/test_reset_end_to_end.py

# Run the CPython reset-safe farmer harness.
reset-farmers-test:
    uv run scripts/test_reset_farmers.py

# Run the static Fastest Reset submitted-window harness.
reset-entry-test:
    uv run scripts/test_reset_entry.py

# Run final implementation import and entry-point regression checks.
final-regression-test:
    uv run scripts/test_final_regression.py

# Run the CPython dinosaur-route and policy harness.
dinosaur-test:
    uv run scripts/test_dinosaurs.py

# Run the regular farming traversal integration harness.
regular-farming-test:
    uv run scripts/test_regular_farming.py

# Run the CPython fertilizer-policy harness.
fertilizing-test:
    uv run scripts/test_fertilizing.py

# Run the CPython indexed-drone dispatch harness.
parallel-farming-test:
    uv run scripts/test_parallel_farming.py

# Run the CPython shared traversal harness.
traversal-test:
    uv run scripts/test_traversal.py

# Run the CPython planting failure harness.
planting-test:
    uv run scripts/test_planting.py

# Run the CPython bounded hay harness.
hay-test:
    uv run scripts/test_hay.py

# Run the CPython bounded carrot harness.
carrot-test:
    uv run scripts/test_carrots.py

# Run the CPython bounded tree harness.
tree-test:
    uv run scripts/test_trees.py

# Run the CPython Weird Substance infection geometry harness.
weird-substance-geometry-test:
    uv run scripts/test_weird_substance_geometry.py

# Run the CPython Tree-and-Bush layout harness.
weird-substance-layout-test:
    uv run scripts/test_weird_substance_layout.py

# Run the CPython Weird Substance preparation harness.
weird-substance-preparation-test:
    uv run scripts/test_weird_substance_preparation.py

# Run the CPython Weird Substance infection harness.
weird-substance-infection-test:
    uv run scripts/test_weird_substance_infection.py

# Run the CPython Weird Substance cycle harness.
weird-substance-cycle-test:
    uv run scripts/test_weird_substance_cycle.py

# Run the CPython Weird Substance bootstrap harness.
weird-substance-bootstrap-test:
    uv run scripts/test_weird_substance_bootstrap.py

# Run the CPython bounded pumpkin harness.
pumpkin-test:
    uv run scripts/test_pumpkins.py

# Run the CPython bounded cactus-cycle harness.
cactus-cycle-test:
    uv run scripts/test_cactus_cycle.py

# Run the CPython bounded sunflower-cycle harness.
sunflower-cycle-test:
    uv run scripts/test_sunflower_cycle.py

# Run the CPython live resource-cost harness.
resource-cost-test:
    uv run scripts/test_resource_costs.py

# Run the CPython generic farming dispatcher harness.
farming-dispatch-test:
    uv run scripts/test_farming_dispatch.py

# Run the CPython Top Hat planner harness.
top-hat-test:
    uv run scripts/test_top_hat.py

# Run the CPython Top Hat entry-point harness.
top-hat-entry-test:
    uv run scripts/test_top_hat_entry.py

# Run the CPython generic goal-dispatch harness.
goal-test:
    uv run scripts/test_goal_dispatch.py

# Run the CPython achievement configuration harness.
achievement-config-test:
    uv run scripts/test_achievement_config.py

# Run the CPython achievement metrics harness.
achievement-metrics-test:
    uv run scripts/test_achievement_metrics.py

# Run the static Healer entry-point harness.
achievement-healer-test:
    uv run scripts/test_achievement_healer.py

# Run the static Carrot Master runner harness.
achievement-carrot-runner-test:
    uv run scripts/test_achievement_carrot_runner.py

# Run the Hay Master strategy harness.
achievement-hay-runner-test:
    uv run scripts/test_achievement_hay_runner.py

# Run the Maze Master strategy harness.
achievement-maze-runner-test:
    uv run scripts/test_achievement_maze_runner.py

# Run the CPython Dinosaur Master harness.
achievement-dinosaur-test:
    uv run scripts/test_achievement_dinosaur.py

# Run the CPython polyculture layout harness.
achievement-polyculture-test:
    uv run scripts/test_achievement_polyculture.py

# Run the CPython bounded polyculture transaction harness.
achievement-polyculture-transaction-test:
    uv run scripts/test_achievement_polyculture_transaction.py

# Run the CPython persistent polyculture worker harness.
achievement-polyculture-workers-test:
    uv run scripts/test_achievement_polyculture_workers.py

# Run the AST harness for continuous standalone runners.
runner-test:
    uv run scripts/test_runners.py

# Run the final repository architecture harness.
architecture-test:
    uv run scripts/test_architecture.py

check: lint game-code-checker-test cactus-test farm-layout-test sunflower-test dinosaur-test regular-farming-test fertilizing-test parallel-farming-test traversal-test planting-test hay-test carrot-test tree-test weird-substance-geometry-test weird-substance-layout-test weird-substance-preparation-test weird-substance-infection-test weird-substance-cycle-test weird-substance-bootstrap-test pumpkin-test cactus-cycle-test sunflower-cycle-test resource-cost-test farming-dispatch-test top-hat-test top-hat-entry-test goal-test achievement-config-test achievement-metrics-test achievement-healer-test achievement-hay-runner-test achievement-carrot-runner-test achievement-maze-test achievement-maze-mapping-test achievement-maze-reuse-test achievement-maze-workers-test achievement-maze-runner-test reset-simulation-test reset-progression-test reset-end-to-end-test reset-farmers-test reset-entry-test final-regression-test achievement-dinosaur-test achievement-polyculture-test achievement-polyculture-transaction-test achievement-polyculture-workers-test runner-test architecture-test

hooks-install:
    ln -sf ../../bin/pre-commit.sh .git/hooks/pre-commit
