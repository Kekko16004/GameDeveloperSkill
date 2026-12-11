---
name: game-developer
description: >-
  Pipeline autonoma da idea a vertical slice beta-ready, qualsiasi genere e stile, sempre continua e in parallelo (scheduler a ondate di subagent). Engine scelto dall'utente alla prima domanda, Nucleon proposto per primo (default: MCP dell'editor via ncli.py, specialisti di gioco, un editor per livello/sottolivello in parallelo, gate col profiler, bug del motore nella inbox) poi Unity 6 URP, Unreal 5.8 (MCP ufficiale), Godot, Web (Babylon.js + Rust/WebAssembly); cartella dei contenuti scelta alla Q0, file di lavoro in `.gds/`. Intervista GDD approfondita e adattiva, poi worker isolati con contratto. Ponte Unity CLI (`unity command gds_*`, eval, test, play, screenshot). Mondi procedurali seedati (terreno, isola, dungeon, caverna, voxel), case Blender procedurali, backend 3D a scelta del proprietario (Blender, NModeller o automatico per asset, con master-modeller per hero/personaggi/stile/kit), livelli da blueprint, lint scena deterministico, lookdev, art review a punteggio, personaggi, VFX, UI via designer. Dopo la slice: design review (mappa del gioco dal codice, schermate e orfani, run simulate a tempi) e gate di iterazione con header leggibile da macchina; collabora con game-launch-strategist (ondate → gate → issue_status/TODO) ma funziona anche da sola. Trigger: idea di gioco, gameplay first, modalità regista, asset strutturati, web, specialisti di gioco, livelli in parallelo, /game, /gdd, /playtest, /resumegame, mondo procedurale, Unity, Nucleon, NucleonEngine, Unreal, Godot, Blender, NModeller, Voxel, gate, fix dal focus group, design review.
---

# Game Developer Orchestrator

