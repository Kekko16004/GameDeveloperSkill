# Task decomposition — atomic by *deliverable*, not by click

Macro tasks ("make the village") make an agent stop early. Micro tasks ("place wall 17") burn tokens: 110+ rows, each with its own context load, prompt and gate. The rule is in between:

**One task = one verifiable deliverable = usually one deterministic call or one script+test.** Target **60-80 tasks** for a vertical slice (hard cap 90). Never a task without evidence on disk.

## Merge rules (what goes in ONE task)

| Merge into one task | Because |
|---|---|
| A whole building / room / area | one blueprint JSON → one `gds_build` → one lint |
| The whole procedural world (terrain + layers + scatter + water + spawn) | one `gds_world` call |
| Import + materials + collider + prefab of the same asset | the builder/import does all of it in one pass |
| Up to 3 hero props from the same source | hero-asset batch |
| Up to 5 buildings | building-gen batch |
| A verb's script + its test + its prompt hook (`DoorInteractable` + `Interact_OpensDoor` + `[E] Apri`) | same worker, same compile, same test run |
| Small related settings (tags/layers + input actions + quality) | one project-setup task |
| Palette + lookdev preset + local lights | one lookdev task |
| Two neighbouring passes of the same scene (`forms` + `secondary`, `story` + `accident`) | one `scene` task, closed separately |
| All SFX wiring for one system (door open/close/locked) | one audio task |

## Keep separate (never merge)

- Different gates: greybox ≠ world ≠ blueprint ≠ lookdev ≠ UI screen ≠ playtest.
- UI: one row for tokens and variants of all screens (one question), one row per screen to build.
- The golden pair of the kit and the first batch: no batch before the pair is approved.
- Each polish pass: one weakness, one row.
- **Every scene the player sees has its `scene` rows** ([scene-passes.md](scene-passes.md)), after its lookdev and before art-review; a slice without them stops at a draft.
- Each blueprint that another worker could build in parallel (the scheduler runs up to `parallel.maxWorkers` at once).
- Anything with a `[WAIT-USER-ASSET]` or user choice.
- Each art-review pass.

## Typical slice budget (≈ 70)

| Block | Tasks |
|---|---|
| Setup (project, packages, GDS, input, scenes) | 4-5 |
| Identity (three directions, sheet) + reference board + world spec + PLAN | 3-4 |
| Greybox + movement test | 3 |
| Kit: original = plan, golden pair, 4-6 batches, family photo; free = fetch + repaint + catalog | 7-9 or 3 |
| World-gen (1) + building-gen batches (1-2) | 2-4 |
| Blueprints (buildings/rooms/areas) | 6-12 |
| Hero props (batches of 3) | 2-4 |
| Lookdev + art review ×2 + fixes | 4-6 |
| Characters (player, 1-2 enemy types) + NavMesh | 3-4 |
| Systems (one verb/system = script + test + hook) | 10-15 |
| UI (4 screens + inventory/dialogue if any) | 4-6 |
| Audio + VFX + juice | 5-7 |
| Quality baseline (a11y, ui-quality, onboarding, loc, playtest kit, store capture) + feel baseline | 4-7 |
| Playtest with bots + fixes | 3-4 |
| Polish passes (one row each, up to `polishPasses`, chained: the parent stops when a pass finds nothing worth changing) + slice | 4-9 |

If the count goes above 90: merge by the table above. Below 50 for a normal slice: something macro slipped in — split it by deliverable.

## Scelte dell'inizio: righe in più ([workflow-modes.md](workflow-modes.md), [structured-assets.md](structured-assets.md))

