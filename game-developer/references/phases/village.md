# PHASE village (SOLO se il GDD descrive un insediamento)

NON e il default del mondo. Caverna, dungeon, cripta, interno, citta, base sci-fi, natura aperta: NON lanciare questa fase — il mondo lo fa `level-build` secondo [environments.md](../environments.md) (kit genre, lookdev preset, recipe caverna).



Tu fai SOLO il layout del mondo. Leggi `village.md`, `scene-lint.md`, `GDD.md` (mappa/ambiente). Prerequisiti su disco: gli edifici di building-gen in `<meshes>/Exports/` e/o i blueprint kit in `.gds/art/blueprints/`.
1. Scrivi `.gds/art/blueprints/village_<name>.json` (template `SKILL/templates/blueprints/village_example.json`): strade = percorsi del GDD, piazza = hub, `buildings` con pesi (cottage 3, hero 1), `streetProps`/`plazaProps`/`fenceFile` dal kit catalog, `scatter` alberi/rocce dal kit nature, `terrain.enabled` false se il GDD e un interno.
2. `unity command gds_village --spec .gds/art/blueprints/village_<name>.json` → `buildings >= 6`, `warnings: []` (file mancanti → correggi nomi dal catalogo).
3. `gds_lint --autofix true` poi `gds_lint` → `issues: 0`.
4. Player spawn sulla piazza (sposta il Player del greybox). `gds_shot --view aerial` → `.gds/screenshots/025-village-aerial.png`, `--view hero` → `.gds/screenshots/026-village-street.png`.
VIETATO: piazzare edifici a mano, modificare i lotti generati, terreno senza collider, strade fuori dalla zona piatta.
Gate: `.gds/gates/07-village.md` con il JSON village, `lint:`, i 2 PNG.
