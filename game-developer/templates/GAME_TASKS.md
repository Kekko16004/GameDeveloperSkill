# GAME_TASKS — Registro Task

> Esempio Unity; con Nucleon le stesse righe usano `ncli` (build/lint/shot/play-test), `Content/Scripts/*.lua` + `test_<verbo>.lua` e `UI/index.html` (NUI).

> **Regola:** un task = un deliverable verificabile (un blueprint, un mondo, un batch di hero prop, un verbo con script + test + hook, una schermata UI). Target 60-80 task, max 90 ([task-decomposition.md](../references/task-decomposition.md)). Vietati task macro ("fai il villaggio") e task per click ("piazza muro 17", "istanzia prefab a (0,0,15)": le posizioni stanno nei JSON di blueprint/world/village). Un task è `[x]` solo con evidenza su disco (JSON di build/lint, GLB > 15KB, PNG, test verde, console 0 errori).

## Stato Globale
- **Totale:** 0 · **Fatti:** 0 (0%) · **In corso:** 0 · **Bloccati:** 0
- **Ultimo checkpoint:** nessuno (regressione + commit ogni 10 task `[x]`, vedi task-decomposition.md)
- **Tempo totale:** 0 min

## Legenda
- `[ ]` da fare · `[/]` worker attivo · `[x]` fatto con evidenza · `[!]` bloccato dopo 2 retry (motivo in Note; i task che non dipendono da lui vanno avanti)
- **Dipende:** ID dei task che devono essere `[x]` prima (vuoto = libero). Un `[!]` blocca solo chi lo cita qui.
- **Note:** `fg:wNN key:<chiave>[,<chiave>] gate:NN` per i task nati da un'ondata del focus group (piano `.gds/gates/plan-wNN.md`, launch-link.md §5); alla chiusura del gate il parent lancia `gate_link.py apply-status --write` e `todo --run`.
- **Ed:** `sì` se il task usa l'editor (prende il lock), `no` se lavora solo su file (JSON, script, test, mock, modelli): i `no` partono sempre in parallelo.
- **Note `agent:` / `lvl:`:** `agent:gd-level-designer` = lo specialista che lo fa (references/specialists.md); `lvl:<levels>/<Area>.nclevel` = il livello o sottolivello che il task modifica (Nucleon: un editor per livello, mai due task con lo stesso `lvl:` insieme). `tasks.py ready --json` li restituisce come `agent` e `level`.
- **Note `needs:` / `pre:brief`:** `needs:controls,characters.fur` = le scelte del designer da cui il task dipende: finché una è aperta non parte (`tasks.py held` dice quali e perché). `pre:brief` = ricerca, verifica strumenti, confronti e prototipi scelti dal designer, ammessi prima dell'approvazione del brief. `owner:ask needs:TEMA` = la domanda stessa: si chiude solo con la risposta.
- **Inizio:** `HH:MM` quando passa a `[/]`. **Durata:** minuti quando chiude (`[x]` o `[!]`), retry inclusi.
- **Chi scrive lo stato:** solo `scripts/tasks.py` (`start` / `done` / `block` / `reopen`), che aggiorna anche "Stato Globale". Mai a mano, mai dai worker: uno Stato cambiato in altro modo resta segnalato (`tasks.py verify`, pannello, hook) finché non si ripristina o si conferma con `tasks.py adopt`.

| ID | Fase | Descrizione (tutti i numeri che servono al worker) | Spec / File | Evidenza | Dipende | Ed | Stato | Inizio | Durata | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| TASK-001 | SETUP | Attach/create progetto Unity 6 URP, install GDS editor, `gds_ping`, git init + .gitignore Unity | `ProjectSettings/`, `Assets/Editor/GDS/` | `.gds/gates/04-project.md` PASS | | sì | [ ] | | | |
| TASK-002 | SETUP | Input actions (Move, Look, Interact E, Pause Esc) + tag/layer + scene `MainMenu` (index 0) e `MainGame` (index 1) | `Assets/Settings/`, `Assets/Scenes/` | console 0 | 001 | sì | [ ] | | | |
| TASK-010 | GREY | Greybox da `.gds/art/blueprints/PLAN.md` (`mode: probuilder`), ground top Y=0, controller del genere + `PlayerMovementTests` | `.gds/art/blueprints/*.json`, `Scripts/Player/*` | test verde + lint 0 + `.gds/screenshots/010-greybox-play.png` | 002 | sì | [ ] | | | needs:controls,camera |
| TASK-020 | KIT | Fetch famiglia kenney (medieval), catalogo, scala metrica, recolor palette GDD | `.gds/art/kit-catalog.json` | `.gds/gates/07-kit-fetch.md` | 001 | no | [ ] | | | |
| TASK-021 | WORLD | Overworld terrain 400 m, seed 42, flat villaggio (0,0,35), scatter pini/querce/rocce dal catalogo | `.gds/art/world/overworld.json` | world JSON PASS + lint 0 + sheet | 010, 020 | sì | [ ] | | | |
| TASK-030 | BP | BP-house_a — 3x2 celle, 1 piano, porta S1, finestra N0, tetto kit, interno tavolo + 2 sedie + baule, origin (0,0,12) | `.gds/art/blueprints/house_a.json` | build JSON + lint 0 + PNG | 020 | sì | [ ] | | | agent:gd-level-designer lvl:Content/Levels/Village/HouseA.nclevel |
| TASK-040 | HERO | Batch hero: relic, altar, signpost | `Tools/*.forma`, `.gds/art/exports/*.glb` | render letti + `check_glb` 0 + foto nel motore | 020 | no | [ ] | | | |
| TASK-050 | LOOK | Palette + `gds_lookdev stylized-day` + torce VFX | `Assets/Settings/LookDev_*.asset` | PNG con fog/bloom/ombre + lint 0 | 021, 030 | sì | [ ] | | | needs:look |
| TASK-051 | REVIEW | Art review #1 (`gds_sheet`, rubric R1-R7) | `.gds/gates/art-review-1.md` | media ≥ 4, nessun voto < 3 | 050 | sì | [ ] | | | |
| TASK-060 | SYS | Interact: `IInteractable` + `DoorInteractable` (slerp) + raycast nel controller + prompt HUD `[E] Apri` + test `Interact_OpensDoor` | `Scripts/Interaction/*` | test verde + console 0 | 010 | sì | [ ] | | | needs:controls |
| TASK-070 | UI | Main Menu — designer, 3-4 varianti (in parallelo con le altre schermate, scelta utente unica), UI Toolkit / NUI web (Nucleon) | `ui/main-menu/`, `Assets/UI/MainMenu.*` | mock HTML + PNG Play Mode | 001 | no | [ ] | | | needs:interface |
| TASK-090 | QA | Playtest completo (menu → obiettivo → win/fail) | `.gds/gates/playtest.md` | PNG Play Mode con HUD + tutti i test verdi | tutti | sì | [ ] | | | |
| TASK-091 | SLICE | Recap gate e report slice | `.gds/gates/slice.md` | tutti i gate PASS | 090 | no | [ ] | | | |
