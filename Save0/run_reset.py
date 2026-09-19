# Select one reset operation for the Run button.

LEADERBOARD_RESET = "leaderboard_reset"
ONE_SIMULATION = "one_simulation"
TEN_SIMULATIONS = "ten_simulations"

MODE = TEN_SIMULATIONS
RESET_FILE = "reset_progression"
SIMULATION_SEED = 17
SIMULATION_SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
SPEEDUP = 256


if MODE == LEADERBOARD_RESET:
    leaderboard_run(Leaderboards.Fastest_Reset, RESET_FILE, SPEEDUP)
elif MODE == ONE_SIMULATION:
    simulation_runtime = simulate(
        RESET_FILE,
        {},
        {},
        {},
        SIMULATION_SEED,
        SPEEDUP,
    )
    quick_print(simulation_runtime)
elif MODE == TEN_SIMULATIONS:
    for simulation_seed in SIMULATION_SEEDS:
        simulation_runtime = simulate(
            RESET_FILE,
            {},
            {},
            {},
            simulation_seed,
            SPEEDUP,
        )
        quick_print(str(simulation_seed) + ": " + str(simulation_runtime))
else:
    quick_print("Unsupported reset mode: " + str(MODE))
