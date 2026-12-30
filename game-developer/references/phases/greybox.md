# PHASE greybox

Tu fai SOLO geometria giocabile + player che si muove. Vietato modellare, vietato kit, vietata l'interfaccia, vietato dire che il gioco è finito.

- Terreno con la **faccia superiore a quota 0** e collider. Un muro per linea condivisa fra stanze vicine.
- Controller della riga di `genres.md` del genere scelto; test di movimento che **gira** davvero.
<!-- engine: nucleon -->
- Un blueprint `.gds/art/blueprints/<name>.json` con sole `rooms` + `shapes`, gli stessi `name` di PLAN.md che userà level-build (si ricostruisce sul posto): `ncli cycle`. Mai muri uno a uno.
- `ncli lint --play` → `issues: 0`; `ncli play-test` verde; foto in Play.
<!-- /engine -->
<!-- engine: unity unreal godot web -->
- Stanze: `GDS.PB.Room(...)` oppure blueprint `mode: probuilder|primitives` da PLAN.md (stesso `name` che userà level-build). Stanze adiacenti = stessa cartella + `group`: `overlappingWalls: 0`, `overlappingFloors: 0`.
- `PlayerMovementTests` con `unity command run_tests`; `gds_lint --autofix true` poi `gds_lint` → `issues: 0`.
<!-- /engine -->
- **Mai incastrato, sempre visibile**: il bot prova ogni tipo di ostacolo, gli angoli e i passaggi stretti: corre contro per 2 s, poi preme ogni altra direzione, dopo 1 s deve essersi mosso. `stuck: 0`; con camere non in prima persona `hidden: 0`. Si corregge qui, dove costa niente.

Gate `.gds/gates/06-greybox.md`: `stuck:`, `hidden:`, test movimento, `lint:`, foto `.gds/screenshots/010-greybox-play.png`, 0 errori di console.
