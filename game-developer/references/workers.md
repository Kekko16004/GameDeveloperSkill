# Workers: contratto e scheduler

Il parent **non implementa**. Lancia un subagent isolato per ogni task/fase. Ogni worker riceve SOLO il suo file di fase (`phases/<fase>.md`), le righe di contesto e il **contratto** (DECISIONI, OWNS, DO / DO NOT, PROGRESS, REPORT, più le regole 7-9 su scelte di design, decisioni e salvataggi). Niente transcript precedente, niente "poi faccio anche la UI".

| Host | Come si lancia un worker |
|---|---|
| Claude Code | tool `Agent`, `subagent_type` = lo **specialista** della fase ([specialists.md](specialists.md): `gd-level-designer`, `gd-gameplay-programmer`, `gd-game-ui`, `gd-audio`, `gd-character-artist`, `gd-lookdev-lighting`, `gd-qa-performance`; installati nel progetto da `install_agents.py`), altrimenti `"general-purpose"`; **in background** (default): tutti i worker di un'ondata nello stesso messaggio, il parent viene svegliato a ogni chiusura |
| Kilo Code / OpenCode / Codex | tool `Task` (`general`) o l'equivalente subagent del client, più chiamate nello stesso messaggio; il corpo del file `agents/gd-*.md` della fase va incollato dopo il contratto |
| Host senza subagent | stesso flusso, il parent esegue un worker alla volta in sequenza con lo stesso contratto e la memoria su disco: mai fermarsi a chiedere una chat nuova |

Il layer deterministico ([gds-editor.md](gds-editor.md)) fa il lavoro di precisione: il worker scrive JSON e chiama `unity command gds_*` ([unity-cli.md](unity-cli.md); fallback `eval` / CoplayDev `execute_code`), non piazza pezzi a mano. Ogni gate che tocca la scena cita `lint: {"issues":0,...}` da `gds_lint`. Altri engine → stessi worker, stessi gate, verbi dell'adapter di [engines.md](engines.md): Nucleon [nucleon-loop.md](nucleon-loop.md) (`ncli.py`; l'indice dei file: il worker legge solo quelli della sua fase, `python scripts/context_budget.py --reads <fase> --engine nucleon` stampa la lista da incollare nel prompt, `config/phases.json`), Unreal [unreal-loop.md](unreal-loop.md), Godot [godot-loop.md](godot-loop.md).

## Contesto minimo (le uniche righe per ogni worker)

```
PROJECT=<abs path del progetto>  (file di lavoro in PROJECT/.gds/)
FOLDERS=<cartella di ogni tipo, copiata da `gds_paths.py content PROJECT`: levels, meshes, materials, textures, scripts, ui, audio, prefabs, animations, vfx, data; content = la principale>
GDD=<abs path GDD.md>
CONTEXT=<abs path .gds/GAME_CONTEXT.md (progetti vecchi: alla radice)>
TASKS=<abs path .gds/GAME_TASKS.md (progetti vecchi: alla radice)>
SKILL=<abs path game-developer/>
PHASE=<id> (+ TASK-id)
ENGINE=unity|nucleon|unreal|godot   (scelta dell'utente, `engine:` del GDD; il worker legge SOLO la riga del suo engine in engines.md)
IDENTITY=<abs path .gds/art/IDENTITY.md> + kit e preset delle luci (GDD)
GENRE=<riga di genres.md>
```

**Cartelle.** Nelle guide `<levels>`, `<meshes>`, `<scripts>`, `<content>`… sono le cartelle di `FOLDERS=`: il worker le sostituisce, non le indovina e non ne crea altre. Un file fuori posto si sposta coi suoi riferimenti prima di chiudere (`gds_paths.py check PROJECT`).

Vietato incollare conversazioni, screenshot chat, o "abbiamo già fatto greybox". Il worker rilegge `GDD.md` (prima di tutto "The game in one page"), `GAME_CONTEXT.md`, `GAME_TASKS.md`, `.gds/art/kit-catalog.json`, `.gds/art/blueprints/` e `.gds/gates/` da disco.

