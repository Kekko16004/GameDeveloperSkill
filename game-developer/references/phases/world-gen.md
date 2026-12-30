# PHASE world-gen (se il mondo del GDD è procedurale)

Tu fai SOLO il mondo da spec. Nomi di scatter e prop = file veri di `.gds/art/kit-catalog.json` (una famiglia), dimensione da `worldSize`, zone piatte per villaggio / arena / luogo simbolo, `seed` fisso e annotato.

<!-- engine: nucleon -->
1. Scegli la strada nella tabella "Nucleon" qui sotto; la ricetta è un file (`.gds/art/world/<name>.json` o `.ncworld`), i numeri vengono da `BOARD.md`.
2. Genera; avvisi vuoti; impronta del mondo nel gate. Un errore si corregge nella ricetta, mai nella scena.
3. `ncli lint --play` → `issues: 0`; foto dall'alto e all'altezza del giocatore, lette.
<!-- /engine -->
<!-- engine: unity unreal godot web -->
1. `.gds/art/world/<name>.json`, poi `unity command gds_world --spec …` → `status: PASS`, `warnings` vuoti.
2. `gds_lint --autofix true` poi `gds_lint` → `issues: 0`; `gds_sheet --prefix .gds/screenshots/review/world`.
<!-- /engine -->
VIETATO: spostare alberi o rocce a mano, mondi più grandi del GDD.
Gate `.gds/gates/07-world.md`: JSON del risultato, `lint:`, PNG.
