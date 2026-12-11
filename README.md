# GameDeveloperSkill

Skill multi-host (Claude Code, Kilo, Codex, Cursor...) che porta un'idea a una **vertical slice giocabile e curata**, di qualsiasi genere e stile: intervista GDD approfondita, poi worker isolati che girano **tutti insieme** (scheduler a ondate, sempre continuo), ognuno chiuso da prove su disco (lint, test, screenshot con voto).

**L'engine lo sceglie l'utente** (prima domanda del GDD), **Nucleon è proposto per primo** (motore di default dal 2026-11-30); la skill si adatta con lo stesso contratto a 8 verbi (ping, build, lint, shot, test, play, lock, package). Alla stessa domanda si sceglie la cartella dei contenuti (le cartelle del progetto o una cartella `Game`); tutto quello che la skill fa per sé sta in una cartella nascosta `.gds/` del progetto.

| Engine | Ponte | Layer deterministico |
|---|---|---|
| **Nucleon (default)** | `scripts/ncli.py` → MCP integrato dell'editor (HTTP o stdio, ogni tool con `ncli tool`, elenco generato `ncli sync`, lock per livello, PNG su disco) | `ncli build` da spec JSON, Procedural World, terraform, sottolivelli costruiti in parallelo (un editor per livello), test Lua in Play, gate col profiler (`ncli perf-gate`), bug del motore nella inbox, UI come pagina web NUI |
| Unity 6 URP | Unity CLI (`unity command gds_*`) | C# GDS: mondi procedurali, blueprint, villaggi, lint, lookdev, personaggi, VFX |
| Unreal 5.8 | MCP ufficiale Epic | `gds_ue.py`, Megascans/Fab, Landscape + PCG |
| Godot 4 | headless (+ addon MCP se presente) | minimo |
| **Web** (Babylon.js + Rust/WebAssembly) | `bun` + `cargo`, Playwright senza finestra (`templates/web`, `scripts/web_gate.py`) | regole in Rust, livelli di qualità misurati dalla pagina sul telefono, misura dei frame |

![Nucleon: radura generata con la skill (terreno, foresta, villaggio KayKit CC0, luce del tramonto)](docs/samples/nucleon-glade-board.jpg)

*Nucleon, fatta interamente dalla skill da JSON: `nc_world.py` (terreno + scatter), `ncli build` (villaggio dal kit catalog), `nc_world.py look`, `ncli lint --play` (0 problemi). Bug dell'engine trovati: [docs/NUCLEON-ENGINE-NOTES.md](docs/NUCLEON-ENGINE-NOTES.md).*

## Skill aggiuntiva: `fivem-sollumz/`

Pipeline Blender + Sollumz per modelli GTA V / FiveM (prop statici, fisici, animati con YCD, UV, DUI, porte, luci,
Gen8 + Gen9), 100% pilotabile da Python. Vedi [fivem-sollumz/README.md](fivem-sollumz/README.md).

## Avvio

```bat
install.bat            :: installer da terminale: una copia in ~/.agents/skills, link solo dove serve, niente duplicati
update.bat             :: git pull + dipendenze GitHub all'ultima versione + reinstalla con le scelte salvate
start-dashboard.bat    :: console: progetto, FabCLI, stato di designer
```

macOS / Linux: `./install.sh`, `./update.sh`. Dettagli, opzioni, `doctor` e `uninstall`: [INSTALL.md](INSTALL.md).

Poi nel client: `/game <idea>` (o `/gdd`, `/playtest`, `/resumegame` dopo un crollo).

## Cosa c'è dentro

```
game-developer/
  SKILL.md                 orchestratore (parent)
  agents/                  specialisti di gioco gd-*.md (installati nel progetto in .claude/agents); gd-reviewer (revisore cieco) e gd-concept-designer (varianti 2D) dal metodo mango-gamedev
  references/              un file per fase/tema, letto on demand (nmodeller.md: backend 3D Blender / NModeller / automatico, Q19b)
  templates/Editor/GDS/    layer C# deterministico (World, LevelBuilder, Village, PB, SceneLint, LookDev, Shots, ...) + comandi CLI
  templates/Runtime/GDS/   runtime: Noise, VoxelWorld (chunk, greedy meshing, scava/costruisci), SkyGradient shader
  templates/world/         spec di esempio: terrain, island, dungeon, cave, voxel
  templates/blender/       generatore procedurale di edifici
  templates/unreal/        gds_ue.py (lookdev, lint, screenshot, import Fab, heightmap)
  templates/nucleon/       harness test Lua (gds_test.lua, test_move.lua), spec di esempio
  templates/*.md|json      DECISIONI, TESTER_README, feel-baseline, progress-checkpoint, worker-report, gate, gate-plan
  scripts/                 doctor, install GDS nel progetto, fetch kit/audio CC0, edifici Blender headless,
                           gate_link.py (contratto con game-launch-strategist), design_review.py (schermate/orfani, run a tempi),
                           ncli.py (ponte Nucleon), gds_paths.py (.gds/ e cartella dei contenuti), install_agents.py,
                           engine_inbox.py (bug del motore), hwdetect.py (quanti editor insieme), html2rml.py (RmlUi legacy)
  command/                 /game /gdd /playtest /resumegame /panel
  tools/tui/               console
docs/                      audit, roadmap, sample render
```

## Pipeline

`/game` → **Q0 engine (scelta dell'utente, Nucleon per primo) + cartella dei contenuti** → intervista (blocchi A-E, domande adattive) → (controllo di mercato offerto) → project → task (60-80, per deliverable) → greybox + test → kit → **world-gen** → edifici/livelli → hero prop → lookdev → **art review a punteggio** → personaggi → sistemi (verbo = script + test) → feel baseline (scena vera) → UI (varianti di tutte le schermate in parallelo, una sola domanda all'utente) → baseline di qualità → juice → art review → playtest → slice.

Dopo il greybox i track ART / CODE / UI / AUDIO / QUALITY girano in parallelo, ogni task affidato allo specialista giusto (`agents/gd-*.md`); con Nucleon ogni livello o sottolivello ha il suo editor (quanti insieme lo decide la macchina), con gli altri motori l'editor ha un solo driver alla volta (lock).

Dopo la slice: **design review** (mappa del gioco dal codice, mappa schermate con controllo orfani, run simulate a tempi) → piano dei gate → **gate di iterazione** con header leggibile da macchina → review "dopo". Con `game-launch-strategist` le due skill si passano il lavoro con file fissi (`references/launch-link.md`, contratto `gdl-v5`); senza, la skill lavora da sola.


**Quattro scelte a ogni progetto** (dal metodo di [mango-gamedev](game-developer/PROVENANCE.md), MIT): modalità `autonomous` o `director` (il proprietario approva ogni passo visibile), **gameplay first** (forme grezze finché il tratto non è divertente; a ogni fun gate si chiede se lo gioca lui o lo prova la skill con playtest e focus group), modellazione `structured` o `classic` (per hero, veicoli, edifici, armi e personaggi: progetto come dati in Python con test, disegni 2D quotati, varianti scelte da un revisore cieco o dal proprietario, 3D da script), varianti 2D `reviewer` o `owner`. Dettagli: [workflow-modes.md](game-developer/references/workflow-modes.md), [structured-assets.md](game-developer/references/structured-assets.md).

## Documentazione

- `INSTALL.md` — installazione e setup
- `docs/AUDIT-2026-09.md` — perché la pipeline è fatta così (con fonti)
- `docs/ROADMAP.md` — idee non ancora fatte
