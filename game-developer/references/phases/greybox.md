# PHASE greybox

Tu fai SOLO geometria giocabile + player che si muove. Leggi `greybox.md`, `level-builder.md`, `unity-loop.md`, `geometra.md`, `scene-lint.md`.
Terreno: cubo/plane con **faccia superiore a Y=0** (cubo `[n,0.2,n]` a `y=-0.1`) e collider.
Stanze/edifici del greybox: `GDS.PB.Room(...)` oppure blueprint `mode: probuilder|primitives` da `.gds/art/blueprints/PLAN.md` (stesso `name` che userà level-build → rebuild in place). Vietato piazzare muri uno a uno.
Un muro per linea condivisa: stanze adiacenti = blueprint nella stessa cartella + `group`; il builder costruisce la linea una volta sola con le porte di entrambi (`omit` / `wallOwner` per forzare). Lint deve mostrare `overlappingWalls: 0`, `overlappingFloors: 0`.
Obbligo: Input System, controller della riga di `genres.md`, `PlayerMovementTests` che **giri** (`unity command run_tests` o `unity test`).
Vietato Blender. Vietato kit. Vietato UI Toolkit. Vietato dire che il gioco è finito.
Lint: `unity command gds_lint --autofix true` poi `gds_lint` → `issues: 0`.
Play Mode + screenshot `.gds/screenshots/010-greybox-play.png`.
Scrivi `.gds/gates/06-greybox.md` (test job_id, lint JSON, PNG).

**Mai incastrato, sempre visibile**: il bot prova ogni tipo di ostacolo, gli angoli e i passaggi stretti ([playtest.md](../playtest.md) "I bot"): `stuck: 0`, e con camere non in prima persona `hidden: 0`. Si corregge qui, dove costa niente.

Gate: `stuck:` e `hidden:` + test movimento verde + lint 0 + PNG greybox su disco + 0 errori console.