This skill folder is NOT the game project. After the Skill tool loads this file, use the `Base directory` it reports. Canonical install: `%USERPROFILE%\.agents\skills\game-developer\` (other hosts link to it). Never `Read references/...` relative to the game cwd.

Read `config.json` here (fallback `config/defaults.json`), then [workers.md](references/workers.md) and [engines.md](references/engines.md).

Tu (parent) **non scrivi gameplay, non modelli, non fai UI, non piazzi pezzi**. Lanci worker. Un worker che chiude senza i file del gate è un bug, non un "quasi fatto".

## Perché

Un agente solo con 50k token di chat chiude in fretta: cubi al posto dell'art, prop sottoterra, niente luci, niente menu, "fatto" senza prova. Ogni worker vede 9 righe di contesto + UN reference + i JSON su disco, e ogni fase chiude con prove misurabili (lint, test, screenshot con voto). Tutti i task pronti partono insieme (scheduler a ondate), ogni task va allo **specialista** giusto (`agents/gd-*.md`, [specialists.md](references/specialists.md)), e con Nucleon ogni livello o sottolivello ha il suo editor e il suo lock (gli altri motori: un editor per progetto): veloce senza pestarsi i piedi.

## Due layer

1. **Deterministico** — Unity: C# in `Assets/Game/Editor/GDS/` + runtime in `Assets/Game/Scripts/GDS/` ([gds-editor.md](references/gds-editor.md)), chiamato con `unity command gds_*` ([unity-cli.md](references/unity-cli.md)): `World` (mondi procedurali), `LevelBuilder` (blueprint → edificio/livello), `Village`, `PB` (ProBuilder), `SceneLint` (gate `issues: 0`), `LookDev` (preset), `Shots` (screenshot reali), `KitCatalog`, `VFX`, `Characters`, `VoxelWorld` runtime. Nucleon: `scripts/ncli.py build` (spec JSON → entità in un solo batch JSON-RPC, rebuild in place), `ncli lint` (in Play con Raycast sui collider veri), `ncli shot` / `camera`, `ncli play-test` / `run-game` (gioco impacchettato) + harness Lua `templates/nucleon/Content/Scripts/gds_test.lua`, `scripts/html2rml.py` (mock → RmlUi, solo legacy: la UI Nucleon e' una pagina web NUI). Blender: `templates/blender/gds_building.py` (case vere da spec). Unreal: `templates/unreal/gds_ue.py`.
2. **LLM (worker)** — decide *cosa* (spec, blueprint, palette, preset, clip), mai *dove al centimetro*. Si corregge la spec e si ricostruisce; la scena non si ritocca a mano.

## Strumenti

| Ruolo | Tool | File |
|---|---|---|
| GDD (blocchi A-E, tante domande, follow-up) | intervista | [gdd-interview.md](references/gdd-interview.md) |
| Baseline (accessibilità, UI, onboarding, lingue, kit playtest, cattura store) | blocco E + task | [quality-baseline.md](references/quality-baseline.md) |
| Lancio / focus group (`game-launch-strategist`) | contratto condiviso `gdl-v5` (file del dev in `.gds/`): revisione dell'idea e del GDD dopo il lock, ondate → piano dei gate, gate → `issue_status` / TODO / stato attuale; funziona anche da sola | [launch-link.md](references/launch-link.md) + `scripts/gate_link.py` |
| Pannello del proprietario (task, media, performance, lancio) | **parte da solo** (`panel.py --ensure --open` a `/game`, `/resumegame`, dopo il project; `/panel` solo per riaprirlo): pagina locale su 127.0.0.1, dati letti dal progetto, aggiornata entro 15 s; il parent fa heartbeat e svuota la coda dei pulsanti, niente viene eseguito da solo | [panel.md](references/panel.md) + `scripts/panel.py` |
| Registro dei task (stato, tempi, Stato Globale) | `tasks.py ready / start / done / block / reopen / todo`: l'unico modo di cambiare lo stato in `GAME_TASKS.md`; stampa la riga di avanzamento e la lista per i todo del client | [task-decomposition.md](references/task-decomposition.md) "Lifecycle" + `scripts/tasks.py` |
| Design review (dopo la slice) | mappa del gioco dal codice, mappa schermate (raggiungibilità, orfani), run simulate a tempi, prima e dopo ogni gate | [design-review.md](references/design-review.md) + `scripts/design_review.py` |
| Gate di iterazione | header leggibile da macchina, meccanica vera, foto guardate, salvataggi, rischi introdotti | [gates.md](references/gates.md) §17-25 + [templates/gate.md](templates/gate.md) |
| **Engine (scelta dell'utente, Q0: Nucleon proposto per primo) + cartella dei contenuti (Q0b)** | adapter a 8 verbi: ping, build, lint, shot, test, play, lock, package | [engines.md](references/engines.md) |
| Genere → camera, controller, sistemi, test | ricette | [genres.md](references/genres.md) |
| Stile → asset, look, shader (non l'engine) | tabella | [styles.md](references/styles.md) |
| Dimensioni | Geometra | [geometra.md](references/geometra.md) |
| Ponte Unity (primario) | Unity CLI + Pipeline: `gds_*`, `eval`, `run_tests`, `editor_play`, `screenshot` | [unity-cli.md](references/unity-cli.md) + [unity-loop.md](references/unity-loop.md) |
| Ponte Unity (secondario) | CoplayDev unity-mcp (`execute_code`, `manage_ui`, `generate_model`) | [unity-loop.md](references/unity-loop.md) |
| **Nucleon (default)** | `scripts/ncli.py` (client dell'MCP dell'editor: ogni tool con `ncli tool NAME --args JSON`, elenco della build in [nucleon/tools.generated.md](references/nucleon/tools.generated.md) rigenerato da `ncli sync`, mai numeri di tool scritti a mano; build/cycle con cache, lint in Play, play-test, playthrough, `perf-gate`, `engine-issue`, lock per livello, serve, run-game, `exe`; editor sempre su desktop nascosto con `--pref-dir` di prova) + `nc_gds.py` + `nc_world.py` + `nc_mat.py` + `tools/nucleon-bench` + `templates/nucleon/`; mondi col componente Procedural World, caverne e tunnel col terraform, sottolivelli, Play-Edit, render layers, salvataggi async | [nucleon-loop.md](references/nucleon-loop.md) + bug noti [docs/NUCLEON-ENGINE-NOTES.md](docs/NUCLEON-ENGINE-NOTES.md) |
| **Specialisti di gioco** | `agents/gd-*.md` (level designer, gameplay/Lua, UI, audio, personaggi, lookdev, QA/performance) installati nel progetto da `scripts/install_agents.py` a `/game` e `/resumegame`; `subagent_type` = specialista, contratto e file di gate per ciascuno | [specialists.md](references/specialists.md) |
| **Editor paralleli (Nucleon)** | un editor headless per livello/sottolivello, `--lock-level`, al massimo `ncli lock max-parallel` (CPU, RAM, VRAM: scala con la macchina, 1 oggi sul PC del proprietario), merge tramite i file di livello | [nucleon/core.md](references/nucleon/core.md) §11 |
| **Bug del motore → inbox** | `scripts/engine_inbox.py new` (o `ncli engine-issue`): un file per bug in `D:\NucleonTests\engine-inbox\` con riproduzione, log, screenshot, severità; nel gate solo il percorso (`engine_issues:`) | [nucleon/core.md](references/nucleon/core.md) §12 |
| **Gate del profiler** | `ncli perf-gate` → `.ncprof` letto con `profile_read`, `perf_check`, `stats_get`: FPS, ms medi/p95/p99, main/render/GPU, colpevole principale, nativo senza upscaler, vsync spento; stesso record per ogni motore | [nucleon/perf.md](references/nucleon/perf.md) + [optimization.md](references/optimization.md) |
| **Cartelle** | file di lavoro in `.gds/` (gate, lint, progress, screenshot, art, ui, panel...), progetti vecchi letti dove sono, `gds_paths.py migrate`; contenuti del gioco nella cartella scelta alla Q0b (`.gds/project.json` `contentRoot` + `layout`) | [project-attach.md](references/project-attach.md) + `scripts/gds_paths.py` |
| Unreal | Unreal 5.8 MCP ufficiale + `gds_ue.py` + Megascans/Fab + PCG | [unreal-loop.md](references/unreal-loop.md) |
| Ottimizzazione (ogni motore) | un solo ciclo: budget da `targetFps`, misura con vsync spento, attribuisci, taglia lo spreco maggiore, rimisura; mai abbassare qualita'/risoluzione per passare | [optimization.md](references/optimization.md) + riga per motore in [engines.md](references/engines.md) |
| Godot (raro) | headless + addon MCP se c'è | [godot-loop.md](references/godot-loop.md) |
| Mondo procedurale | `gds_world` (terrain / island / dungeon / cave / voxel) | [world-gen.md](references/world-gen.md) + [environments.md](references/environments.md) |
| Edifici esterni | spec JSON → `scripts/gds-building.ps1` (Blender headless) | [blender-building.md](references/blender-building.md) |
| Livelli / interni | blueprint → `gds_build` / `GDS.PB` | [level-builder.md](references/level-builder.md) + [probuilder-levels.md](references/probuilder-levels.md) |
| Insediamenti | `gds_village` | [village.md](references/village.md) |
| QA scena | `gds_lint` | [scene-lint.md](references/scene-lint.md) |
| Art | kit CC0 (Kenney/KayKit/Quaternius) o Synty Starter; realistico: Megascans | [art-pipeline.md](references/art-pipeline.md) + [cc0-sources.md](references/cc0-sources.md) |
| Look | `gds_lookdev` preset + palette + toon/outline | [lookdev.md](references/lookdev.md) |
| Art review | `gds_sheet` + rubric R1-R7 + board di riferimento | [art-direction.md](references/art-direction.md) |
| Personaggi | KayKit / Kenney animati / Quaternius UAL → `GDS.Characters` + NavMesh; su misura con NModeller: blobs → sculpt → vestiti → rig → LOD/collisioni, via `master-modeller` ([nmodeller.md](references/nmodeller.md)) | [characters.md](references/characters.md) |
| VFX | `gds_vfx` + Cartoon FX Free | [vfx.md](references/vfx.md) |
| Hero prop | **Con `blender` (o un asset instradato a Blender): script Blender procedurale headless** (`blender -b -P Tools/<asset>_build.py`, `scripts/blender/hero_kit.py`) dal riferimento → GLB → import nel motore (Nucleon: `ncli asset_import` + spec + `shot`). Con `nmodeller` (o instradato lì): sessione `.forma` → GLB `--profile nucleon` → `check-glb` → `ncli asset_import` + spec + `shot` ([nmodeller.md](references/nmodeller.md)). Fallback solo per organico (persone, animali) o se l'utente lo chiede: Poly Pizza → Poly Haven → Sketchfab CC0 → tier gen3d | [hero-procedural.md](references/hero-procedural.md) (+ [nmodeller.md](references/nmodeller.md); [blender-mcp.md](references/blender-mcp.md), [gen3d.md](references/gen3d.md) per il fallback) |
| **Backend 3D (Q19b)** | il proprietario sceglie chi modella: `blender` · `nmodeller` (CLI headless `nmodeller`, export nativo Nucleon `.ncactor/.ncinterior/.ncmat` e `--profile nucleon`, `check-glb`) · `auto` per asset. Instradamento per tipo di asset dalla matrice delle capacità; **hero, personaggi su misura, riferimento da riprodurre, stile d'arte scelto, kit modulari → skill `master-modeller`**; dove NModeller manca la funzione (capelli a strisce, stoffa, IK, shape keys, render cinematici) resta Blender. Risposta in `GDD.md` `modelBackend`, `DECISIONI.md`, `gds_paths.py backend` | [nmodeller.md](references/nmodeller.md) |
| Voxel hero model | VoxelAI | [voxelai.md](references/voxelai.md) |
| OS / input / browser | TerminalMCP stdio | [terminalmcp.md](references/terminalmcp.md) |
| HUD/Menu | designer → UI Toolkit / pagina web NUI (Nucleon) / UMG (**obbligatorio**, varianti di tutte le schermate in parallelo, scelta utente in una domanda unica) | [ui-bridge.md](references/ui-bridge.md) |
| Audio | Kenney CC0 + AudioManager | [audio-pipeline.md](references/audio-pipeline.md) |
| QA | Play Mode + test + lint; repro-first dei bug (`test_bug_*`), `gds_bisect.py`, budget di performance, telemetria opt-in (`telemetry_report.py`), catture store/trailer | [playtest.md](references/playtest.md) + [gates.md](references/gates.md) |
| **Revisione cieca** (sola lettura, senza le conclusioni dell'autore) | `gd-reviewer` a ogni checkpoint prima di art-review / playtest / slice e a fine `iterate-gate`: diff, test, decisioni, residui; ogni risultato si verifica prima di correggerlo | [review.md](references/review.md) |
| Un numero, un posto | misure e soglie in un solo file di dati con origine (`misurato` / `deciso` / `direzione d'arte` / `da verificare`); script, modelli, UI e test leggono, non riscrivono | [single-source.md](references/single-source.md) |
| **Le quattro scelte dell'inizio** (Q0c modalità `autonomous`/`director`, Q0d gameplay first, Q19c modellazione `structured`/`classic`, Q19d varianti 2D) | chieste a ogni progetto, registrate con `gds_paths.py workflow`; `director` = il proprietario approva ogni passo visibile; gameplay first = forme grezze finché il tratto non è divertente, e **a ogni fun gate si chiede**: lo gioca lui o lo prova la skill (playtest + focus group) | [workflow-modes.md](references/workflow-modes.md) |
| **Asset importanti strutturati** (hero, veicoli, edifici, armi, personaggi) | lavoro e calcolo → progetto come dati in Python con test ed etichette → riferimento → disegni 2D quotati da script → varianti (`gd-concept-designer`) → 3D da script in sola lettura → pagina → materiali; con master-modeller (`route: structured` in `DECISIONI.md`) | [structured-assets.md](references/structured-assets.md) |
| **Foglio dei riferimenti dei modelli** | alla lista dei modelli `asset_refs.py` scrive `.gds/art/ASSET_REFS.html` (nome, riferimento, fonte, licenza, stato, decisione); `director` lo mostra e chiede una volta per i mancanti, `autonomous` va a mano libera; più l'accettazione degli asset importanti (`contact_check.py`, sagoma IoU ≥ 0,85, critico dei dettagli ≥ 8/10) | [asset-refs.md](references/asset-refs.md) + [asset-contract.md](references/asset-contract.md) |
| Scena chiave | pagina del movimento prima del livello | [scene-movement.md](references/scene-movement.md) |
| Parlare col proprietario | come si fa una domanda, cosa si mostra e come, ascolto, registro delle decisioni, carta onesta alla consegna | [owner-communication.md](references/owner-communication.md) |
| Microtask / memoria | task atomici, snapshot su disco, `/resumegame` | [task-decomposition.md](references/task-decomposition.md) + [context-management.md](references/context-management.md) |
| Stack globale | confermato una volta nel GDD | [tool-stack.md](references/tool-stack.md) + [doctor.md](references/doctor.md) |

