# PHASE level-build

Tu fai SOLO UN blueprint, quello della riga (`.gds/art/blueprints/PLAN.md`).

1. Ruoli `floor wall wallDoor wallWindow corner roof stair` dal catalogo `.gds/art/kit-catalog.json`, una sola famiglia. Manca `wall` o `floor` → stanze del builder, oppure un edificio di building-gen come prop con collider esatto. MAI cubi.
2. Scrivi `.gds/art/blueprints/<name>.json`: pianta, aperture, pareti interne con porta, scale se c'è più di un piano, dettagli sulle facciate visibili (almeno 2: lanterne, insegne, tende, fioriere), recinzioni se il lotto ne ha, arredo, scatter fuori con raggio libero attorno.
<!-- engine: nucleon -->
3. Un blueprint = un'area = un **sottolivello** (`lvl:` nella Note). Il tuo editor, il tuo sottolivello caricato e reso corrente:
   `ncli --as level-build:<name> --pref-dir … --lock-level <sottolivello> --max-parallel auto cycle .gds/art/blueprints/<name>.json --owner level-build:<name>`; salva SOLO il tuo (`levels save`), mai `save_scene` del livello persistente.
4. Lint in `.gds/lint/scene-lint-<livello>.json` → `issues: 0`. Un errore si corregge nel JSON e si ricostruisce.
<!-- /engine -->
<!-- engine: unity unreal godot web -->
3. Lock (`unity-lock.ps1 -Owner level-build:<name>`), `unity command gds_build --blueprint …` → leggi `missingRoles`/`warnings`, correggi il JSON e rilancia finché `missingRoles: []`.
4. `gds_lint --autofix true` poi `gds_lint` → `issues: 0`, `overlappingWalls: 0`, `overlappingFloors: 0` (se no: `openings`/`omit`/`wallOwner` e ricostruisci i DUE blueprint della linea).
5. `gds_shot --out .gds/screenshots/020-build-<name>.png --view orbit1`, poi rilascia il lock. Build fallita: rilascia, correggi il JSON fuori dal lock, rientra.
<!-- /engine -->
VIETATO: piazzare muri a mano, modelli nuovi, seconda famiglia, «già che ci sono faccio anche la casa B».
Gate `.gds/gates/07-build-<name>.md`: `build:` JSON, `lint:` JSON, `scene: {instances, drawCalls, outOfReach}`, PNG.
