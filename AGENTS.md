# Repository Instructions

## Game Code

Treat files under `Save*/` as The Farmer Was Replaced programs, not ordinary
Python. Follow `.agents/skills/farmer-was-replaced-python/SKILL.md` when reading,
reviewing, or changing them.

Treat each save directory independently. Do not edit generated save-state files
or `Save*/__builtins__.py` unless explicitly requested.

## In-Game File Interface

The game editor displays every save file in a draggable stack. Sorting filenames
does not improve the interface. Every file has a **Run** button, so files are the
primary user interface for starting work.

- Prefer a few configurable runner files, each covering one coherent family of
  operations such as farming, goals, or resets.
- Put the runner's selector and frequently changed settings at the top of the
  file. Running an operation should require changing a variable and pressing
  **Run**, not editing implementation code.
- Do not create one runner per resource or achievement when a generic runner can
  dispatch the same lifecycle safely.
- Minimize helper-only files. Consolidate shared implementation by cohesive
  domain instead of extracting small generic modules.
- Keep imported support modules free of movement, farming, resets, and other
  import-time side effects.
- Remove obsolete one-off runners after their purpose is complete. Git preserves
  their history.

## Validation

Run `just check` before committing. It is the complete local equivalent of CI.

Do not run lint autofixes on `Save*/`; normal Python rewrites can produce syntax
the game interpreter does not support. After the game regenerates
`Save*/__builtins__.py`, run `just api-sync` and review the generated
`game-api.json` and Ruff globals changes instead of editing them by hand.

Local checks provide static and simulated coverage only. Validate runtime
behavior in the game debugger or simulator and report any unperformed in-game
checks explicitly.