## Contratto (in OGNI prompt di worker o helper, dopo il contesto)

Lezione Buffet Panic!: due helper paralleli hanno sovrascritto lo stesso `.cs`; un worker è uscito dal brief e ha reso un report vago; i rate limit hanno ucciso worker a metà; decisioni già prese sono state riaperte più volte.

```
DECISIONI=<abs path DECISIONI.md>  — leggilo PER PRIMO. Quello che c'è è deciso: non riaprirlo, non segnalarlo come problema.
OWNS=<lista esplicita dei file/cartelle che questo worker può scrivere>
DO=<cosa fare, 2-6 punti numerati = gli item del report>
DO NOT=<cosa non fare: altre fasi, file vicini, "già che ci sono", tuning/bilanciamento non chiesto> + SEMPRE: non toccare la colonna Stato di GAME_TASKS.md (la cambia solo il parent con tasks.py; uno Stato cambiato da un worker viene segnalato dalla guardia)
PROGRESS=<abs path .gds/progress/<PHASE>-<TASK-id>.md>
REPORT=formato fisso di SKILL/templates/worker-report.md
```

1. **Proprietà dei file.** Il worker scrive solo i file in `OWNS` (+ il proprio gate e il proprio PROGRESS). Prima di scrivere un file non suo, o un file suo che è cambiato da quando l'ha letto (data/sha1 diversi da quelli annotati in PROGRESS), **si ferma e lo riporta** in "Stop sui file" del report. Niente merge creativi.
2. **Parallelo.** Il parent non lancia mai in parallelo due worker con file in comune negli `OWNS` (cartelle comprese). Un file condiviso (es. `PlayerController.cs`, `strings.csv`) ha un solo proprietario per giro; gli altri gli chiedono la modifica tramite il report. Un solo worker alla volta guida l'Editor Unity (lock qui sotto).
3. **Recinto DO / DO NOT.** Fuori da `DO` = deviazione: si fa solo se serve per chiudere un item di `DO`, e si scrive in "Deviazioni". Bilanciamento, tuning, testi e stile non chiesti sono sempre DO NOT.
4. **Report fisso** ([templates/worker-report.md](../templates/worker-report.md)): fatto (un item di DO per riga, con path di evidenza), deviazioni, aperto, file cambiati, stop sui file, numeri JSON. Il parent confronta il report con il brief: item mancante, lavoro fuori DO non dichiarato, "fatto" senza path → **FAIL, rilancio** con `GATE ROSSO:` + la differenza.
5. **Avanzamento riprendibile** ([templates/progress-checkpoint.md](../templates/progress-checkpoint.md)): il worker crea PROGRESS nel primo minuto e lo aggiorna dopo OGNI passo (fatto, prossimo passo, file toccati con sha1, lock). Rilanciato dopo un crollo (rate limit, sessione chiusa) **legge PROGRESS per primo** e riparte dal "Prossimo passo", senza rifare il fatto. Il parent, se un worker muore, lo rilancia con lo stesso prompt + `RIPRENDI da PROGRESS`.
6. **Deliverable mai in `Temp/` o `Library/`** (Unity li svuota alla chiusura). Catture, clip, backup, log da tenere → `.gds/captures/`, `.gds/screenshots/`, `docs/`, `.gds/_backup/`. `Temp/` solo per file usa-e-getta.
7. **Scelte di design dette chiaro.** Se il worker implementa una cosa in modo diverso dal brief (una soglia, un comportamento, un testo, un flusso), lo scrive in "Deviazioni" e in `design_changes` del gate: cosa, perché, `decided_by: implementer`. **Mai** "il proprietario ha chiesto X" se X non è nel brief o in `DECISIONI.md` con la fonte (lezione Buffet Panic!: una scelta del worker è stata attribuita al proprietario).
8. **Decisioni: solo proposte etichettate.** Un worker che pensa che una decisione vada cambiata non la cambia: scrive `Riapre la decisione: D-NNN — prove — proposta` nella sezione "Proposte" del report ([launch-link.md](launch-link.md) §4).
9. **Salvataggi del proprietario.** Prima di ogni Play/exe che può scrivere salvataggi o preferenze: backup (cartelle dei salvataggi + chiavi di registro/PlayerPrefs), salvataggi del Play in una cartella temporanea se il gioco lo permette, ripristino alla fine con controllo "identici" (hash). La riga va nel gate (`saves:`).
10. **Test rosso: dire cosa si e' cambiato.** Un test che fallisce per ordine di esecuzione o attese sbagliate si corregge, ma il report dice se ha cambiato lo script di gioco o il test e perche'. **Mai allargare una tolleranza o togliere un'asserzione per far passare.** La suite intera gira dopo l'ULTIMA modifica; se non e' girata, il report scrive "suite non eseguita dopo l'ultima modifica".
11. **`engine_gap:`.** Cio' che il motore non fa (input non iniettabile, dato mancante, difetto) si scrive nel gate come `engine_gap:` con la riproduzione minima e i numeri; il parent lo instrada. Un **bug del motore Nucleon** va nella inbox del motore con `engine_inbox.py new` (un file per bug, riproduzione, log, screenshot, severita': [nucleon/core.md](nucleon/core.md) §12) e nel gate resta solo il percorso (`engine_issues:`). Mai aggirarlo in silenzio, mai saltare il passo. Uno script che dipende da un dato del motore gestisce il nil in modo visibile (Nucleon: `t.need`), non lo ignora.
12. **Un editor per livello, per run.** Nucleon: ogni worker ha il suo editor headless (suo `--pref-dir`, desktop nascosto) e lavora sul SUO livello o sottolivello, con il lock di quel livello preso per ogni run; al massimo N editor sulla macchina (`hwdetect.py --editors`), le misure da sole ([nucleon/core.md](nucleon/core.md) §11). Unity / Unreal / Godot: un editor per progetto. Una sessione `serve` e' del worker che l'ha avviata e nessun altro la usa o la chiude ([nucleon/bridge.md](nucleon/bridge.md)).