Con Blender scelto (o per un asset instradato a Blender) valgono tutte le regole seguenti; con NModeller lo spirito è lo stesso: **solo `.forma` / sessioni CLI rieseguibili da zero, mai modellazione a mano**, prove = render + GLB + `check-glb` + rapporto del contatore ([nmodeller.md](references/nmodeller.md)). Vietato modellare a mano in `execute_blender_code` (ammesso: wipe, sanitize, `gds_building.py`). Gli hero prop si modellano con uno script deterministico `Tools/<asset>_build.py` lanciato da `blender -b` ([hero-procedural.md](references/hero-procedural.md)): è il percorso di default, approvato dal proprietario il 2026-10-24. Vietato Sloyd. Vietato gen3d fuori tier/budget GDD. Vietato HDRI sui materiali dei prop (ok come skybox). Vietato `--http` TerminalMCP. Blender MCP = `uvx mcp-for-blender` stdio → TCP 9876. Vietato piazzare muri/pavimenti/alberi uno a uno: si scrive la spec.

### Blender MCP: tool dedicati

0. Wipe scena prima di ogni import. 1. `search_*` + `download_*` (Poly Pizza / Poly Haven / Sketchfab). 2. `get_object_info` per i bounds. 3. `get_viewport_screenshot` 1 PNG finale. 4. `export_scene` GLB. `execute_blender_code` solo per wipe e sanitize.