Letta `gds_paths.py workflow PROJECT`, la decomposizione aggiunge (le righe contano nel budget dei 60-80):
- `gameplayFirst: yes`: una riga **`FUN-<tratto>`** (Fase `FUN`, Note `owner:ask`) per il primo tratto giocabile e per ogni tratto di peso successivo (non per task). `import-art`, `level-build` con kit, `lookdev` d'arte e `art-review` hanno `FUN-<tratto>` in `Dipende`; le fasi che preparano l'arte (`asset-design`, `asset-variants`, `hero-asset`, `world-gen`) no, e producono `staged`.
- `modelling: structured`: per ogni asset **importante** tre righe in catena `asset-design` → `asset-variants` → `variant-pick` (con `variantPick: owner`, `variant-pick` diventa una riga `OWNER` con `owner:ask`), poi `hero-asset` con la forma grezza, il 3D da script e la pagina. I prop minori restano una riga `hero-asset` classica.
- `mode: director`: una riga `OWNER` (`owner:ask`) per ogni punto di approvazione (varianti, forma grezza, look, pagina del movimento di ogni scena chiave, galleria UI, fun gate), sempre in `Dipende` di ciò che l'approvazione sblocca.
- **Lista dei modelli** (sempre, quando il GDD ha una tabella `## Assets`): il parent esegue `asset_refs.py init PROJECT` e `gate` ([asset-refs.md](asset-refs.md)); con `mode: director` una riga `OWNER` (`owner:ask`, "foglio dei riferimenti") in `Dipende` di ogni `asset-design` e `hero-asset` degli asset con decisione `pending`; con `autonomous` nessuna riga, il foglio resta agli atti.
- Le righe con `owner:ask` **non si lanciano come worker**: le chiude il parent con `tasks.py done` dopo la risposta in `DECISIONI.md`; `tasks.py ready` le elenca come pronte, il parent prepara la domanda e continua con il resto.

## Row format (`GAME_TASKS.md`)

Colonne: `ID | Fase | Descrizione | Spec / File | Evidenza | Dipende | Stato | Inizio | Durata | Note`.

```
| TASK-021 | BP | BP-house_a — 3x2 cells, 1 floor, door S1, window N0, kit roof, interior table+2 chairs+chest, origin (0,0,12) | .gds/art/blueprints/house_a.json | build JSON + lint 0 + PNG | 009 | [x] | 14:05 | 12 | kenney |
| TASK-034 | SYS | Interact: IInteractable + DoorInteractable (slerp) + raycast in PlayerController + HUD prompt [E] + test Interact_OpensDoor | Scripts/Interaction/* | test green + console 0 | 012 | [/] | 14:20 | | |
| TASK-040 | WORLD | Overworld terrain 400 m, seed 42, flat village spot (0,0,35), pines/oaks/rocks scatter | .gds/art/world/overworld.json | world JSON PASS + lint 0 + sheet | 009, 012 | [ ] | | | |
```

`Dipende` elenca solo le dipendenze vere (stesso asset, stessa scena, stesso script), così un `[!]` blocca il minimo indispensabile.

**Chi lo fa e dove** (token nella `Note`, letti da `tasks.py ready --json` come `agent` e `level`): `agent:<nome>` = lo specialista ([specialists.md](specialists.md); senza token vale la riga della fase); `lvl:<livello>` = il file di livello o sottolivello che il task modifica nell'editor (`lvl:<levels>/Isola/Porto.nclevel`). Con Nucleon e un mondo di più aree, task-decomposition scrive un sottolivello per area, un task `level-build` per area con il suo `lvl:`, e un task `world-assembly` (`lvl:` del livello persistente) che dipende dalle prime aree; i task con lo stesso `lvl:` non girano mai insieme, quelli con `lvl:` diversi sì (fino a N editor, [nucleon/core.md](nucleon/core.md) §11). Le fasi divise per specialista: juice = `juice-vfx` (`gd-lookdev-lighting`) + `juice-audio` (`gd-audio`) + `juice-feel` (`gd-gameplay-programmer`) con `OWNS` disgiunti; ogni gate con scena giocabile ha la sua misura `perf` (il task del gate o un task `perf` di `gd-qa-performance` subito dopo).

The description carries every number the worker needs (sizes, origins, counts, names from the catalog), so the worker never re-reads the GDD for it.

## Quality baseline tasks (technical sheet of the GDD, [quality-baseline.md](quality-baseline.md))