## Retry

Se un worker chiude senza i file del gate, o con un report che non corrisponde al brief, il parent **rilancia lo stesso worker** con lo stesso prompt più `GATE ROSSO:` e **l'errore preciso**: la riga mancante del gate, il JSON di lint/build con `issues > 0`, le prime righe di `unity command console` o del test fallito. Mai solo "manca X". Max 2 retry, poi `[!]` (vedi il ciclo in [task-decomposition.md](task-decomposition.md)).

## Editor e lock

Due worker che compilano, costruiscono o lintano la stessa scena insieme si rovinano il risultato a vicenda. Per andare veloci si **separa il lavoro**: file fuori dall'editor in parallelo; con Nucleon anche gli editor in parallelo, **uno per livello o sottolivello** (fino a N = `hwdetect.py --editors`, [nucleon/core.md](nucleon/core.md) §11); con gli altri motori un editor per progetto:

- **Fuori dall'editor, in parallelo (fino a `parallel.maxWorkers`, default 6):** blueprint / world / village / spec Blender, script (C#, Lua, GDScript) senza compilare, test scritti, mock UI, ricerca e download asset, Blender headless, conversione `html2rml.py`.
- **Dentro l'editor** (qualsiasi recompile, build, lint, test, play, screenshot): Unity / Unreal / Godot uno alla volta; Nucleon uno per livello, le misure da sole:

