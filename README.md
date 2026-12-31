# GameDeveloperSkill

Una skill per Claude Code, Kilo, Codex, Cursor e altri, che porta un'idea a un **gioco originale che si riconosce da una foto e si vuole rigiocare**. Lunga sulla creatività, corta sulla tecnica: tu parli del gioco, la skill compila la parte tecnica e te la fa confermare.

| Tappa | Cosa succede |
|---|---|
| **Idea** | intervista creativa e tre idee, ognuna con una regola che cambia il gioco |
| **Prototipo** | due prove grezze di 60-120 secondi: scegli giocando, non leggendo |
| **Primo pezzo** | identità visiva, oggetti fatti per quel gioco, interfaccia nata dal suo mondo, poi fino a 8 passaggi di miglioramento con controllo indipendente |
| **Gioco completo** | solo dopo il tuo sì: dimensione, curva, luoghi a gruppi, finale |
| **Pubblicazione** | versione pulita e materiale per il negozio; pubblichi tu |

**I motori:** Nucleon (proposto per primo), Unity 6 e Web sono curati. Unreal e Godot sono **sperimentali**.

**Le cartelle:** il gioco si salva nelle cartelle del tuo progetto, o in quelle che dici tu. Non nasce mai una cartella `Game`. Tutto ciò che la skill fa per sé sta in `.gds/`, e `gds_paths.py check` segnala ogni file finito fuori posto.

**Il pannello:** una pagina locale che si apre da sola, con il viaggio illustrato del gioco, le immagini prima e dopo, le domande che aspettano te e lo stato vero dei lavori.

| Engine | Ponte | Layer deterministico |
|---|---|---|
| **Nucleon (default)** | `scripts/ncli.py` → MCP integrato dell'editor (HTTP o stdio, ogni tool con `ncli tool`, elenco generato `ncli sync`, lock per livello, PNG su disco) | `ncli build` da spec JSON, Procedural World, terraform, sottolivelli costruiti in parallelo (un editor per livello), test Lua in Play, gate col profiler (`ncli perf-gate`), bug del motore nella inbox, UI come pagina web NUI |
| Unity 6 URP | Unity CLI (`unity command gds_*`) | C# GDS: mondi procedurali, blueprint, villaggi, lint, lookdev, personaggi, VFX |
| Unreal 5.8 (sperimentale) | MCP ufficiale Epic | `gds_ue.py`, Megascans/Fab, Landscape + PCG |
| Godot 4 (sperimentale) | headless (+ addon MCP se presente) | minimo |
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
  agents/                  specialisti di gioco gd-*.md (installati nel progetto in .claude/agents); gd-kit-modeller (oggetti del gioco), gd-concept-designer (identità visiva e varianti), gd-reviewer (revisore cieco)
  references/              una guida per tema, letta quando serve; phases/ = un file per ogni tipo di lavoro
  templates/Editor/GDS/    layer C# deterministico (World, LevelBuilder, Village, PB, SceneLint, LookDev, Shots, ...) + comandi CLI
  templates/Runtime/GDS/   runtime: Noise, VoxelWorld (chunk, greedy meshing, scava/costruisci), SkyGradient shader
  templates/world/         spec di esempio: terrain, island, dungeon, cave, voxel
  templates/unreal/        gds_ue.py (lookdev, lint, screenshot, import Fab, heightmap)
  templates/nucleon/       harness test Lua (gds_test.lua, test_move.lua), spec di esempio
  templates/*.md|json      DECISIONI, TESTER_README, feel-baseline, progress-checkpoint, worker-report, gate, gate-plan
  scripts/                 doctor, install GDS nel progetto, `brief.py` (un foglio per lavoro), fetch kit/audio CC0,
                           gate_link.py (contratto con game-launch-strategist), design_review.py (schermate/orfani, run a tempi),
                           ncli.py (ponte Nucleon), gds_paths.py e gds-folders.ps1 (le cartelle), slop_check.py (segni
                           di lavoro generico), showcase.py (immagini e tappe del pannello), install_agents.py,
                           engine_inbox.py (bug del motore), hwdetect.py (quanti editor insieme), html2rml.py (RmlUi legacy)
  command/                 /game /gdd /playtest /resumegame /panel
  tools/tui/               console
docs/                      audit, roadmap, sample render
```

## Come lavora

`/game <idea>` fa tutto il viaggio; ordine e dipendenze sono in [pipeline.md](game-developer/references/pipeline.md). Dopo la forma grezza del livello, look, oggetti, codice, interfaccia, suono e qualità vanno avanti insieme, ognuno con il suo specialista (`agents/gd-*.md`). Ogni lavoro chiude con prove su disco: test, controllo della scena, immagini guardate.

Prove che non si saltano: tre modi di giocare automatici (attento, normale, maldestro) devono finire il tratto, il giocatore non deve restare incastrato né sparire dietro qualcosa, e il tempo di fotogramma si misura nel livello vero.

Con `game-launch-strategist` le due skill si passano il lavoro ([launch-link.md](game-developer/references/launch-link.md)); senza, questa lavora da sola. I crediti sono in [PROVENANCE.md](game-developer/PROVENANCE.md).

## Documentazione

- `INSTALL.md` — installazione e setup
- `docs/AUDIT-2026-09.md` — perché la pipeline è fatta così (con fonti)
- `docs/ROADMAP.md` — idee non ancora fatte
- [docs/evidenze/Engine_gaps_Nucleon_Skills.md](docs/evidenze/Engine_gaps_Nucleon_Skills.md) — che cosa manca oggi a NucleonEngine, a NucleonModeller e alle due skill, e che cosa fare intanto
- [docs/evidenze/prove_prima_dopo.md](docs/evidenze/prove_prima_dopo.md) — venti richieste, versione vecchia e nuova: 13 superate, 7 a metà; bersaglio sui token non raggiunto
- [docs/evidenze/Verifica_rendering_12.md](docs/evidenze/Verifica_rendering_12.md) — dodici tecniche di rendering, accese e spente, con la tavola