Planned at decomposition, not bolted on at the end. ESSENTIAL rows always; optional rows only if the GDD says `yes`.

| Task | When | Merge | Evidence |
|---|---|---|---|
| `LOC` string table + `loc_check` + font fallbacks for the GDD languages | right after project setup, **before** the first UI/system text | one task (+1 if CJK/AR: fallback + RTL screen) | `loc_check` JSON 0 errors, 1 PNG per script |
| `A11Y` remap kb+pad + restore defaults, text size, reduced motion (+ optional items) | after the HUD and Pause are chosen | essentials in one task, optionals in a second | tests + PNG of every screen at 150 % |
| `UIQ` fades ≤ 0.5 s skippable + hover/focus on every button + notice queue + shared-number check | after the 4 UI screens | one task | test/check JSON + PNG of hover/focus |
| `ONB` tutorial ≤ 4 steps + first-time hints + progressive disclosure | after systems | one task | PlayMode test of the steps + PNG |
| `FEEL` real-scene feel sims + `.gds/tests/feel-baseline.json` | after the core verb works in the real level | one task | gate with JSON |
| `PKIT` telemetry CSV + fresh-profile variant + `TESTER_README.md` | before the first build for testers | one task | CSV sample + README + variant save path |
| `CAP` store-capture tool | before store/focus-group screenshots | one task | `.gds/captures/<date>/manifest.json` |

Every later task that adds text uses string keys; every task that touches physics/controller/level runs the feel suite (gates.md §12).

## Owner decisions and focus-group waves

- **`DECISIONI.md`**: before writing tasks, read it (and, if present, `launch/00-intenzioni.md` + "Decisioni prese" in `launch/TODO.md`). No task may reopen a settled decision; a task that contradicts one is dropped, not "proposed".
- **Waves → gates → tasks** ([launch-link.md](launch-link.md) §5): when `launch/fg/waves/*-sintesi.md` or `launch/issue_status.json` exist, the parent writes `.gds/gates/plan-wNN.md` ([templates/gate-plan.md](../templates/gate-plan.md)) with only the **approved** proposals (§5.2: `in_lavorazione`, `ok del proprietario <date>` in the TODO, `00-intenzioni.md`, or said in chat → `DECISIONI.md`). One gate = one coherent batch (same screens or system, testable in one play session, usually 3-15 h), ordered (regressions from earlier gates first, then impact per hour, then dependencies), with hours. Then one task per gate item with `fg:wNN key:<key>[,<key>] gate:NN` in `Note`, phase `iterate-gate` ([workers.md](workers.md)), preceded by a `design-review` task when the review is older than the last gate.
- **Gate closed** (PASS): the parent runs `gate_link.py check`, `apply-status --write` (→ `risolto` / `da_verificare` in `issue_status.json`) and `todo --run` (→ `todo_track.py done`). Never edit `launch/` by hand beyond that ([launch-link.md](launch-link.md) §3).
- **Owner notes without a wave** (he played and lists problems): same flow, the plan source is his list; `closes:` only for keys that exist, otherwise `nessuno: note del proprietario`.

## User-provided assets

`asset-strategy: user-provided | hybrid` → `art/ASSET_MANIFEST.md` (file name, folder `.gds/art/exports/`, size in metres, pivot at base, `.glb`/`.fbx`) and ONE row per asset: `[WAIT-USER-ASSET] prop_x.glb → validate + import + rebuild blueprints that use it`. On `/resumegame` "ho messo i modelli": check the file (> 5 KB), mark `[x]`, `asset_ready: true`, rebuild.

## Lifecycle (il parent, per ogni task)

**Lo `Stato` non si scrive mai a mano:** solo `scripts/tasks.py` lo cambia (riga, `Inizio`, `Durata`, `Note`, "Stato Globale" con contatori e `Tempo totale`, in un colpo e in modo atomico). Così registro, pannello e lista del client non restano mai indietro. Ogni comando stampa una riga di avanzamento (`✓ TASK-021 fatto (12 min) · 23/68 (34%) · in corso 3 · pronti: TASK-030, TASK-031`).