| engine | prendi | rilascia |
|---|---|---|
| unity | `powershell -File SKILL/scripts/unity-lock.ps1 -ProjectPath PROJECT -Owner <PHASE:TASK-id>` | stesso comando + `-Release` |
| nucleon | nothing to do for ncli's own run commands (`play-test`, `capture`, `cycle`, `bench`, `playthrough`, `run-game`, `lint --play`): each takes its locks for the run and frees them (the GPU run lock + the lock of the level given with the global `--lock-level <level>`, else the whole project). Your own editor: `ncli --as <PHASE:TASK-id> --pref-dir PROJECT/Saved/gds-prefs/<TASK-id> --stdio <editor> serve`. Your own script that starts the engine: `ncli --as <PHASE:TASK-id> locked --owner <PHASE:TASK-id> -- <cmd>` (time limit, tree kill, freed on any exit) | `ncli lock status` / `ncli lock slots` show who holds what |
| unreal / godot | un solo client MCP / un solo processo headless: stesso file di lock JSON di ncli (`ncli lock` funziona per qualsiasi cartella) | idem |

  La sequenza va tenuta corta: niente ragionamenti lunghi mentre hai il lock, correggi il JSON e rientra. Rilascia anche se fallisci. Un lock è abbandonato quando il processo che lo teneva è morto o ha superato il tempo massimo dichiarato (default 10-15 min); chi aspetta vede chi lo tiene e da quanto. Il lock si tiene **per un run**, mai per un giro di lavoro. Una sessione `serve` è di chi l'ha avviata (`--as NOME`): nessun altro worker ci fa play-test, build o `session-stop`.
- Un worker solo prende comunque il lock: costa zero e protegge da worker rimasti appesi.
- Vale anche per gli helper che un worker lancia a sua volta: stesso contratto, `OWNS` disgiunti, un solo helper con l'editor.

## Scheduler a ondate (sempre continuo, tutto il parallelo possibile)

Il parent non lancia "una fase alla volta": lancia **un'ondata** = tutti i task pronti insieme.

