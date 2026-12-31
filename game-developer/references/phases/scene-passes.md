# PHASE scene-passes

Goal: one scene, from draft to the bar in `scene-passes.md`, pass by pass.

1. `scene_passes.py status --scene <id>`: continue from the first open pass; `init` when there is none. Never start again from `forms` because the session is new.
2. Work one pass: change only what the pass is about, in the scene's source.
3. Photograph the three cameras before and after, same exposure, time and seed; `shot` stores them.
4. The verdict comes from someone who did not build it (`gd-reviewer`), who gets the two sets without labels.
5. `close` (for `materials` also `--surfaces MODELS`, which refuses plastic: `surfaces.md`; for `contact` also `--things MODELS`, which refuses what would fall over) with the verdict, the weakest thing left and what you changed. Show the owner one before/after line per closed pass.
6. After `cost`: `score`, then `check`. Exit 1 means that the scene is not finished: reopen the pass it names.

Stop and ask only when a choice changes the direction (mood, period, route), not to have a pass approved.

Gate `.gds/gates/NN-scene-<id>.md`: output of `check`, the board, the ten scores, limits of the engine or of the modeller met on the way.
