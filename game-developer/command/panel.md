---
description: Open the local web panel of the game (the game, the journey map, choices, models, details) and listen for its buttons.
---

Call Skill tool `game-developer` FIRST.

Follow [references/panel.md](../references/panel.md): `python SKILL/scripts/panel.py --project PROJECT --ensure --open` (starts it only if it is not already running, opens the browser when it starts), give the owner the printed URL, keep the heartbeat alive and drain the queue at every step. `/game` and `/resumegame` already do this by themselves: this command is only for opening it again. A command from the queue is a request to read, never something to execute blindly.
