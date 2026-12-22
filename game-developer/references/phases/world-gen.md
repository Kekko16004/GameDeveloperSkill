# PHASE world-gen (se il mondo del GDD è procedurale)

Tu fai SOLO il mondo da spec. Leggi `world-gen.md`, `scene-lint.md`, `.gds/art/kit-catalog.json`, `GDD.md` (world, worldSize, landmark, style).
1. Apri `.gds/art/world/<name>.json`: nomi scatter/prop = file veri del catalogo (stessa famiglia), dimensione da `worldSize`, `flat` per villaggio/arena/landmark, `seed` fisso.
2. `unity command gds_world --spec .gds/art/world/<name>.json` → `status: PASS`, `warnings` vuoti (nome mancante → correggi la spec e rilancia; mai a mano nella scena).
3. `gds_lint --autofix true` poi `gds_lint` → `issues: 0`.
4. `unity command gds_sheet --prefix .gds/screenshots/review/world`.
VIETATO: spostare alberi/rocce a mano, cambiare seed senza annotarlo, mondi più grandi del GDD.
Gate: `.gds/gates/07-world.md` con il JSON del risultato, `lint:`, PNG.