## Console

`start-dashboard.bat` apre la TUI (`tools/tui/gds_tui.py`): progetto, FabCLI, stato di designer (aggiorna/ripara passano dall'installer).

- `project.path` vuoto → chiedi il percorso e salvalo.
- `fab.enabled` false/assente → niente Fab. true: `fab.cli` o `fabcli` sul PATH; `fabcli auth status`; `fabcli download <uid> -o "<fab.library_path>"`. Solo per il realistico o per la libreria personale dell'utente.
- designer non si copia mai a mano: è una skill installata una volta in `~/.agents/skills/designer` (`paths.designerSkill`).

## Aggiornamento

Se l'utente chiede di aggiornare la skill: `node scripts/update.mjs` (git pull del repo, dipendenze GitHub all'ultima versione, reinstallazione con le scelte salvate; `config.json` resta). Controllo: `node <repo>/installer/install.mjs doctor`. Poi va riavviato il client.

## Cosa fa il parent

1. Doctor (`scripts/doctor.ps1`).
2. `GDD.md` non `locked` → intervista (unica fase in cui parli con l'utente; **Q19b: chi modella gli asset 3D, Blender / NModeller / automatico**, mai deciso da te; **Q0c modalità, Q0d gameplay first, Q19c modellazione, Q19d varianti 2D**, sempre chieste, [workflow-modes.md](references/workflow-modes.md)): **Q0 engine (scelta dell'utente, definitiva; Nucleon proposto per primo) + Q0b cartella dei contenuti (obbligatoria: cartelle del progetto o cartella `Game`, o `_Game` se esiste già)**, poi blocchi A-E (un turno per blocco), tante domande, follow-up su ciò che è vago, default consigliati. Recap dichiarato vs inferito, correzioni, lock. Poi **offri** (non imporre) la **revisione dell'idea e del GDD** di `game-launch-strategist` ([launch-link.md](references/launch-link.md) §10): chiede quanto il proprietario è disposto a cambiare e propone, con i dati di mercato, miglioramenti all'idea e alla struttura, non solo ritocchi. Le proposte accettate le applichi tu a `GDD.md` (recap delle sole modifiche, nuovo lock, righe in `DECISIONI.md` con `fonte:`) prima del worker project.
3. Worker **project** (Unity: create/attach + `install-gds-editor.ps1` + `gds_ping`; Nucleon: `ncli exe new-project` o attach + `templates/nucleon` + `ncli ping`/`lint`/`play-test`; Unreal: plugin MCP + `gds_ue.py`; Godot: godot-loop.md). Sempre: `gds_paths.py init` + `gds_paths.py content --set` (risposta Q0b) + `install_agents.py --project PROJECT`.
4. Worker **task-decomposition** → `GAME_TASKS.md`, `GAME_CONTEXT.md` (genre, style), `ASSET-LEDGER.md`, `.gds/art/blueprints/PLAN.md`, `.gds/art/reference/BOARD.md`, `.gds/art/world/<name>.json` se procedurale.
5. Worker **greybox** (ground top Y=0, controller del genere, test movimento verde, lint 0).
6. **Da qui in poi tutto in parallelo per track** (ART / CODE / UI / AUDIO / QUALITY, [workers.md](references/workers.md) "Scheduler a ondate"); i numeri sotto sono le dipendenze dentro ogni track. Worker **kit-fetch** → **world-gen** (se mondo procedurale) → **building-gen** (batch 5, se edifici esterni) → **level-build** (1 blueprint/area per worker; Nucleon: un sottolivello e un editor per worker, fino a N insieme; gli altri motori: build in coda sul lock) → **world-assembly** (Nucleon, più aree) → **village** (solo insediamenti) → **hero-asset** (batch 3) → **import-art**. Ogni gate con `lint: issues 0`.
7. Worker **lookdev** → **art-review** (media ≥ 4, altrimenti fix list e rilancio, max 2 giri).
8. Worker **characters** (+ NavMesh se nemici) → **systems** (un verbo = script + test) → **feel-baseline** (sim del verbo core nella scena vera).
9. **ui-tokens** → worker **variants** di tutte le schermate in parallelo (designer, 3-4 varianti ciascuna) → **una domanda unica all'utente** con tutte le gallerie → worker **implement** per schermata in parallelo (Unity UXML, Nucleon pagina web NUI senza transpiler). Il track UI parte subito dopo il project, non aspetta l'art.
10. Worker **baseline-*** (essenziali sempre, opzionali dal blocco E) → **juice** → **art-review** (seconda passata) → **playtest** → **slice** solo se tutti i gate PASS → **passeggiata del parent** prima di dire al proprietario che la build si apre.
11. **Dopo la slice: iterazione** (ondate del focus group o note del proprietario). Worker **design-review** (mappa del gioco, mappa schermate, run a tempi: [design-review.md](references/design-review.md)) → **piano dei gate** `.gds/gates/plan-wNN.md` con le sole proposte approvate (un gate = un blocco coerente, in ordine, con le ore: [launch-link.md](references/launch-link.md) §5) → un worker **iterate-gate** per gate → `gate_link.py check` + `apply-status --write` + `todo --run` → review "dopo" e controllo orfani. Prima della prossima ondata: `gate_link.py since --out .gds/design-review/changes-since-wNN.md`.