1. **Scegli:** `python SKILL/scripts/tasks.py --project PROJECT ready` = TUTTI i `[ ]` con `Dipende` tutti `[x]`; tra questi quelli con `OWNS` disgiunti → un'ondata in parallelo (max `parallel.maxWorkers`, regola del lock e scheduler in [workers.md](workers.md)); a ogni chiusura il posto libero va al prossimo pronto.
2. **Avvio:** nello stesso messaggio in cui lanci i worker, `tasks.py start ID [ID ...]` (→ `[/]` + `Inizio`).
3. **Chiusura:** gate verificato su disco → `tasks.py done ID` (→ `[x]`, `Durata` dai minuti dall'Inizio, retry inclusi; avvisa se l'evidenza citata non c'è su disco: allora non è fatto); oppure, dopo 2 retry con l'errore preciso, `tasks.py block ID --reason "..."` (→ `[!]` + motivo in `Note`). Poi aggiorna il puntatore in `GAME_CONTEXT.md`.
3b. **Avanzamento visibile, sempre:** dopo ogni `start` / `done` / `block` il parent (a) riporta la riga stampata al proprietario, (b) aggiorna la lista dei task del client da `tasks.py todo --json` (Claude Code: `TodoWrite`, o `TaskCreate`/`TaskUpdate` dove esistono; stati `in_progress` / `pending` / `completed`), così ogni task chiuso compare spuntato ✓ anche nel terminale, (c) fa `panel.py --heartbeat` e `--drain`. Il pannello vede il cambio entro 15 s.
3c. **Guardia:** ogni scrittura di tasks.py lascia il riferimento `.gds/tasks-stamp.json` e una riga nel diario `.gds/tasks-journal.jsonl`. Uno Stato cambiato in altro modo (a mano, da un worker, da un altro strumento) resta segnalato finché non si rimette com'era o si conferma con `tasks.py adopt`: lo dicono `tasks.py verify` (exit 2), ogni altro comando di `tasks.py`, il pannello, l'hook git pre-commit (`tasks.py install-guard`, una volta dopo la task-decomposition) e, in Claude Code, l'hook dopo Edit/Write (`scripts/tasks_guard.py`, messo dall'installer). Con qualsiasi AI: `tasks.py verify` a ogni passo dello scheduler.
3d. **Riassunto di sessione:** `tasks.py summary` scrive `.gds/progress/SESSION-AAAA-MM-GG-HHMM.md` (fatti dall'ultimo riassunto, in corso, bloccati con motivo, pronti, "Cosa serve da te"). Il parent lo scrive a ogni checkpoint, prima di un resoconto lungo al proprietario e quando si ferma; `/resumegame` legge per primo il più recente.
4. **`[!]` non ferma la catena:** si salta e si continua con i task che non lo citano in `Dipende`. Si ferma tutto solo se nessun task è più eseguibile. I `[!]` si elencano all'utente alla fine (o al prossimo checkpoint), con il motivo.
5. **`[/]` trovato all'avvio** (`/resumegame`, sessione crollata, rate limit): controlla il gate su disco. Gate PASS → `tasks.py done`; gate mancante o FAIL → rilancia lo stesso worker con `RIPRENDI da PROGRESS` se `.gds/progress/<PHASE>-<TASK>.md` esiste (riparte dal "Prossimo passo"), altrimenti `tasks.py reopen` (e via il lock `Temp/gds-unity.lock` se lo teneva quel task).
6. **Decisione del proprietario** detta durante il lavoro: il parent la aggiunge subito a `DECISIONI.md` (ID, data, area, fonte) prima di lanciare il worker successivo.

## Checkpoint ogni 10 task `[x]`

Le run lunghe si rompono così: un sistema nuovo rompe un verbo vecchio, oppure un worker con poco contesto lascia uno script a metà. Ogni 10 task chiusi (e sempre prima di art-review, playtest e slice) il parent lancia un worker **checkpoint** (prende il lock Unity):

1. `unity command recompile` → `console` 0 errori (Nucleon: `ncli exe compile-blueprints` se ci sono `.ncbp`, `ncli log` 0 errori).
2. **Test incrementali, suite intera ai punti fermi.** Al checkpoint ogni 10 task: solo i test toccati dai file cambiati dall'ultimo checkpoint (Nucleon `ncli affected` → `NC_GDS_TEST=<lista>` + `--expect` già pronto; un file "core" cambiato — input, progetto, pawn, livello, `game.lua` — fa girare tutto; ogni `test_<verbo>.lua` dichiara `-- covers: <glob>`; Unity: le categorie dei test degli asmdef toccati). **Prima di art-review, playtest e slice: sempre la suite intera** (`run_tests` / `NC_GDS_TEST=1` + `ncli play-test --expect "GDS-TEST DONE pass=<tutti> fail=0"`). Nucleon in più, a ogni checkpoint: `ncli lua-check --strict` (chiamate sconosciute, argomenti delle native, sintassi) prima di qualsiasi Play.
3. `gds_lint` su ogni scena di gioco → `issues: 0`. Se esiste `.gds/tests/feel-baseline.json`: suite di feel nella scena vera → `worse: []` (playtest.md).
4. Scansione degli script `<scripts>/`: `TODO`, `NotImplementedException`, metodi vuoti in classi registrate in `GAME_CONTEXT.md`, script del registro non più su disco. Ognuno diventa un task di fix o viene giustificato nel report.
5. `unity command gds_scene_map` → `.gds/scene-map.md` aggiornata (Nucleon: `ncli call scene_list` → stessa tabella).
6. **Solo prima di art-review / playtest / slice:** confronto con il GDD (verbi, win/fail, schermate UI, stile, mondo) → differenze in `.gds/gates/drift-<n>.md`. Ogni differenza non voluta = task di fix.
6b. **Revisione cieca** ([review.md](review.md)): prima di art-review / playtest / slice (e dopo 3 checkpoint senza revisione) il parent lancia `gd-reviewer` in background sul diff dall'ultimo checkpoint, **senza** i report dei worker; verifica ogni risultato `sicuro` / `probabile` prima di correggerlo; un `sicuro` confermato e aperto tiene il checkpoint rosso. Non prende lock dell'editor.
7. Tutto verde → `tasks.py summary`, poi `git add -A && git commit -m "checkpoint TASK-<ultimo>: <n> task, tests <passati>/<totali>, lint 0"`. Rosso → task di fix prima di qualsiasi altro task (stessa fase del colpevole), poi si rifà il checkpoint.

Report in `.gds/gates/checkpoint-<n>.md` (JSON e conteggi, niente prosa). Se qualcosa si rompe dopo, `git diff` contro l'ultimo checkpoint mostra cosa è cambiato; nel caso peggiore `git restore` riporta gli asset a uno stato buono (prima chiedere all'utente).

## Speed

- Task liberi sempre in parallelo (scheduler a ondate, fino a `parallel.maxWorkers`): blueprint, batch hero, mock UI, script e test mentre l'editor costruisce. Il lavoro fuori dall'editor (JSON, script, modelli, mock) va in parallelo, i comandi dell'editor passano dal lock.
- **Colonna `Dipende` stretta**: un task dipende solo da ciò che usa davvero (un blueprint dal kit-catalog, non dal blueprint precedente; un sistema dal greybox, non dall'art). Ogni dipendenza inutile serializza la run.
- **Colonna `Editor`** (`sì`/`no`): i task `no` non aspettano mai il lock; il parent li lancia anche mentre un altro worker tiene l'editor.
- Un worker può chiudere **task consecutivi della stessa fase** in un solo giro (es. 3 blueprint dello stesso kit) se ognuno scrive la propria riga di gate.
- Le chiamate deterministiche restituiscono JSON: incolla il JSON nel gate, non descriverlo di nuovo.
- La colonna `Durata` serve: dopo un paio di run mostra dove si perde tempo (retry di lookdev, compile lunghi). Un task che dura più del triplo della mediana della sua fase va annotato in `Note` con la causa.