1. **Pronti** = righe `[ ]` di `GAME_TASKS.md` con tutti i `Dipende` a `[x]` (i `[!]` e chi dipende da loro restano fuori); li elenca `python SKILL/scripts/tasks.py --project PROJECT ready`.
2. **Raggruppa**: task con `OWNS` disgiunti nella stessa ondata; due task con un file in comune → il secondo all'ondata dopo. Max `parallel.maxWorkers` (GDD `parallel:`) worker vivi. Task con l'editor (`ed: true` in `tasks.py ready --json`): mai due con lo stesso `level` (token `lvl:` nella Note) e al massimo N insieme (Nucleon `hwdetect.py --editors`, gli altri motori 1); `agent` (token `agent:`) e' il `subagent_type` ([specialists.md](specialists.md)).
3. **Lancia tutti nello stesso messaggio** (Claude Code: più `Agent` in background in una risposta) **insieme a** `tasks.py start ID ...` e all'aggiornamento della lista dei task del client (`tasks.py todo --json` → `TodoWrite` / `TaskUpdate`: i lanciati `in_progress`). I worker che toccano l'editor si mettono in coda da soli sul lock: preparano tutto fuori (JSON, script) e prendono il lock solo per la sequenza breve build → lint → shot.
4. **A ogni chiusura** (notifica): `tasks.py verify` (exit 2 = uno Stato cambiato fuori da tasks.py: rimetti la riga com'era, o `tasks.py adopt` se il cambio è verificato), verifica gate + report (contratto 4), `tasks.py done ID` (o `block ID --reason`), lista del client aggiornata (il task diventa ✓ `completed`), riga di avanzamento al proprietario, `panel.py --heartbeat` + `--drain`, e **riempi subito il posto libero** con il prossimo task pronto: niente attesa che l'ondata finisca tutta. Mai `GAME_TASKS.md` modificato a mano per lo stato.
5. **Mai fermarsi**: un `[!]` dopo 2 retry si salta; il parent si ferma solo quando nessun task è più eseguibile, o per una scelta dell'utente.
6. **Scelte dell'utente raggruppate**: le varianti di tutte le schermate si preparano in parallelo e si mostrano **insieme** in una sola domanda (una galleria per schermata, una risposta per tutte); intanto gli altri track continuano. Lo stesso per asset dell'utente e controllo di mercato: una sola sosta, non una per schermata.
7. **Checkpoint** (ogni 10 `[x]`, prima di art-review / playtest / slice) = l'unico punto in cui si aspetta che i worker con il lock finiscano. Al checkpoint il parent scrive anche il riassunto di sessione con `tasks.py summary`.
8. **Igiene delle ondate** (idea dalle regole di lavoro in parallelo di mango-gamedev, MIT): prima del brief si **toglie ciò che è superato** (vecchie spec, pagine, dati: un worker che le legge le rifà); una decisione presa mentre i worker sono vivi va **subito** a quelli che tocca (con la riga di `DECISIONI.md`); l'analisi di un worker torna nel suo report fisso, non come file extra; dopo ogni unione di lavori controllare i **duplicati che non danno conflitto** (una riga scritta due volte, due copie dello stesso punto in una scena).

Track che girano in parallelo dopo il greybox (ognuno con i suoi `OWNS`):

```
LOOK     visual-identity (tre direzioni → scelta) → kit-build plan + golden | kit-fetch
ART      kit-build batch ×N → world-gen → building-gen (batch) → level-build ×N → world-assembly → hero-asset ×N → lookdev → art-review
CODE     systems: un verbo = script + test (scritti fuori dall'editor) → test in coda → feel-baseline
UI       ui variants sopra una foto vera di TUTTE le schermate → scelta unica → ui build
SOUND    ricerca e mix → juice-audio
QUALITY  baseline-* (lingue, accessibilità, kit di prova, catture) appena il suo sistema esiste
```

Granularità: **un blueprint per worker** in level-build, hero-asset a gruppi di 3, kit-build a gruppi di 3-4, building-gen a gruppi di 5. In coda, quando le tracce sono chiuse: `juice`, seconda `art-review`, `playtest`, `polish` (un passaggio alla volta), `slice`.

---

## Le fasi

Un file per fase in [phases/](phases/); la riga di `config/phases.json` dice quali guide legge e quale specialista la fa. `python SKILL/scripts/context_budget.py --reads <fase> --engine <engine>` stampa l'elenco da mettere nel prompt.

| Momento | Fasi |
|---|---|
| Idea e identità | [gdd](phases/gdd.md) · prototype ([prototype.md](prototype.md)) · [visual-identity](phases/visual-identity.md) |
| Fondamenta | [project](phases/project.md) · [task-decomposition](phases/task-decomposition.md) · [greybox](phases/greybox.md) · fun-gate ([workflow-modes.md](workflow-modes.md)) |
| Oggetti e luoghi | [kit-build](phases/kit-build.md) · [kit-fetch](phases/kit-fetch.md) · [world-gen](phases/world-gen.md) · [building-gen](phases/building-gen.md) · [level-build](phases/level-build.md) · [world-assembly](phases/world-assembly.md) · [village](phases/village.md) · [hero-asset](phases/hero-asset.md) · [import-art](phases/import-art.md) · [characters](phases/characters.md) · asset-design, asset-variants, variant-pick ([structured-assets.md](structured-assets.md)) |
| Aspetto | [lookdev](phases/lookdev.md) · [art-review](phases/art-review.md) |
| Gioco | [systems](phases/systems.md) · [feel-baseline](phases/feel-baseline.md) · [juice](phases/juice.md) · [ui](phases/ui.md) · [baseline](phases/baseline.md) |
| Prove | [playtest](phases/playtest.md) · [polish](phases/polish.md) · [review](phases/review.md) · [slice](phases/slice.md) |
| Dopo il primo pezzo | [full-game](phases/full-game.md) · [design-review](phases/design-review.md) · [iterate-gate](phases/iterate-gate.md) |

I file di fase nominano i comandi Unity; con un altro `ENGINE=` ogni comando si traduce con la colonna di [engines.md](engines.md): `gds_ping`→ping, `gds_build/world/village`→build, `gds_lint`→lint, `gds_shot`→shot, `run_tests`/`editor_play`→test/play, `unity-lock.ps1`→lock. La prova resta identica.

## Fine fase

Il worker aggiorna il suo PROGRESS, scrive il gate e chiude con il report fisso. Il parent chiude la riga con `tasks.py done` (o `block`), aggiorna `GAME_CONTEXT.md` e la lista dei task del client, e riempie subito il posto libero dello scheduler con il prossimo task pronto. Nessuna sosta, nessun banner, nessuna chat nuova.
