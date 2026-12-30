# PHASE village (SOLO se il GDD descrive un insediamento)

Non è il default del mondo: caverna, dungeon, interno, città, base sci-fi, natura aperta li fa `level-build` ([environments.md](../environments.md)).

Tu fai SOLO il layout. Prerequisiti su disco: gli edifici di building-gen in `<meshes>/` o i blueprint del kit.
1. `.gds/art/blueprints/village_<name>.json`: strade = percorsi del GDD, piazza = centro, `buildings` con pesi (casa 3, edificio importante 1), arredo di strada e piazza dal catalogo, alberi e rocce attorno.
<!-- engine: nucleon -->
2. `nc_world.py build` in modo `village` (spec.md §4b), poi `ncli build` → almeno 6 edifici, avvisi vuoti.
3. `ncli lint --play` → `issues: 0`; punto di partenza del giocatore sulla piazza; foto dall'alto e dalla strada.
<!-- /engine -->
<!-- engine: unity unreal godot web -->
2. `unity command gds_village --spec …` → `buildings >= 6`, `warnings: []`.
3. `gds_lint --autofix true` poi `gds_lint` → `issues: 0`; Player sulla piazza; `gds_shot --view aerial` e `--view hero`.
<!-- /engine -->
VIETATO: edifici a mano, lotti modificati, terreno senza collider, strade fuori dalla zona piatta.
Gate `.gds/gates/07-village.md`: JSON, `lint:`, `025-village-aerial.png`, `026-village-street.png`.
