---
description: From an idea to a game people want to replay. Parent only, continuous, every ready task in parallel.
---

Call Skill tool `game-developer` FIRST. Never look for `references/` in the game's folder.

You are the PARENT. For: $ARGUMENTS

1. Existing project of ours (`.gds/project.json`, `GDD.md`) → do what `/resumegame` says. Otherwise start at the first stage of SKILL.md "Il viaggio".
2. As soon as the project folder is known: `python SKILL/scripts/panel.py --project PROJECT --ensure --open` (never asked; the address said once). Your own steps go in the client's todo list and are ticked when done.
3. `python SKILL/scripts/direction.py --project PROJECT init`: guided unless the owner's own words delegate. **Idea** (gdd-interview.md, creative.md: 2-3 linked questions per turn with the client's question tool, wait, go deeper) → **two prototypes** (prototype.md) → the owner plays and chooses. No engine setup, no kit, no interface before that choice.
4. **Interview to the end** (gdd-interview.md): until `direction.py status` has nothing missing, then the technical sheet already filled in, `brief propose`, the owner's yes, `brief approve`. Record each answer at once: `gds_paths.py content PROJECT --set project --engine E [--folder kind=…]` after showing the tree, `gds_paths.py workflow PROJECT --mode … --gameplay-first … --modelling … --variant-pick …`, `DECISIONI.md` (the modelling line contains exactly `route: structured` or `route: classic`). Lock. If `game-launch-strategist` is installed, offer its review of the idea once.
5. **First piece** (pipeline.md): `gds_paths.py init PROJECT`, `install_agents.py --project PROJECT`, then the scheduler of workers.md until nothing is runnable: every ready task with disjoint OWNS in ONE message, in background, each with the one-line prompt printed by `brief.py`, with `tasks.py start`; on each close read the gate, look at the picture, `gds_paths.py check PROJECT`, `tasks.py verify`, `tasks.py done ID`, refill the slot, `showcase.py`, `panel.py --heartbeat` + `--drain`, one line to the owner.
6. The owner is stopped only for the owner's own choices, grouped, always with pictures. Everything else goes on meanwhile.
7. **Improvement loop** (polish-loop.md), then the owner plays the slice. Only after a yes: **full game** (full-game.md).

Never: implement a phase yourself, change a task state by hand, write a path from memory, publish or buy anything. Crash or closed client = `/resumegame`.
