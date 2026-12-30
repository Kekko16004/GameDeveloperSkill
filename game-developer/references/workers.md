# Workers: contratto e scheduler

Il parent **non implementa**. Lancia un subagent isolato per ogni task/fase. Ogni worker riceve SOLO il suo foglio (sotto). Niente conversazione precedente, niente "poi faccio anche la UI".

| Host | Come si lancia un worker |
|---|---|
| Claude Code | tool `Agent`, `subagent_type` = lo **specialista** della fase ([specialists.md](specialists.md): `gd-level-designer`, `gd-gameplay-programmer`, `gd-game-ui`, `gd-audio`, `gd-character-artist`, `gd-lookdev-lighting`, `gd-qa-performance`; installati nel progetto da `install_agents.py`), altrimenti `"general-purpose"`; **in background** (default): tutti i worker di un'ondata nello stesso messaggio, il parent viene svegliato a ogni chiusura |
| Kilo Code / OpenCode / Codex | tool `Task` (`general`) o l'equivalente subagent del client, più chiamate nello stesso messaggio; `brief.py --with-agent` mette anche il ruolo nel foglio |
| Host senza subagent | stesso flusso, il parent esegue un worker alla volta in sequenza con lo stesso contratto e la memoria su disco: mai fermarsi a chiedere una chat nuova |

Il lavoro di precisione lo fa lo strumento del motore ([engines.md](engines.md)): il worker scrive JSON e lo lancia, non piazza pezzi a mano. Ogni prova che tocca la scena cita `lint: {"issues":0,...}`.

## Il foglio del lavoro

`python SKILL/scripts/brief.py --project PROJECT TASK-021 TASK-034` prepara un file per lavoro, `.gds/briefs/<TASK>.md`: contesto già compilato, riga del registro, contratto ([worker-contract.md](worker-contract.md)), file di fase e le sole parti di guida che quella fase usa con quel motore. Stampa, per ognuno, l'agente e la riga da dargli.

- Il parent passa **solo quella riga** come prompt. Non copia contratto, guide o conversazione.
- `OWNS` viene dalla colonna `Spec / File`, `DO` dalla descrizione: se il registro è vago il foglio è vago, si corregge la riga. In più: `--do "…"`, `--owns "…"`, `--dont "…"`.
- Dopo un crollo `--resume`; dopo una prova fallita `--red "errore preciso"`.

## Retry

Se un worker chiude senza i file del gate, o con un report che non corrisponde al brief, il parent **rilancia lo stesso worker** con `brief.py … --red` e **l'errore preciso**: la riga mancante del gate, il JSON di lint/build con `issues > 0`, le prime righe di `unity command console` o del test fallito. Mai solo "manca X". Max 2 retry, poi `[!]` (vedi il ciclo in [task-decomposition.md](task-decomposition.md)).

## Editor e lock

Due worker che compilano, costruiscono o lintano la stessa scena insieme si rovinano il risultato a vicenda. Per andare veloci si **separa il lavoro**: file fuori dall'editor in parallelo; con Nucleon anche gli editor in parallelo, **uno per livello o sottolivello** (fino a N = `hwdetect.py --editors`, [nucleon/core.md](nucleon/core.md) §11); con gli altri motori un editor per progetto:

- **Fuori dall'editor, in parallelo (fino a `parallel.maxWorkers`, default 6):** blueprint / world / village, script (C#, Lua, GDScript) senza compilare, test scritti, mock UI, ricerca e download asset, modelli in NucleonModeller, conversione `html2rml.py`.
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

Un file per fase in [phases/](phases/); la riga di `config/phases.json` dice quali parti di guida legge e quale specialista la fa: `brief.py` le mette insieme.

| Momento | Fasi |
|---|---|
| Idea e identità | [gdd](phases/gdd.md) · prototype ([prototype.md](prototype.md)) · [visual-identity](phases/visual-identity.md) |
| Fondamenta | [project](phases/project.md) · [task-decomposition](phases/task-decomposition.md) · [greybox](phases/greybox.md) · fun-gate ([workflow-modes.md](workflow-modes.md)) |
| Oggetti e luoghi | [kit-build](phases/kit-build.md) · [kit-fetch](phases/kit-fetch.md) · [world-gen](phases/world-gen.md) · [building-gen](phases/building-gen.md) · [level-build](phases/level-build.md) · [world-assembly](phases/world-assembly.md) · [village](phases/village.md) · [hero-asset](phases/hero-asset.md) · [import-art](phases/import-art.md) · [characters](phases/characters.md) · asset-design, asset-variants, variant-pick ([structured-assets.md](structured-assets.md)) |
| Aspetto | [lookdev](phases/lookdev.md) · [art-review](phases/art-review.md) |
| Gioco | [systems](phases/systems.md) · [feel-baseline](phases/feel-baseline.md) · [juice](phases/juice.md) · [ui](phases/ui.md) · [baseline](phases/baseline.md) |
| Prove | [playtest](phases/playtest.md) · [polish](phases/polish.md) · [review](phases/review.md) · [slice](phases/slice.md) |
| Dopo il primo pezzo | [full-game](phases/full-game.md) · [design-review](phases/design-review.md) · [iterate-gate](phases/iterate-gate.md) |

Nei file di fase le righe fra `<!-- engine: … -->` e `<!-- /engine -->` valgono solo per quei motori; il foglio tiene solo quelle giuste. Un comando Unity rimasto si traduce con la colonna di [engines.md](engines.md).

## Fine fase

Il worker aggiorna il suo PROGRESS, scrive il gate e chiude con il report fisso. Il parent chiude la riga con `tasks.py done` (o `block`), aggiorna `GAME_CONTEXT.md` e la lista dei task del client, e riempie subito il posto libero dello scheduler con il prossimo task pronto. Nessuna sosta, nessun banner, nessuna chat nuova.