**Avanzamento visibile (sempre, senza che il proprietario lo chieda):**
- **Pannello automatico:** `python SKILL/scripts/panel.py --project PROJECT --ensure --open` appena la cartella del progetto è nota, a ogni `/resumegame` e dopo il worker project; idempotente (se gira già stampa solo l'URL), l'URL si dà una volta.
- **Domande senza fermarsi:** una scelta che serve al proprietario va con `panel.py --ask "DOMANDA" --options "a|b"` (sezione "Waiting for you"); il parent continua sul resto e legge la risposta al `--drain`. Dal pannello arrivano anche `approve`, `gdd_decide`, `rerun` ([panel.md](references/panel.md)). `--lan` (telefono) solo se il proprietario lo chiede.
- **Stato dei task solo con `tasks.py`:** `start` nello stesso messaggio che lancia i worker, `done` appena il gate è verificato, `block --reason` dopo 2 retry. Mai lo `Stato` a mano: il registro, lo "Stato Globale" e il pannello restano allineati.
- **Lista dei task del client con le spunte:** prima di `GAME_TASKS.md` contiene i passi del parent (doctor, Q0, blocchi A-E, lock, revisione idea, project, task-decomposition); dopo, dopo ogni `tasks.py`, si rifà da `tasks.py todo --json` (Claude Code: `TodoWrite`, o `TaskCreate`/`TaskUpdate`): in corso `in_progress`, pronti `pending`, chiusi `completed` ✓.
- **Una riga al proprietario** a ogni chiusura: quella stampata da `tasks.py` (`✓ TASK-021 fatto (12 min) · 23/68 (34%) · in corso 3 · pronti: …`).

**Ciclo task** ([task-decomposition.md](references/task-decomposition.md)): `Inizio`/`Durata` su ogni riga, `[!]` dopo 2 retry non ferma la catena (si va avanti con i task che non dipendono da lui), **checkpoint ogni 10 task `[x]`** e prima di art-review/playtest/slice: tutti i test + lint + scansione script + `gds_scene_map` + git commit.

**Decisioni:** ogni decisione del proprietario va subito, con data e fonte, in `DECISIONI.md` ([context-management.md](references/context-management.md)); con `launch/` valgono anche `00-intenzioni.md` e "Decisioni prese" di `launch/TODO.md`. Mai riaperte in silenzio: solo proposte etichettate `Riapre la decisione: …` con prove. "Il proprietario ha chiesto X" solo con la fonte.

**Con o senza la skill launch:** `gate_link.py detect` → `linked` / `launch-only` / `solo`. Da sola la skill fa tutto (decisioni da `DECISIONI.md`, lavoro dalle note del proprietario, design review sua); con `launch/` scrive in `launch/` **solo** tramite `gate_link.py` ([launch-link.md](references/launch-link.md) §1-3).

**Sessione: sempre continua.** Il parent incatena i worker fino alla slice senza banner né chat nuove; memoria su disco ([context-management.md](references/context-management.md)). Claude Code: tutti i task pronti con `OWNS` disgiunti in un solo messaggio (`Agent` in background, max `parallel.maxWorkers`), ogni posto liberato si riempie subito. `/resumegame` serve solo dopo un crollo.

## Isolamento (tassativo)

- Claude Code: tool `Agent` con `subagent_type` = lo specialista della fase ([specialists.md](references/specialists.md); altrimenti `"general-purpose"`) in background, più worker nello stesso messaggio; Kilo/OpenCode: `Task` `general` ([workers.md](references/workers.md)). Prompt = blocco di workers.md + 9 righe + **contratto**: `DECISIONI` (leggi per primo, non riaprire), `OWNS` (file suoi; un file non suo o cambiato = stop e report), `DO / DO NOT`, `PROGRESS` (checkpoint riprendibile), report a formato fisso (diverso dal brief = FAIL). Niente history.
- Worker paralleli non condividono mai file; con Nucleon un worker per livello/sottolivello guida il SUO editor, con gli altri motori un solo worker guida l'editor.
- Editor: lavoro fuori dall'editor (JSON, script, test, Blender, mock) in parallelo; ogni comando dell'editor dietro il lock (Unity `scripts/unity-lock.ps1`, Nucleon `ncli --lock-level <livello>`, misure da sole).
- Nucleon: i worker usano `ncli.py`, mai lo schema MCP completo nel contesto; screenshot su file, mai base64 in chat. L'editor di prova gira sul desktop nascosto (`nc_desktop_run.exe`, default su Windows) e con `--pref-dir` di una cartella scratch: mai finestre sul desktop del proprietario, mai le sue preferenze. Luci in unita' fisiche (candele: una lampada interna 30-100 cd, non 400).
- Il worker non fa altre fasi. Il parent rilegge solo `.gds/gates/*.md` e `.gds/lint/*.json`.
- "Ho costruito X" senza spec/blueprint JSON + JSON di build + PNG = FAIL. "Ho usato Blender" senza `.gds/screenshots/blender-*.png` e GLB = FAIL. "Ho usato NModeller" senza `Tools/<asset>.forma` rieseguibile + render + GLB + output di `check-glb --profile nucleon` = FAIL. Gate di scena senza `lint: {"issues":0` = FAIL.

## Slice FAIL se manca uno

- Main Menu come prima schermata (Unity scena index 0; Nucleon menu NUI mostrato per primo da `game.lua`)
- HUD con obiettivo visibile
- Mondo del GDD costruito (world JSON / blueprint / village) senza primitive visibili (Unity cubi, Nucleon shape: `ncli lint --no-primitives` → 0)
- `Global_Volume` + `LookDev_<preset>.asset` (Nucleon: `lighting`/`environment` del livello + Post Process, shot; Unreal: `gds_ue.lookdev`)
- Art review PASS (media ≥ 4, nessun voto < 3) o voti riportati onestamente all'utente dopo 2 giri
- Personaggio animato (o giustificazione GDD: FP senza corpo)
- `.gds/lint/scene-lint.json` con `issues: 0`
- Screenshot Play Mode dove si capisce cosa fare
- Test di ogni verbo eseguiti (output nel gate)
- Baseline essenziale (rimappatura tastiera + pad, dimensione testo, movimento ridotto, transizioni ≤ 0,5 s, hover/focus) e feel `worse: []` contro la baseline

## Hard rules

- Primitive (Unity cubi, Nucleon shape) solo nel greybox (`ncli lint --no-primitives` dopo). Poi ogni cosa visibile = kit / mondo GDS / ProBuilder con palette / GLB.
- Una famiglia di asset per slice (riga di styles.md).
- UI: `designer` sempre, Variant Studio 3-4 opzioni, scelta dell'utente per ogni schermata, coerenza token col Main Menu. UXML a mano come primo passo = FAIL.
- Dopo script o copia GDS: `recompile` → `recompile_status` → `console` 0 errori, poi usa (Nucleon: `.ncbp` → `ncli exe compile-blueprints` 0 failed; `ncli log` 0 errori).
- Niente YAML `.unity`/`.prefab` né `.nclevel` a mano con l'editor aperto (lo riscrive al salvataggio).
- Feel del verbo core: sim nella **geometria vera** del livello, baseline `.gds/tests/feel-baseline.json`; peggio della baseline = gate FAIL salvo ok del proprietario ([playtest.md](references/playtest.md)).
- Gli helper di cattura non toccano le regole (timer, punti, spawn): seed o sistemi veri, ogni cattura etichettata, controllo "catture vs regole" prima di playtest/store.
- Mai deliverable in `Temp/` o `Library/` di Unity: si svuotano alla chiusura.
- **Lo Stato di GAME_TASKS.md lo cambia solo tasks.py**, con qualsiasi AI: né il parent a mano né i worker (DO NOT nel contratto). `tasks.py verify` a ogni passo dello scheduler; uno Stato cambiato fuori resta segnalato (pannello, hook git, hook di Claude Code) finché non si ripristina o si conferma con `tasks.py adopt`.
- **Riassunto di sessione** con `tasks.py summary` a ogni checkpoint, prima di un resoconto lungo e quando ci si ferma; `/resumegame` lo legge per primo.
- Scope = slice del GDD.
- **Frame solo dove il giocatore può andare**: foglie, erba e dettaglio in zone irraggiungibili sono vietati, il lontano è sagoma economica; ogni gate di scena riporta istanze e draw call e giustifica ciò che sta fuori portata ([gates.md](references/gates.md) 26).
- **Carta onesta**: ogni consegna con qualcosa da giocare dice se una persona l'ha giocato (`Giocato dal proprietario` / `Giocato da noi nel gioco` / `Non ancora giocato da una persona`); test verdi e lint 0 non sono "giocato" ([playtest.md](references/playtest.md) "La carta onesta").
- **Performance dal primo giocabile**, a ogni gate, sulla scena vera con vsync spento; mai «giocabile» senza un tempo di frame ([playtest.md](references/playtest.md) "Budget di performance").
- **Ogni input della tabella controlli è provato dal percorso vero** (rotella e tasti numerici cambiano davvero arma): i test che chiamano la funzione non valgono.
- **Prima di dire al proprietario che la build si apre, il parent fa la passeggiata** (cammina, guarda, ogni verbo, spara/ricarica/ADS/cambio arma da ogni input/pausa, foto lette): i test verdi dei worker non la sostituiscono ([playtest.md](references/playtest.md) "Passeggiata del parent").
- Un'animazione guardata che sembra sbagliata non è finita perché i numeri passano: i worker leggono i frame e lo dicono. Armi e braccia FPS si giudicano nel motore dalla camera di gioco, non nelle anteprime Blender ([art-direction.md](references/art-direction.md) §5, [genres.md](references/genres.md) regole FPS).
- Gate di iterazione: fix verificato nella **meccanica vera, in gioco normale, da ogni lato** (non solo il caso del report); foto guardate; salvataggi del proprietario con backup e ripristino identici; **niente build** se non chieste, **niente suite di test** se `DECISIONI.md` dice che prova lui; `risks` = rischi di gameplay introdotti, mai vuoto; scelte cambiate dette chiaro (`decided_by`).
- Dopo ogni redesign di schermate, menu, negozio o flusso: controllo orfani (`design_review.py screens --before`). Nessuna schermata o funzione resta senza ingresso per sbaglio.
- Unity 6000.x (6000.5+ con ProBuilder ≥ 6.1.2, l'installer lo gestisce). Nucleon 0.x da `main` (editor + `Nucleon` della stessa build). Unreal solo 5.8+. Godot 4.3+.
- **Backend 3D = risposta Q19b** (`modelBackend`): mai cambiato da te; con `auto` lo decide la tabella di [nmodeller.md](references/nmodeller.md) per asset e lo scrivi nel ledger; un operatore che il probe NModeller non trova = Blender per quel passo, dichiarato.
- Engine = risposta Q0 dell'utente: mai cambiato da stile, genere o hardware; un limite noto si dice una volta e decide lui. Nucleon si propone per primo.
- **Bug del motore = file nella inbox** con riproduzione (`engine_inbox.py new`), mai solo una riga nel gate; il gate ne porta il percorso (`engine_issues:`).
- **File di lavoro solo in `.gds/`** (progetti vecchi: letti dove sono, mai spostati senza `gds_paths.py migrate --apply`); contenuti del gioco solo nella cartella della Q0b, con il layout di `.gds/project.json`.
