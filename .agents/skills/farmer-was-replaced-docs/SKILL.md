---
name: farmer-was-replaced-docs
description: Provides vendored Markdown references for The Farmer Was Replaced's wiki, available functions, community documentation, and game constants. Use when answering questions about the game's API, language, mechanics, unlocks, or documented behavior.
---

# Farmer Was Replaced Docs

Use the bundled references as the first source for questions about The Farmer
Was Replaced. Read only the reference that matches the question:

- `references/wiki.md` is the official wiki index and links to the game's
  documentation topics.
- `references/available-functions.md` is the official function reference,
  including return values, tick costs, and examples.
- `references/community-reference.md` is a broader community-written guide
  covering language behavior, mechanics, and automation patterns.
- `references/game-constants-reference.md` lists canonical unlock, entity,
  ground, item, and direction names.

The wiki is authoritative when sources disagree. Treat the community guide and
GitHub constants list as secondary references. The copies are snapshots and
include their source URL and retrieval date; verify version-sensitive behavior
against the live wiki or the in-game documentation before changing game code.

For code in a `Save*/` directory, also follow the repository's
`farmer-was-replaced-python` skill and the save's generated API stub. These
references do not replace in-game validation.

## Refresh references

Run the bundled updater from the repository root when the snapshots need to be
refreshed:

```sh
.agents/skills/farmer-was-replaced-docs/scripts/update-docs.sh
```

The updater requires `curl`, `jq`, `pandoc`, and `uvx`; it replaces only the four
generated Markdown files in this skill's `references/` directory.
