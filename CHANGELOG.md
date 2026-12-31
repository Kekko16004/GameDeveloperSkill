# Changelog

## 2026-12-31: venti casi provati, i difetti trovati e corretti

| Cosa | Dove |
|---|---|
| **Guida dell'intervista più corta**: da 3.431 a 2.274 token, stesse regole. Un test fallisce sopra 2.300 | `references/gdd-interview.md`, `tests/test_guides_say.py` |
| **Corretto: una riserva spariva.** «Il salto lo decido io», poi una delega dei comandi, e il salto passava alla skill. Ora vince la parola più stretta, in ogni ordine | `scripts/direction.py` |
| **Corretto: tre parole chiudevano un tema.** «Giocabile sui tetti» resta da approfondire, come la protagonista: `places`, `look`, `controls` | `scripts/direction.py` |
| **Corretto: un sì vale per la pagina vista.** Se la pagina di `GDD.md` cambia dopo l'approvazione, la produzione aspetta la conferma. «Non lo so» non è una risposta; una scelta che contiene «ma» non è un rifiuto | `scripts/direction.py` |
| **Le prove si dichiarano**: `--simulated` anche su `delegate`, `reserve`, `revoke`, `exclude`, `trial` | `scripts/direction.py` |
| **Contratto degli asset**: colori dei vertici, livelli lontani, parti sparite, doppioni. Ciò che non si può confrontare non è più detto «invariato» | `scripts/asset_contract.py` |
| **Mai più materiali di plastica**, in ogni motore: rilievo e rugosità misurati contro 112 superfici vere scansionate. Legge un `.glb`, le mappe sciolte o tutti i materiali di un progetto Unity senza aprirlo; ferma ciò che è più liscio di ogni scansione del suo tipo e dice quanto cambiarlo. La passata «materiali» di una scena non si chiude senza | `scripts/plastic_check.py`, `scripts/scene_passes.py`, `references/surfaces.md` |
| **La vernice non si fa in 3D**: strisce pedonali, linee, crepe, macchie e scritte sono decalcomanie o uno strato del materiale; rilievo sottile nelle normali, fughe e ciottoli in parallasse, mesh solo per ciò che cambia la sagoma. Il controllo le trova in un `.glb`, nelle scene Unity e nei livelli Nucleon, e dice quanti pixel vale un rilievo da vicino | `scripts/paint_or_mesh.py`, `scripts/ncli.py`, `references/surfaces.md` |
| **Girare un filmato in Nucleon**: il comando che rende una sequenza a tempo fisso, i valori giusti con il motivo misurato, il fuoco che segue l'occhio, la luce su un soggetto solo, e tre trappole trovate provandolo (eventi saltati, esposizione che si assesta durante la ripresa, schermata di caricamento nel primo fotogramma) | `references/nucleon/film.md`, `references/cutscenes.md` |
| **Corretto: le foto di prova erano scattate troppo presto.** Tre fotogrammi dopo uno spostamento della camera (quattordici nei confronti), quando pelo, lucidi e luce rimbalzata ne vogliono quaranta: si giudicava una scena più buia di quella vera | `gds_capture.lua`, `render_check.py` |
| **Una strada con i suoi numeri** e il piano vicino della camera aggiornato al motore di oggi: ciò che sta a pochi centimetri non viene più tagliato | `references/surfaces.md`, `references/cutscenes.md`, `references/nucleon/film.md` |
| **Una chiamata prima di cento righe**: maglia, cuscini, trecce, baffi, code che oscillano da sole nel motore, foglie, rocce, muri con le finestre. Il modellatore li fa da sé e ora la guida lo dice; mappe a misura di ogni pezzo con `--texels` | `references/nmodeller.md` |
| **Ciò che sta in piedi non cade**: peso, appoggio e di quanto si ribalterebbe, letti dal `.glb`. Trovato in un filmato: una cornice che pendeva in avanti con il sostegno capovolto, passata da ogni altro controllo. La passata «contatto» di una scena non si chiude senza. Riconosce anche un file esportato sdraiato | `scripts/stand_check.py`, `scripts/scene_passes.py`, `references/asset-contract.md` |
| **Corretto: una sedia senza due gambe non è «esportata sdraiata».** Il controllo dice sempre da che parte cade, di quanto e come rimediare; l'esportazione sdraiata è solo una domanda in fondo | `scripts/stand_check.py` |
| **Basta colori piatti**: la consegna di un modello nomina i pezzi con un solo colore, e la ricevuta li rimanda. In master-modeller lo stesso controllo ferma la consegna | `scripts/asset_contract.py`, `references/nmodeller.md` |
| **Interfaccia**: margine dentro le bande nere, titolo e protagonista, tre risoluzioni, opacità nelle `.rml`, Esc con una pausa propria. Le ultime due le trova il controllo | `ui-bridge.md`, `visual-identity.md`, `scripts/slop_check.py` |
| **Movimento e suono**: cambio di direzione in corsa, come si misura un suono in ritardo | `characters.md`, `audio-pipeline.md` |
| **Installer e cartelle**: `--help` non installa più, una parola sconosciuta ferma tutto; un `project.json` rovinato ferma, non passa per assente | `installer/`, `scripts/gds_paths.py` |
| **Un rinvio non è una scelta**: «ci penso», «vediamo», «dipende», «decidiamo dopo» da soli lasciano aperta la domanda; «dipende dalla luce» resta una risposta | `scripts/direction.py` |
| **Installer: il collegamento mancava** a chi installa con `--hosts claude` prima di aver mai aperto Claude Code, e il messaggio diceva «fatto». Trovato provando da una copia remota pulita | `installer/install.mjs`, `tests/test_installer.py` |
| **Scene filmate**: una finestra o una lampada che si spegne fra due fotogrammi resi sfuma dov'è, senza piegarsi; le macchioline sul pelo si contano prima della ripresa | `scripts/fill_frames.py`, `references/cutscenes.md` |
| **La skill parte quando serve**: 32 richieste, anche ingannevoli, giudicate da tre modelli appena aperti: 96 risposte giuste su 96, compresa la scelta fra questa skill e master-modeller. La descrizione nella radice, che nominava ancora Blender, ora è uguale a quella vera e un test le confronta | `scripts/activation_check.py`, `scripts/data/activation.json` |
| **File rovinati** spiegati invece di un crollo; copie installate confrontate per contenuto; il pannello non scrive più nella cartella della skill | `contact_check.py`, `verify_installed_skills.py`, `panel.py` |

**Compatibilità:** un progetto già approvato continua. Le consegne registrate con le impronte vecchie si rileggono dal loro file; se il file non c'è più, un `keep` sul colore chiede `--was` o `keep_unproven`. `status` può mostrare temi da approfondire che prima non nominava: è un avviso, non un blocco. **Tornare indietro:** `dec4252`.

## 2026-12-30: grafica e regia che si dimostrano

| Cosa | Dove |
|---|---|
| **Dodici tecniche di resa** (rumore, normali, rugosità, occlusione, HDRI, ombre morbide, riflessi planari, luce sotto la pelle, particelle, luce volumetrica, mosso, colore): quando servono, come si accendono davvero in Nucleon, come si riconosce un difetto, che limite hanno. Un indice e tre file, caricati solo da chi ne tocca una | `references/nucleon/render*.md` |
| **Prova A/B con il player**: progetto isolato, stessa camera, esposizione, orologio e seme, mappa delle differenze, tavola 01-12 e `Verifica_rendering_12.md`. Rifiuta una riga che manca, due immagini uguali, una differenza che a occhio non si vede, un percorso diverso da quello dichiarato, una prova sostituita. Vale anche per un altro gioco, su una copia | `scripts/render_check.py`, `scripts/render_scene.py` |
| **Regia**: ordine di lettura, una luce un lavoro, camera (muri, rientro, anticipo), un contatto un istante, replay con tre momenti, meno scosse e lampi | `references/staging.md` |
| **Bordi, pelo e pelle senza quadratini** in Nucleon: gli interruttori da accendere nell'editor, nel gioco e nel pacchetto finché il motore non li ha di serie | `references/nucleon/look.md` |
| **Fluidità con due soglie**: mediana e p95, con le condizioni della misura. Un numero che manca è un fallimento | `optimization.md`, `scripts/nc_gate.py`, `nc_bench.py`, `ncli.py --median-ms` |
| **Direzione dal primo comando**: chi crea le cartelle del progetto ottiene anche lo stato delle scelte, e il pannello lo mostra | `scripts/gds_paths.py`, `panel.py` |
| **Test** del contratto degli asset dal lato del gioco e della prova di resa, con i casi guasti da respingere | `scripts/tests/` |

**Compatibilità:** un `perf.json` vecchio con il solo p95 va misurato di nuovo; il resto continua come prima. **Tornare indietro:** le guide nuove sono facoltative nelle fasi (`engineOptional` in `config/phases.json`); togliendole da lì nessuno le carica.

## 2026-12-30: versione 5.1, meno da leggere e modelli tutti nativi

| Cosa | Dove |
|---|---|
| **Un foglio per lavoro.** `brief.py` compila contesto, riga del registro, contratto, fase e le sole parti di guida di quel motore. Il parent scrive una riga invece di copiare il contratto, il worker apre un file invece di cercarne otto | `scripts/brief.py`, `references/worker-contract.md`, `config/phases.json` |
| **-60% da leggere per lavoro** (Nucleon, guide e ruolo insieme): in media da 12.439 a circa 5.000 token; greybox 20.004 → 5.681, level-build 19.849 → 6.378, hero-asset 20.994 → 5.635, polish 22.887 → 5.773. Unity -40%. Un test fa fallire chi supera di nuovo il tetto | `tests/test_skill_structure.py`, `tests/test_brief.py` |
| **Causa principale:** gli specialisti riaprivano guide intere che la fase aveva già dato, e i lavori Nucleon caricavano anche le istruzioni di Unity. Ora le righe di un solo motore stanno fra `<!-- engine: … -->` | `agents/gd-*.md`, `references/phases/*.md` |
| **Modelli solo con NucleonModeller**, anche edifici ed esempio web: nessuna domanda sul programma, nessun ripiego. Ciò che il programma non fa si dichiara. Le guide Blender restano per finire i progetti vecchi | `nmodeller.md`, `native-buildings.md`, `blender-old.md`, `templates/web/models` |
| **Contratto con master-modeller**: richiesta, consegna e ricevuta con impronte, scheletro, clip, eventi, pelo e gap | `scripts/asset_contract.py` |
| **Modelli di libreria** resi a misura (metri veri, base a terra, niente luci o camere, scheletro e clip intatti) senza altri programmi | `scripts/library_model.py` |
| **Corretto:** polvere e suono dei passi andavano a timer, il fermo-colpo rallentava tutto il gioco. Ora un evento solo per tutte le risposte e un solo padrone del tempo | `game-feel.md`, `vfx.md`, `audio-pipeline.md` |
| **Corretto:** la mappa dei comandi Nucleon è `Settings/Input.lua` | guide e modelli Nucleon |

**Compatibilità:** i progetti vecchi continuano; un `GAME_TASKS.md` con sigle proprie aggiunge `phase:<fase>` in Note. Un progetto registrato con `modelBackend: blender` ora costruisce i modelli nuovi con NucleonModeller e tiene quelli già fatti. **Tornare indietro:** versione 5.0.0 (`4fe73ff`).

## 2026-12-30: il designer è l'utente (intervista guidata e scelte che bloccano davvero)

| Cosa | Dove |
|---|---|
| **Intervista guidata, predefinita in ogni progetto nuovo.** Più turni di 2-3 domande collegate con lo strumento di domande del client, ricerca sui giochi affini, proposte con costo e rischio, fino a un brief completo che l'utente approva. Prima le domande arrivavano in blocco e la skill poteva produrre senza un sì | `references/gdd-interview.md` riscritta, `creative.md`, `SKILL.md`, `command/game.md`, `command/resumegame.md` |
| **Delega solo esplicita**: parziale («fai tu per il pelo») o completa. Negazioni, citazioni e silenzio vengono respinti | `scripts/direction.py`, `.gds/direction.json` |
| **Il pianificatore aspetta il designer**: con una scelta aperta o il brief non approvato, `tasks.py ready` non offre i task che ne dipendono e `start` / `done` li rifiutano, con ogni client, con i worker, in serie e alla ripresa. `tasks.py held` dice cosa si aspetta. Un task dichiara le sue scelte con `needs:TEMA` in Note | `scripts/tasks.py`, `templates/GAME_TASKS.md` |
| **Corretto (GD-01):** con il registro in `.gds/` la guardia scriveva impronta e diario in `.gds/.gds/`, dove nessuno li leggeva: uno Stato cambiato a mano risultava regolare e il riassunto di sessione restava vuoto. I file finiti fuori posto vengono riportati al primo comando | `scripts/tasks.py`, `tests/test_direction.py` |

**Compatibilità:** un progetto senza `.gds/direction.json` continua come prima, tranne quando il suo `GDD.md` dice ancora `status: draft`. **Tornare indietro:** togliere `.gds/direction.json` dal progetto riporta il comportamento precedente.

## 2026-12-22: versione 5, dall'idea al gioco completo

| Cosa | Dove |
|---|---|
| **Le cartelle scelte dal proprietario valgono ovunque.** Causa del difetto: solo `gds_paths.py` le conosceva; gli script PowerShell, gli strumenti Unity, quelli Nucleon per terreni, materiali e importazione, e molte guide scrivevano in posti fissi. Ora c'è una sola fonte, una cartella per ogni tipo di file, un controllo (`snapshot`, `check`) dopo ogni gruppo di lavori. Nessuna cartella `Game` creata; i progetti vecchi tengono la loro | `gds_paths.py`, `gds-folders.ps1`, `GDS_Common.cs`, `nc_world.py`, `nc_mat.py`, `ncli.py import`, `gds_ue.py`, `test_folders_everywhere.py` |
| **Tre idee, due prototipi da giocare**, poi si sceglie. Intervista lunga sulla creatività, tecnica già compilata da confermare | `creative.md`, `prototype.md`, `gdd-interview.md` |
| **Identità visiva**: tre direzioni nate dal mondo del gioco, un foglio di sei regole che tutti seguono; la domanda "quale gioco è questo?" nella revisione | `visual-identity.md`, `phases/visual-identity.md`, `art-direction.md` |
| **Kit di oggetti originali** con NModeller o Blender: piano, coppia d'oro, gruppi, foto di famiglia. Kit gratuito e misto restano una scelta | `original-kit.md`, `phases/kit-build.md`, `gd-kit-modeller.md` |
| **Interfaccia nata dal gioco**: varianti sopra una foto vera, diverse per struttura | `ui-bridge.md` riscritta, `phases/ui.md`, `gd-game-ui.md` |
| **Miglioramento fino a 8 passaggi**, uno alla volta, con previsione e controllo di chi non sa cosa è cambiato | `polish-loop.md`, `phases/polish.md` |
| **Gioco completo** dopo il sì al primo pezzo | `full-game.md`, `phases/full-game.md` |
| **Prove nuove**: tre bot, mai incastrato, sempre visibile, secondi prima di vedere la regola; ricerca dei segni di lavoro generico | `playtest.md`, `gates.md` 30-36, `slop_check.py` |
| **Pannello rifatto**: viaggio illustrato, storyboard, prima e dopo, domande con immagini | `panel.py`, `templates/panel`, `showcase.py` |
| **Struttura**: orchestratore corto, un file per ogni tipo di lavoro (`references/phases/`), `juice.md` sostituita da `game-feel.md`, numeri delle domande tolti, resti di giochi vecchi tolti | `SKILL.md`, `workers.md`, `pipeline.md`, `phases.json` |
| Unreal e Godot dichiarati **sperimentali**; Web tra i motori curati | `engines.md`, `defaults.json` |
| Prova guidata per il proprietario | `docs/PROVA-V5.md` |

## 2026-12-11: foglio dei riferimenti dei modelli e accettazione degli asset importanti (lezioni di modellazione di oggi)

| Cosa | Dove |
|---|---|
| **Foglio dei riferimenti**: alla lista dei modelli la skill scrive **un file con ogni modello, nome e riferimento** (file, immagine, link o altro), `.gds/art/ASSET_REFS.html` (una scheda per asset: miniature dei file locali con percorso relativo, link, fonte e licenza, stato a colori, decisione) e `ASSET_REFS.md` (tabella), da `.gds/art/asset_refs.json`. Comandi: `init` (dalla tabella `## Assets` del GDD, senza cancellare risposte e riferimenti), `ref`, `set`, `render`, `check` (exit 1 se un modello che costruiamo noi, su qualunque rotta, è `missing` con decisione `pending`, o se manca un file; kit e CC0 sono il proprio riferimento e restano fuori; domanda e contatore della pagina contano gli stessi modelli), `ask` (la domanda unica con tutti i mancanti; il proprietario può rispondere per asset), `gate` (`.gds/gates/<NN>-asset-refs.md`). **`director`**: scrive, mostra, chiede una volta e aspetta. **`autonomous`**: scrive agli atti, i mancanti diventano `freehand` + `decide-yourself`, non aspetta mai. Ordine di ricerca: immagini del proprietario, ricerca propria con licenza, vista trovata ricalcata (parziale = solo caratteristiche), altrimenti si chiede o mano libera; le viste AI danno dettagli, mai proporzioni; nessuna foto nel repository | `scripts/asset_refs.py`, `references/asset-refs.md`, `references/workflow-modes.md`, `art-direction.md`, `art-pipeline.md`, `task-decomposition.md`, `gates.md`, `SKILL.md`, `config/phases.json` |
| **Budget di contesto** (`context_budget.py`, token): parent 29.706 (era 29.449), `task-decomposition` 16.346 (era 15.209), `hero-asset` 13.308 (era 12.731); il test strutturale resta verde | `config/phases.json` |
| **Nessuna parte fluttuante**: `contact_check.py model.glb` deve stampare `ok` (copia vendorizzata di master-modeller, da tenere allineata; numpy e scipy). Un volante a 8 cm dalla colonna passava ogni controllo di sagoma nel banco di prova | `scripts/contact_check.py`, `scripts/tests/test_contact_check.py` |
| **Accettazione degli asset importanti** (hero, veicoli, edifici, armi, personaggi; entrambe le rotte, Blender e NModeller): sagoma contro un riferimento vero con IoU ≥ 0,85 (`nmodeller compare --ref-mask`, o `sil_iou.py --pair`); ruote e misure dei pezzi da misure note, mai adattate a una foto sovrapposta; **il tempo è per la qualità**: a gate verdi un critico dei dettagli nuovo legge tutte le viste (anche dall'alto) e i primi piani, si correggono critici e maggiori fino a 8/10 o a fine tempo, fermarsi prima è FAIL; livello del modello per harness senza nomi fissi (forti per modelli, progetti, disegni; il più piccolo solo per i passi meccanici) | `references/asset-contract.md` ("Accettazione"), `review.md` ("Critico dei dettagli"), `gates.md` (6), `nmodeller.md`, `hero-procedural.md`, `workers.md`, `specialists.md` |

## 2026-12-11: idee e metodo di mango-gamedev (MIT): revisore cieco, asset strutturati, gameplay first, modalità regista, motore Web

| Cosa | Dove |
|---|---|
| **Quattro scelte a ogni progetto** (decisione del proprietario, consigliata per prima): **Q0c modalità** `autonomous` \| `director` (il proprietario approva ogni passo visibile; il parallelo continua su ciò che non aspetta), **Q0d gameplay first** `yes` \| `no`, **Q19c modellazione** `structured` \| `classic`, **Q19d varianti 2D** `reviewer` \| `owner` (sempre `owner` con `director`). Registrate in `GDD.md`, `DECISIONI.md` (la Q19c con la riga esatta `route: structured` / `route: classic`, che master-modeller legge) e `gds_paths.py workflow`; un progetto vecchio resta autonomous / no / classic / reviewer | `references/gdd-interview.md`, `command/game.md`, `command/resumegame.md`, `references/gdd-template.md`, `scripts/gds_paths.py` (`workflow`, `fun-gate`) |
| **Gameplay first e fun gate**: primo tratto con forme grezze, nessun modello avanzato nel gioco prima del gate, arte preparata in parallelo ma `staged`; **a OGNI fun gate si chiede** se lo gioca il proprietario o lo prova la skill (playtest, run simulate, focus group); registrazione con `gds_paths.py fun-gate`, righe `FUN-<tratto>`; il revisore controlla che nulla sia entrato prima | `references/workflow-modes.md` (PHASE fun-gate), `references/task-decomposition.md`, `scripts/gds_paths.py` |
| **Modalità regista**: righe `OWNER` con `owner:ask` per ogni approvazione (varianti, forma grezza, look, movimento, UI, fun gate), mai lanciate come worker: le chiude il parent dopo la risposta in `DECISIONI.md`; `tasks.py ready --json` le segna (`owner`) | `references/workflow-modes.md`, `scripts/tasks.py` |
| **Asset importanti strutturati** (hero, veicoli, edifici, armi, personaggi): lavoro e calcolo, progetto come dati in Python con test ed etichette di origine (formato e controllo di master-modeller, **richiamati non duplicati**), riferimento reale, **disegni 2D quotati da script**, **varianti** del nuovo `gd-concept-designer` scelte da un revisore cieco o dal proprietario, forma grezza accanto al vicino, 3D da script in sola lettura (Blender o NModeller), **pagina dell'asset generata dal progetto**, controllo del GLB contro il progetto | `references/structured-assets.md` (PHASE asset-design, asset-variants, variant-pick), `agents/gd-concept-designer.md`, `scripts/design_draw.py`, `design_page.py`, `glb_extents.py` |
| **Revisore cieco** `gd-reviewer` (sola lettura, senza le conclusioni dell'autore) a ogni checkpoint prima di art-review / playtest / slice e a fine `iterate-gate`; anche scelta cieca delle varianti | `agents/gd-reviewer.md`, `references/review.md`, `references/task-decomposition.md` (6b), `config/phases.json` |
| **Un numero, un posto**; **parlare col proprietario** (domandare, mostrare, ascoltare, registro con stati); **pagina del movimento** di una scena prima del livello | `references/single-source.md`, `owner-communication.md`, `scene-movement.md` |
| **Gioco giocabile da fuori** (stato come testo, orologio comandato, segnale di pronto, interruttori), **«quando qualcosa non sembra giusto»: confronto con la realtà in numeri**, **carta onesta** alla consegna | `references/playtest.md`, `SKILL.md` |
| **Soglia di regressione dal rumore** (2 corse prima + 2 dopo, mediana, p99, frame più lungo solo per gli scatti, posto misurato da un lato solo non giudicato) al posto del solo 5 % | `references/optimization.md`, `agents/gd-qa-performance.md` |
| **Motore Web** (Babylon.js + Rust/WebAssembly) accanto a Nucleon, Unity, Unreal e Godot: guida, scheletro che compila (`templates/web`: regole in Rust con test, pagina Vite, ponte a una chiamata per frame, **livelli di qualità misurati dalla pagina sul dispositivo e scelti da lì**, strumento Playwright con `--device phone` e `--cpu-throttle`), `scripts/web_gate.py` per la riga `lint:`; colonna `web` negli adapter e nella riga di ottimizzazione | `references/web-loop.md`, `references/engines.md`, `templates/web/**`, `scripts/web_gate.py`, `scripts/gds_paths.py`, `config/phases.json`, `config/defaults.json` |
| **Trappole di Unreal** da un progetto vero (senza finestra, Python nell'editor, lock della scheda, copie di lavoro, soglia dei frame con lo stesso tetto) | `references/unreal-loop.md` |
| **Fonti oltre il CC0, con le avvertenze di licenza** (MPFB, Mixamo, GarmentCode e il suo simulatore solo ricerca, Newton, 100STYLE, Sonniss, Freesound NC, ...) | `references/cc0-sources.md` §7 |
| Salvataggi come dati con versione e funzione di migrazione (baseline §8); igiene delle ondate (workers.md 5b); stati di una proposta nel registro delle decisioni | `references/quality-baseline.md`, `workers.md`, `context-management.md`, `templates/DECISIONI.md` |
| **Controllo dei riferimenti** del testo della skill (link, agenti, fasi, reference orfane) e test dei nuovi strumenti | `scripts/check_refs.py`, `scripts/tests/test_skill_structure.py`, `test_gds_paths.py`, `test_tasks.py`, `test_glb_extents.py`, `test_web_gate.py` |
| **Provenienza**: tabella di fonti, commit, licenza, cosa è stato preso | `game-developer/PROVENANCE.md` |

**Budget di contesto** (`context_budget.py`, token): `iterate-gate` 19.223 (era 19.225), `gdd` 17.406 (era 16.538), `playtest` 16.275 (era 15.187), parent 29.449 (era 27.576: engines.md ha la colonna web, workers.md il 5b e la fase review); le nuove fasi (`asset-design`, `asset-variants`, `variant-pick`, `fun-gate`, `review`) leggono solo i loro file. I dettagli stanno in reference nuovi, non nei file sempre caricati.

## 2026-12-09: backend 3D a scelta del proprietario (Blender, NModeller o automatico per asset) e master-modeller nei casi importanti

| Cosa | Dove |
|---|---|
| **Q19b, chi modella gli asset 3D**: Blender (script procedurali headless, come prima) \| NModeller (CLI `nmodeller`, sessioni `.forma`, export nativo Nucleon `.ncactor/.ncinterior/.ncmat` e `--profile nucleon`, `check-glb`) \| automatico per asset (consigliato). Si chiede dopo la Q19 solo con `agent-full`/`hybrid`; risposta definitiva in `GDD.md` (`modelBackend`, `models:`), `DECISIONI.md` e `.gds/project.json` (`gds_paths.py backend PROJECT [--set ...]`, `ask: true` se manca; un vecchio progetto vale `blender`); a `/resumegame` si richiede solo se manca | `references/gdd-interview.md`, `references/gdd-template.md`, `references/tool-stack.md`, `scripts/gds_paths.py` (+ test), `command/game.md`, `command/resumegame.md` |
| **Instradamento per tipo di asset** dalla matrice delle capacità di master-modeller (2026-12-08) e dalle skill `nmodeller` e `master-modeller`: hero rigidi, kit, personaggi (blobs → sculpt → vestiti → rig → LOD/collisioni) a NModeller; **Blender resta migliore** dove NModeller non ha la funzione (capelli a strisce, stoffa simulata, IK, vincoli, shape keys, modificatori non distruttivi, import GLB multi-oggetto, render cinematici); il probe (`nmodeller op NOME`, `env_probe.py --nmodeller auto`) vince sulla tabella | `references/nmodeller.md` (nuovo) |
| **master-modeller obbligatoria** per hero, personaggi su misura, riferimento da riprodurre, stile d'arte scelto (low poly incluso) e kit modulari quando è installata; il backend non si richiede due volte; con NModeller senza Blender il suo ledger resta INCOMPLETO e il gate lo dice | `references/nmodeller.md`, `references/workers.md` (hero-asset, characters, building-gen), `agents/gd-character-artist.md` |
| **Contratto del worker e gate per il percorso NModeller**: solo `.forma`/sessioni rieseguibili da zero (mai modellazione a mano), ripiego `bridge run` dichiarato in `fallbacks:`; prove = render + GLB + `check-glb --profile nucleon` + rapporto del contatore (`job end`); "Ho usato NModeller" senza `.forma` + render + GLB + `check-glb` = FAIL. Con Blender scelto restano valide tutte le regole di prima | `references/gates.md` (voci 6 e 8, esempio di gate), `SKILL.md`, `references/hero-procedural.md`, `references/art-pipeline.md` (riga 2c), `references/characters.md`, `references/blender-mcp.md`, `references/pipeline.md`, `references/specialists.md` |
| **Budget di contesto**: `nmodeller.md` si legge solo se `modelBackend` è `nmodeller` o `auto` (`backendOptional` in `config/phases.json`, mostrato da `context_budget.py --reads`, controllato da `--check`); +1.042 token al parent, +900 alla fase gdd | `config/phases.json`, `scripts/context_budget.py` |

## 2026-11-30: Nucleon motore di default, specialisti di gioco, editor per livello, inbox dei bug del motore, gate col profiler, `.gds/` e cartella dei contenuti

| Cosa | Dove |
|---|---|
| **Nucleon è il motore di default**: la Q0 lo propone per primo (decisione del proprietario); Unity, Unreal e Godot restano e ricevono gli stessi task, gate, pannello, specialisti e ciclo di ottimizzazione. Tabelle di engines.md con la colonna Nucleon per prima | `SKILL.md`, `references/engines.md`, `references/gdd-interview.md`, `references/gdd-template.md`, `command/game.md` |
| **Q0b obbligatoria, cartella dei contenuti**: (a) le cartelle del progetto (nessuna `Game`: se la cartella principale è già organizzata la skill si adatta, se è vuota mette lì il layout standard), (b) una cartella `Game` (`Content/Game`, `Assets/Game`, ...), (c) "tieni `_Game`" se esiste. Risposta e layout risolto in `.gds/project.json` (`contentRoot`, `layout`); chiesta a ogni `/game`, a `/resumegame` solo se manca. Nucleon: `Content/Scripts` e `UI/` restano dove l'engine li cerca | `scripts/gds_paths.py` (`content`, `dir`), `references/project-attach.md`, C# GDS (`GDS.Common.GameRoot`), script PowerShell, `nc_mat.py`, `gds_ue.py`, `ui-transpiler.mjs` |
| **File di lavoro in `.gds/`** (gate, lint, progress, test, perf, design review, screenshot, catture, art, ui, panel, `GAME_TASKS.md`, `GAME_CONTEXT.md`, `ASSET-LEDGER.md`); `GDD.md`, `DECISIONI.md`, `launch/` restano alla radice. Progetti vecchi: letti dove sono, file nuovi solo in `.gds/`, `gds_paths.py migrate [--apply]` (mai sovrascrive né cancella). `.gitignore`: `.gds/` tenuta, ignorati catture, cc0, backup, panel, `.ncprof`. Contratto con il launch: **gdl-v5** | `scripts/gds_paths.py`, `panel.py`, `tasks.py`, `tasks_guard.py`, `gate_link.py`, `ncli.py`, `nc_world.py`, `nc_mat.py`, `screenshot-index.ps1`, template Lua, tutti i reference |
| **Specialisti di gioco** `agents/gd-*.md` (level designer, gameplay/Lua, UI di gioco NUI, audio, personaggi con il metodo di `nc-character-artist`, lookdev/luci, QA/performance): ruolo, prima di iniziare, come lavora, contratto (input, output, file di gate), consegne; installati nel progetto da `install_agents.py` a `/game` e `/resumegame` (un file modificato dal proprietario non si sovrascrive). Il parent li assegna con `agent:` nella Note e `tasks.py ready --json` | `agents/`, `scripts/install_agents.py`, `references/specialists.md`, `config/phases.json` (`agent` per fase), `scripts/context_budget.py` |
| **Editor in parallelo (Nucleon)**: un editor headless per livello o sottolivello (suo `--pref-dir`, desktop nascosto), lock per livello (`--lock-level`, `Saved/ncli-locks/`), al massimo `ncli lock max-parallel` editor (CPU, RAM, VRAM: scala con la macchina, 1 oggi sul PC del proprietario), merge tramite i file di livello (il persistente elenca i sottolivelli), fase nuova **world-assembly**, misure da sole; `hwdetect.py --editors` con le stesse stime | `references/nucleon/core.md` §11, `references/workers.md`, `references/level-builder.md`, `scripts/hwdetect.py`, `scripts/tasks.py` (`ed`, `agent`, `level`), `docs/NOTES-for-ncli.md` |
| **Bug del motore nella inbox**: un file markdown per bug in `D:\NucleonTests\engine-inbox\` (gioco, data, build, passi, log, screenshot, severità S0-S3, firma per i duplicati), letto dalla sessione del motore; nel gate solo il percorso (`engine_issues:`) | `scripts/engine_inbox.py` (anche usato da `ncli engine-issue`), `references/nucleon/core.md` §12, `references/gates.md` 25c |
| **Gate del profiler**: ogni gate Nucleon con scena giocabile registra un `.ncprof` (`ncli perf-gate`) letto con `profile_read`, `perf_check`, `stats_get`: FPS medi, ms medi/p95/p99, main/render/GPU, colpevole principale, risoluzione nativa senza upscaler, vsync spento; record `.gds/perf/<gate>.perf.json` uguale per ogni motore; il pannello mostra FPS, p95, p99 e colpevole | `references/nucleon/perf.md`, `references/optimization.md`, `references/gates.md` 25b, `references/playtest.md`, `scripts/panel.py`, `templates/panel/index.html` |
| **Funzioni nuove di Nucleon con una strada nella skill**: componente Procedural World (`worldgen`), terraform di caverne e tunnel (anche da mesh), componenti di occlusione e Room Shapes, sottolivelli (`levels`), Play-Edit (`play_world`), render layers, render profile, Feature Toggles, Performance Advisor, salvataggi async (`save.saveAsync`), level preload, template di progetto (anche 2D), packaging con il job `build`, Character Lab | `references/world-gen.md`, `environments.md`, `level-builder.md`, `characters.md`, `nucleon/*.md` |
| **Riferimento dei tool generato**: niente più conteggi scritti a mano ("52 tool"); i reference puntano a `references/nucleon/tools.generated.md` (`ncli sync`) e a `ncli tool NAME` come via generale | `SKILL.md`, `references/nucleon/bridge.md`, `bridge-extra.md`, `status.md`, `nucleon-loop.md` |
| **Coordinate ricontrollate** nel sorgente di oggi (`adad1a6e3`): tool, spec e natives Z su; file, `run_lua`, `nc.*` Y su (`coords.lua`); `editor_state` non dice l'asse | `references/nucleon/core.md` §3 |
| **Note del motore aggiornate**: stato di ogni bug nel sorgente di oggi (risolti D1, D2 default, D3, D4, B2, B3, M2; aperti A2, A5, A6, B1, B5, C1, C2; da eseguire A1, E1) | `docs/NUCLEON-ENGINE-NOTES.md` |
| Iterate-gate legge solo le sezioni del contratto di lancio che servono (budget sotto 20k token); `perf.md` opzionale lì | `config/phases.json` |
| Test: `gds_paths` (lettura nuova e vecchia, migrazione, progetto vuoto con layout standard, progetto organizzato con layout adottato, `_Game`), inbox e installazione degli agenti, cap degli editor, pannello su `.gds/` e sul JSON di `perf-gate` | `scripts/tests/test_gds_paths.py`, `test_engine_inbox.py`, `test_hwdetect.py`, `test_panel.py`, `test_tasks.py` |

## 2026-11-07 (2): guardia sullo Stato dei task con qualsiasi AI, riassunto di sessione, pannello che chiede e decide

| Cosa | Dove |
|---|---|
| **Guardia sullo Stato di `GAME_TASKS.md`**: ogni scrittura di `tasks.py` lascia un riferimento (`.gds/tasks-stamp.json`) e una riga nel diario (`.gds/tasks-journal.jsonl`: ora, task, da → a, comando). Uno Stato cambiato in altro modo (a mano, da un worker, da un'altra AI) resta segnalato finché non si ripristina o si conferma: `tasks.py verify [--json]` (exit 2), avviso a ogni altro comando di `tasks.py`, `tasks.py adopt` per confermarlo. `manual_changes(project)` è la funzione letta dal pannello (veloce: file invariato = nessuna lettura) | `scripts/tasks.py` |
| **Hook git pre-commit** `tasks.py install-guard`: ferma il commit se lo Stato è stato cambiato a mano, funziona con qualsiasi AI; un pre-commit che c'era già viene conservato come `pre-commit.gds-chained` e gira per primo; rilanciarlo aggiorna senza perdere niente | `scripts/tasks.py`, `references/workers.md` (fine della task-decomposition) |
| **Hook di Claude Code dopo Edit / Write / MultiEdit** (`scripts/tasks_guard.py`): se l'agente ha toccato lo Stato in `GAME_TASKS.md` glielo dice subito con il comando giusto (exit 2); non rompe mai l'host (input strano = silenzio). Messo e tolto dall'installer in `~/.claude/settings.json` senza toccare gli altri hook (copia `.gds-bak` la prima volta); `doctor` lo controlla. Le altre AI hanno l'hook git e le regole | `scripts/tasks_guard.py`, `installer/hooks.mjs` |
| **Regole**: "lo Stato lo cambia solo tasks.py" nelle regole di SKILL.md, nel contratto dei worker (DO NOT sempre presente), `tasks.py verify` a ogni chiusura dello scheduler, in `/game` e `/resumegame`; frasi registrate in `config/rules.json` | `SKILL.md`, `references/workers.md`, `references/task-decomposition.md`, `command/game.md`, `command/resumegame.md`, `templates/GAME_TASKS.md` |
| **Riassunto di sessione** `tasks.py summary [--since ISO]`: scrive `docs/progress/SESSION-AAAA-MM-GG-HHMM.md` in italiano semplice (in breve, fatto, in corso, bloccati con motivo, prossimi pronti, "Cosa serve da te"), dall'ultimo riassunto in poi. Il parent lo scrive a ogni checkpoint, prima di un resoconto lungo e quando si ferma; `/resumegame` legge per primo il più recente. Nessun hook Stop: scatterebbe a ogni turno | `scripts/tasks.py`, `references/context-management.md`, `command/resumegame.md` |
| **Pannello, "Waiting for you"**: in un solo posto tutto quello che aspetta il proprietario (domande del registro, domande messe con `panel.py --ask` mentre il parent continua, proposte del focus group senza ok, proposte della revisione GDD), con risposta a bottoni o testo; nuovi comandi `ask_answer`, `approve`, `gdd_decide`, `rerun`, validati sullo stato vivo (una proposta sopra il livello scelto non si accetta) | `scripts/panel.py`, `templates/panel/index.html`, `references/panel.md` |
| **Pannello, "Run again"** su task bloccati e gate FAIL non superati, con una nota per il worker (`tasks.py reopen` + nuovo worker) | idem |
| **Pannello, tab Launch**: verdetto (colore, provvisorio), righe 🤖 / 👤 aperte, proposte da decidere con un clic | idem |
| **Pannello, "Time left" [STIMA]** dalla Durata dei task finiti (mediana per traccia, diviso GDD `parallel`) e **Timeline** dei worker delle ultime 24 h dal diario di `tasks.py`; il server manda solo minuti, così l'ETag resta stabile | idem |
| **Pannello dal telefono** `--lan`: rete di casa, link con chiave segreta (poi cookie HttpOnly), 403 senza; spento di default | idem |
| **Media "Before / after"**: la prima e l'ultima versione di ogni immagine con lo stesso nome, affiancate; avviso in "Needs a look" per gli Stato cambiati a mano | idem |
| Test: stima, timeline (diario e registro), `--ask` e drain, proposte e livello, rerun, LAN | `scripts/tests/test_panel.py` |
| Test: riferimento e diario, modifica a mano segnalata finché non adottata, hook git con catena, fuori da git, hook di Claude da stdin (anche input rotto), unione delle impostazioni dell'installer, file di riassunto | `scripts/tests/test_tasks.py` |

## 2026-11-07: avanzamento sempre visibile (pannello automatico, spunte), revisione dell'idea dopo il lock

| Cosa | Dove |
|---|---|
| **Registro dei task aggiornato da uno script**: `tasks.py ready / start / done / block / reopen / sync / todo` è l'unico modo di cambiare lo stato in `GAME_TASKS.md`. Tocca solo `Stato`, `Inizio`, `Durata`, `Note` delle righe nominate e riscrive "Stato Globale" (totale, fatti, %, in corso, bloccati, tempo totale); scrittura atomica con riprova se il pannello tiene il file, CRLF conservato, `|` dentro il codice non spezza le colonne, ID `TASK-021` / `021` / `21`, `Dipende: tutti`. Avvisa se l'evidenza citata non c'è su disco. Stampa una riga di avanzamento (`✓ TASK-021 fatto (12 min) · 23/68 (34%) · in corso 3 · pronti: …`) | `scripts/tasks.py`, `scripts/tests/test_tasks.py` |
| **Spunte nella lista dei task del client**: `tasks.py todo --json` (in corso, pronti, ultimi 10 fatti + riga riassuntiva) da rispecchiare in `TodoWrite` / `TaskUpdate` dopo ogni `start` / `done` / `block`; prima di `GAME_TASKS.md` la lista ha i passi del parent (doctor, Q0, blocchi A-E, lock, revisione idea, project, task-decomposition) | `SKILL.md` "Avanzamento visibile", `command/game.md`, `command/resumegame.md`, `references/workers.md`, `references/task-decomposition.md`, `templates/GAME_TASKS.md` |
| **Pannello automatico**: `panel.py --ensure [--open]` avvia il server in background (staccato dalla shell, senza finestra su Windows) solo se quello di questo progetto non risponde, scrive `.gds/panel.json` e `.gds/panel.log`, apre il browser solo quando parte, tocca l'heartbeat; `--stop`. Un record si considera vivo solo se la sua porta risponde con l'id del progetto (`X-Panel-Project` su `/api/sig`). Il parent lo chiama da solo a `/game`, `/resumegame` e dopo il project | `scripts/panel.py`, `references/panel.md`, `command/panel.md`, `test_panel.py` |
| **Pagina più reattiva**: firma ogni 15 s (60 s dopo un controllo senza novità), prima 60/120 s | `templates/panel/index.html` |
| **Revisione dell'idea e del GDD** al posto del controllo di mercato rapido: offerta una volta dopo il lock; `game-launch-strategist` chiede quanto il proprietario è disposto a cambiare e propone fino a versioni alternative del concept; il parent applica le accettate (`gdd_review.py pending`) con recap e nuovo lock. Il pannello mostra il passo "Idea and GDD review" e il pulsante "Review idea and GDD" | `references/launch-link.md` §10 (contratto **gdl-v4**), `references/gdd-interview.md`, `SKILL.md`, `panel.py`, template |

## 2026-10-31: pannello, tema scuro, tabelle utili, "Gioco finale", aggiornamento automatico leggero

| Cosa | Dove |
|---|---|
| **Tema chiaro/scuro/automatico** (segue `prefers-color-scheme`), pulsante nella barra laterale, scelta in `localStorage`, applicato nell'`<head>` prima del CSS (nessun lampo); colori a variabili CSS, tutte le coppie testo/fondo AA (minimo 5,6:1) in entrambi i temi | `templates/panel/index.html` |
| **Overview**: riquadri con contatori (task fatti con barra, in corso, bloccati, aspettano te, gate PASS/PARTIAL/FAIL, file cambiati in 24 h, ultimo commit letto da `.git/logs/HEAD` senza eseguire git, file guardati cambiati dopo il commit); "In corso adesso" in cima con l'eta' del file di progress; "Da guardare" (gate FAIL, task `[!]`, ultimo lint di ogni scena con issues > 0); "Oggi" (task chiusi, gate, immagini per prefisso, commit, ordinati per ora); avanzamento per track; ultime decisioni con data e fonte | `scripts/panel.py`, template |
| **Icone di stato** colore + forma + parola: fatto ✓ verde, in corso ◐ arancio, da fare ○ rosso, bloccato ⚠ viola, costruito ◆ blu | template |
| **Todo**: tabella di tutti i task (filtro stato/track, ricerca, ordinamento, intestazione fissa, raggruppamento per track con fatti/totale); tabella gate (esito, data nel file, file cambiato, rischi da `risks:`) con filtro e ricerca; tabella decisioni. `DECISIONI.md` in forma di tabella ora e' letto (prima solo righe `- `: sul progetto vero risultavano 0 decisioni) | `panel.py`, template |
| **Nuova sezione "Final game"**: GDD.md (sezioni e campi, stato locked), decisioni successive al lock con badge "decision DATA", riga GDD segnata "superseded" solo quando la decisione ha la stessa etichetta, le altre raggruppate per etichetta comune; `docs/design/*.md` (titolo + prima riga), GAME_CONTEXT.md, task aperti; indice laterale. Solo estratti dei file, con link alla fonte | `panel.py` (`final_game`, `md_outline`), template |
| **Gate FAIL superati**: un gate FAIL non compare piu' in "Needs a look" ne' nel contatore FAIL se esiste un gate PASS piu' recente con la stessa chiave (nome file senza `.md`, minuscolo, senza data, senza lettera dopo un numero, senza suffissi finali `-b`, `-2`..`-9`, `-v2`, `-redo`, `-fix`...; oppure dichiarato con `supersedes:` / `supera:`). "Piu' recente" = `date:` scritta nel gate, altrimenti giorno del file, a parita' mtime. Resta nella tabella gate con il badge "FAIL, superseded by NOME" e un chip di filtro; i superati hanno un contatore a parte. Testo della pagina in inglese. Regola in `references/panel.md` | `panel.py` (`gate_base`, `gate_when`, `mark_superseded`), template, `test_panel.py` |
| **Media**: vista Galleria a pagine da 60, filtro per prefisso, visore a schermo intero (frecce, Esc); immagini in cache del browser con `?v=` data file | template, `panel.py` |
| **Aggiornamento automatico adattivo**: `GET /api/sig` (hash di data/dimensione dei file, nessun file aperto) ogni 60 s, 120 s dopo un controllo senza novita', di nuovo 60 s a una modifica; lo stato completo solo se la firma cambia (ETag/304). Pausa, "Check now", "Updated HH:MM:SS"; filtri, scroll e tema restano | `panel.py`, template |
| **Notifiche del browser** su richiesta (pulsante): solo task diventato fatto o gate diventato FAIL rispetto allo stato visto prima nella scheda | template |
| `GET /file?p=` sola lettura, `text/plain` in sandbox, lista chiusa (GDD, DECISIONI, GAME_CONTEXT, GAME_TASKS, `.md` in `docs/gates|progress|design`, `.json` in `docs/lint`) per i link alle fonti | `panel.py` |
| **Prestazioni**: stato completo su BLIND-KOUR (174 task, 177 gate, 210 note, 1150 immagini) da 1,2 s a 0,2 s: un solo `scandir` per le immagini (realpath solo per i link), abbinamento task/nomi file per token invece di una regex per id, letture in cache per data/dimensione; firma 0,02 s | `panel.py` |

Provato: `scripts/tests/test_panel.py` 31 test (15 nuovi: tabelle con fixture, lint piu' recente per scena, git finto, "oggi", superseded, firma, lista chiusa di `/file`, ETag, nessuna rotta nuova che scrive, testo HTML passato grezzo nel JSON, tema senza lampo, un solo `innerHTML`, polling mai sotto 60 s); tutti gli altri test della cartella verdi. Schermate sul progetto vero in sola lettura su :8771: `docs/panel-light.png`, `docs/panel-dark.png`, `docs/panel/*.png`. Non provato: le notifiche (Playwright non concede il permesso), il layout telefono con le nuove tabelle, un parent vero in ascolto.

## 2026-10-30 (notte): pannello locale del gioco

| Cosa | Dove |
|---|---|
| **Pannello web del proprietario** su 127.0.0.1 (Overview, Todo, Media, Performance, Launch; barra laterale classica e layout telefono), solo libreria standard, per qualsiasi gioco e motore. Ogni valore e' letto dal progetto a ogni richiesta; una sezione senza dati lo dice; cio' che e' dedotto (in corso da `docs/progress`, tipo e task delle immagini) e' etichettato; le date dei file non sono mai presentate come fine di un task | `scripts/panel.py`, `templates/panel/index.html`, `command/panel.md` |
| **Pulsanti solo con Claude in ascolto**: heartbeat `.gds/panel-listening` (scade dopo 2 minuti), richieste in coda in `.gds/panel-commands.jsonl`, che il parent legge con `--drain`. Il server non esegue mai nulla; controlli su Host, token, percorsi e tipi di file | `scripts/panel.py`, `references/panel.md` |

Provato: `scripts/tests/test_panel.py` (16 test) e le schermate di ogni sezione su un progetto reale in sola lettura, un progetto vuoto, una fixture con coda e un progetto con `launch/`. Non provato: un parent vero che fa heartbeat e svuota la coda durante una sessione `/game`.

## 2026-10-30 (sera, 2): meno token per fase Nucleon, ciclo di ottimizzazione unico, regole di processo

| Cosa | Dove |
|---|---|
| **`nucleon-loop.md` diviso per fase** (era 13,9k token letti interi da ogni worker Nucleon): ora e' un indice + mappa delle fasi, e un worker legge solo i file della sua fase (`nucleon/core,bridge,spec,gameplay,tests,ui,look,perf`; extra e first-person solo se il GDD li chiede). La divisione e' meccanica e verificata riga per riga (nessuna riga persa). Media per fase Nucleon 15382 -> 8694 token (-43%); le altre engine invariate | `references/nucleon/`, `references/nucleon-loop.md`, `config/phases.json` (manifest delle letture per fase), `scripts/context_budget.py` (`--reads FASE --engine nucleon` stampa la lista per il prompt) |
| **Ciclo di ottimizzazione unico** per ogni engine e genere: budget da `targetFps` (p95), misura con vsync spento nella scena vera in movimento, attribuzione CPU/GPU/pass, prima lo spreco maggiore (contenuto, poi codice di gioco, poi impostazioni senza perdita visibile, poi `engine_gap:` con repro), rimisura contro il baseline, stop al budget o rapporto di cio' che resta. **Mai abbassare qualita'/risoluzione ne' usare upscaler per passare** salvo scelta del proprietario. Righe per Unity, Nucleon, Unreal, Godot nella tabella di `engines.md` (solo Nucleon provata; le altre sono i comandi documentati, non eseguiti) | `references/optimization.md` (nuovo), `references/engines.md`, `gates.md` 25b, `SKILL.md` |
| **Regole di processo** (una sola casa ciascuna): test rosso -> il report dice se ha cambiato script o test e perche', mai tolleranze allargate, suite intera dopo l'ultima modifica o dichiarato che non e' girata; `engine_gap:` con repro instradato dal parent, nil del motore gestito in modo visibile; lock per run e sessioni di proprieta'; benchmark a ogni aggiornamento del motore e ogni gate di scena con il numero letto dal parent; controllo del look sui frame veri al primo giocabile | `workers.md` (Contratto 10-12), `gates.md`, `playtest.md` |
| **Controllo che nessuna regola sia sparita**: 75 frasi-guida (voci dei gate, contratto, regole dure) verificate su tutta la skill; prima e dopo la ristrutturazione 0 mancanti | `scripts/rules_check.py`, `config/rules.json`, `scripts/tests/test_skill_structure.py` |

Provato: tutti i test (structure 3, ncli 46, nc_proc 18, html2rml 45, hwdetect 9). Il contratto cresce di circa 260 token per ogni worker (le tre regole nuove): le fasi non-Nucleon salgono di quella quantita' (media Unity 5454 -> 5716). **Non fatto per limite di tempo** (rimandato): dividere `workers.md` in una pagina per fase, SKILL.md ridotto a router, unione delle fasi `ui-*`, `gate_verify.py` (controlli meccanici del parent), fasce di modello per fase, output ncli piu' conciso, rendere generiche le aggiunte solo-FPS del giorno 30, template generici piccoli (menu pausa, risultati, sway), prova dal vivo di `bench`/`playthrough`/`serve --as` (nessun motore in questi 25 minuti: serve la GPU libera per il baseline).

## 2026-10-30 (sera): lock per run, sessioni con proprietario, `bench`, `playthrough`, timeout ovunque

| Cosa | Dove |
|---|---|
| **Un solo lock per l'esecuzione del motore** = lock GPU di macchina + lock di progetto, presi insieme in ordine fisso, **per run e non per round**; registrano proprietario, pid, ora, durata massima; un pid morto o una durata superata li rompe, chi attende vede chi li tiene e da quando (un lock altrui senza `info.json` non viene mai giudicato stantio). I comandi che avviano il motore (`play-test`, `capture`, `cycle`, `bench`, `playthrough`, `run-game`, `lint --play`, `exe package|hlod|build-gi`) lo prendono e lo rilasciano da soli; nuovo `ncli locked --owner O -- CMD` per gli script dei worker | `scripts/nc_proc.py` (nuovo), `scripts/ncli.py` |
| **Timeout ovunque**: ogni comando ha un watchdog (`--max-seconds`, 1800, uscita 124), ogni figlio un limite, l'albero di processi viene ucciso, i lock si liberano a qualsiasi uscita (atexit, SIGINT/SIGTERM) | `nc_proc.py`, `ncli.py` |
| **Sessioni `serve` con proprietario** (incidente: un `play-test` si e' agganciato alla sessione di un altro worker e il suo `session-stop` l'ha chiusa): `serve` si stacca da solo, richiede `--as NOME`, registra il proprietario; `play-test`/build/modifiche su una sessione altrui sono rifiutati, `session-stop` anche (il parent usa `--break PROPRIETARIO`); le letture restano aperte | `ncli.py` |
| **`ncli bench`**: misura ripetibile (vsync spento, upscaler spento, camera o percorso fissi), p50/p95/p99 di frame, CPU, GPU, Present, draw call, istanze, bound; confronto col baseline `docs/bench/<nome>.baseline.json`; avvisa e segna `trusted:false` se un altro motore girava, i numeri stanno su un refresh bloccato, il renderer e' software o i frame sono pochi | `scripts/nc_bench.py` (nuovo), `ncli.py` |
| **`ncli playthrough`** + `gds_playthrough.lua` (inerte senza `NC_GDS_PLAYTHROUGH`): input veri per ogni azione legata, scrive `docs/gates/playthrough-NN.md`; cio' che non sa pilotare (rotella, gamepad) e' elencato come `engine_gap`, mai saltato | `ncli.py`, `templates/nucleon/Content/Scripts/gds_playthrough.lua` |
| **Trappole note guardate dallo strumento**: `--save current` con stdio/serve rifiutato; `log` a testo pieno; `play-test` scrive il log intero e riporta `GDS-GAP` come `engine_gap`, `--fresh` riavvia la sessione; `build` avvisa che `nc_mat.py assign` si perde al rebuild; `t.need()` nell'harness fa fallire in modo visibile un dato nil del motore | `ncli.py`, `gds_test.lua` |
| `scripts/context_budget.py`: token (caratteri/4) letti da parent e da ogni fase | `scripts/context_budget.py` (nuovo) |

Provato: 46 test `test_ncli.py` (anche attraverso il parser vero) e 18 `test_nc_proc.py` verdi; dal vivo solo `locked` + attesa del lock GPU di un altro agente (ha atteso 181 s, preso il lock, eseguito il comando, rilasciato; il comando e' fallito perche' la cartella di prova non era vuota). **Mai eseguiti su un motore**: `serve --as` staccato, rifiuto di sessione altrui, `play-test --fresh`, `bench`, `playthrough`, `gds_playthrough.lua` (Lua mai compilato), `t.need`. Linux/macOS non provati.

## 2026-10-30: niente piu' domanda sulla scheda video; regole dure dalla partita vera in prima persona

| Cosa | Dove |
|---|---|
| **Tolta la domanda 22 "Hardware: GPU + VRAM"**: il proprietario non vuole piu' che gli si chieda la scheda video. `gpu` e `vram` escono dai campi obbligatori del GDD (intervista e template); un GDD vecchio che li ha resta valido e quei valori sovrascrivono il rilevamento. Domande rinumerate: 22 piattaforma/FPS, 23 extra look, Blocco E 24-30 (riferimenti aggiornati in template, `playtest.md`, `tool-stack.md`) | `references/gdd-interview.md`, `gdd-template.md`, `playtest.md`, `tool-stack.md`, `vfx.md` |
| **Rilevamento automatico dell'hardware**, una volta sola, Windows e Linux (`nvidia-smi`, altrimenti query del sistema: registro/CIM su Windows, `lspci` e sysfs su Linux), in cache fuori dalla skill (`~/.game-developer/hardware.json`). Usato in silenzio solo per: generazione 3D `local` (offerta solo se `gen3dLocalEligible`) e default di qualita'/look (tabella "Hardware gate"). Il doctor stampa una riga `hardware`. Le misure (frame time, `ncli memory`, `tools/nucleon-bench`) non cambiano | `scripts/hwdetect.py` (nuovo), `scripts/tests/test_hwdetect.py` (9 test), `scripts/doctor.ps1`, `references/doctor.md`, `gen3d.md`, `styles.md`, `unreal-loop.md` |
| **Niente frame dove il giocatore non va**: foglie, erba e dettaglio in zone irraggiungibili vietati, il lontano e' sagoma economica; ogni gate di scena riporta istanze e draw call e giustifica cio' che sta fuori portata (`scene:` nel gate, voce 26) | `level-builder.md`, `world-gen.md`, `gates.md`, `SKILL.md` |
| **Performance dal primo giocabile**, a ogni gate, sulla scena vera con vsync spento; mai "giocabile" senza un tempo di frame (stretta la voce 25b e il "Budget di performance", niente regola duplicata) | `gates.md`, `playtest.md`, `SKILL.md` |
| **Armi e braccia in prima persona**: giudicate nel motore dalla camera di gioco, non nelle anteprime Blender; ogni clip controllata al frame piu' vicino (near plane); ADS con la mira sul mirino; una o due mani scelte per tipo di arma; sway ritardato (molla-smorzatore, indipendente dal frame rate, visibile); impatti secondo il materiale (niente scie di rimbalzo sul cemento) e traccianti che finiscono al punto colpito | `genres.md` (regole dure FPS), `art-direction.md` §5, `gates.md` voce 28, `vfx.md`, `workers.md` |
| **Ogni input della tabella controlli provato dal percorso vero**: rotella e tasti numerici cambiano davvero arma (non solo l'animazione); un input che l'harness non sa produrre e' un `engine_gap:`, non un salto | `playtest.md`, `gates.md` voce 27, `workers.md`, `SKILL.md` |
| **Passeggiata del parent** prima di dire al proprietario che la build si apre: cammina, guarda, ogni verbo, spara con ogni arma, ricarica, ADS, cambio arma da ogni input, pausa, foto lette, `docs/gates/playthrough-NN.md`; i test verdi dei worker non la sostituiscono | `playtest.md`, `gates.md` voce 29, `workers.md` (fase slice), `SKILL.md` |
| **Un'animazione che guardata sembra sbagliata non e' finita perche' i numeri passano**: i worker leggono i frame (primo, centrale, estremo, ultimo) e lo scrivono | `art-direction.md` §5, `gates.md` voce 19, `workers.md` (fase characters) |

Provato: `python scripts/hwdetect.py --refresh` su questa macchina (RTX 5060, 8 GB, tier high), `scripts/tests/test_hwdetect.py` e `scripts/tests/test_ncli.py` verdi (`ncli.py` non e' cambiato: gli usi di GPU in `ncli memory` / `profile` e in `tools/nucleon-bench` sono misure e restano). Non provato: la riga `hardware` del doctor su Linux, la query Windows su schede AMD/Intel.

## 2026-10-29 (notte): skill allineata a `quality/q1@a58cb429` (meteo, distruzione, panni, flag di render per entita')

Editor di prova `C:\TempNucleon\integ\build-msvc\bin\NucleonEditor.exe` (build di `a58cb429`; `HEAD` del checkout e' `da3ef356`, che cambia solo lo schema di `entity_remove` e il report di `play_test`), sempre su desktop nascosto, `--pref-dir` scratch, lock GPU preso e rilasciato, nessun editor di `dist\editor` in esecuzione. **Non e' la build congelata del gioco**: chi resta sulla build congelata deve rifare gli snapshot con quella (`tools-check --update`, `api-refresh --from-editor`).

| Cosa | Dove |
|---|---|
| Snapshot rifatti: **52 tool MCP** (nuovi `weather`, `destruction`, `memory_stats`; `animation_state` con `bone`, `bone2`, `map`, `pelvis`, `position`, `section`, `slot`, `source`) e **694 natives** (+72: categorie Weather, Destruction e Cloth, flag di render per entita', montaggi, IK dei piedi, socket, retarget). Il registro dell'editor costruito e `docs/api/lua/natives.json` coincidono (stessi aggiunti, rimossi, arita') | `game-developer/scripts/data/` |
| Nuovo `ncli weather get\|set\|clear\|strike` (preset, ora del giorno, vento, precipitazioni, fulmini; scope `level` = World Settings, `project`, `live` = solo Play; `get` breve, `--full` per i valori mescolati) | `scripts/ncli.py` |
| Nuovo `ncli destruction fracture\|info\|make-actor\|make-cloth-actor` (senza Play) e `state\|damage\|break\|set-health\|ray\|explode\|cloth-wind` (in Play), vettori Z up; nuovo `ncli memory` (memory_stats) | `scripts/ncli.py` |
| Flag di render: `renderFlags` accetta `receiveShadow`, `customDepth` (stencil), `lightingChannels` (maschera 0..7) e `castShadow` anche sulle shape (prima scartato con avviso: provato, l'editor lo accetta); i `lights` passano gia' `lighting_channels` | `scripts/nc_gds.py`, test |
| `api-refresh --from-editor` ora richiede `--project`, rifiuta un progetto senza `nc/natives.lua` e avvisa se e' piu' vecchio dell'editor: `-run-lua` legge i moduli runtime dalla cartella `nc/` **del progetto**, non quelli incorporati, e un progetto aperto da un editor vecchio dava il registro vecchio (404 natives invece di 694) senza errore | `scripts/ncli.py`, `references/nucleon-loop.md` ("Snapshot gotcha"), note engine E1 |
| Note d'uso brevi: meteo, distruzione e panni, canali di luce, extra di animazione (solo nomi) | `references/nucleon-loop.md` §2, §4, §5; `SKILL.md`; `docs/NUCLEON-ENGINE-NOTES.md` (sezione B aggiornata, nuova E); `docs/ROADMAP.md` riga 5 (meteo coperto su Nucleon); `gdd-interview.md` |

Provato sull'editor q1 (progetto di prova): `ping`, `tools-check` (52, poi uguale), `weather get|set|clear|strike` in edit (scope level) e in Play (`--scope live --blend`, `Weather.get()` via `lua` risponde `Storm`), `destruction fracture` (cassa 1 m in 12 pezzi), `info`, `make-actor`, `make-cloth-actor`, attore piazzato con `entity add actor`, in Play `state`, `damage` (vita 40 -> 25), `ray` (-10), `break` (12 detriti), `explode`, `cloth-wind`; `entity add shape` con `render_flags` (cast/receive shadow, stencil 3, canali 2: riletti identici) e luce con `lighting_channels`; `memory`; `lua-check` accetta le nuove natives e segnala un refuso (`SetWetherTypo` -> `SetWeather`); 75 test unitari (30 `test_ncli` di cui 7 nuovi, 45 `test_html2rml`). **Non visto**: nessuna schermata di pioggia, neve, fulmini, pezzi, panno, ombre o canali di luce; montaggi, IK e socket non provati (solo nomi dal registro); `memory load|text` non lanciati.

## 2026-10-29 (sera): skill allineata alla build congelata del gioco (`game-build-20261029` = `d241aa27`)

Editor di prova sempre su desktop nascosto, `--pref-dir` scratch, lock GPU preso e rilasciato. Build: `C:\TempNucleon\game\bin\NucleonEditor.exe` (config locale `paths.nucleon`, non tracciata).

| Cosa | Dove |
|---|---|
| Snapshot rifatti sull'editor congelato: **49 tool MCP** (22 nuovi: `play_test`, `web_ui`, `landscape`, `foliage`, `lighting_get/set`, `levels`, `build`, `gameplay_assets/state`, `natives_search`, `asset_read/write`, `input_bindings`, ...) e **622 natives** (`tools-check --update`, `api-refresh --from-editor`) | `game-developer/scripts/data/` |
| `api-refresh`: il parametro `ignore` di `Raycast`/`RaycastAll`/`SphereCast`/`SphereCastAll` e' opzionale a runtime (provato in Play) anche se il registro lo dichiara obbligatorio: `lua-check` non segnala piu' `Raycast(a, b)` | `scripts/ncli.py` |
| **Kit prima persona dell'engine invece di Lua rifatto**: hit zone / surface / bone dei raycast (`component`, `surface`, `bone`, `RaycastAll` per la penetrazione), view model (`SetEntityViewModel`, `SetViewModelOffset`), mouse raw con sensibilita' Counter-Strike (`GetLookDelta`, `SetMouseSensitivity`, `SetLookSettings`), movimento Source (`SetCharacterMovement`, crouch, walk) | `references/nucleon-loop.md` §5, `references/genres.md` (riga FPS Nucleon) |
| Framework di gioco, abilita' e AI come moduli (`nc.framework`, `nc.abilities`, `nc.ai`, tool `gameplay_assets` / `gameplay_state`): usarli, con un test GDS per modulo perche' l'engine non li ha mai eseguiti | `references/nucleon-loop.md` §5 |
| **UI: pagina web NUI su CEF (come FiveM)** al posto di RmlUi: il mock HTML scelto dall'utente e' gia' la schermata, niente transpiler; `UI/index.html` del template (`#hud`, `#nc-menu`), contratto `SendNUIMessage` / `RegisterNUICallback`, `SetNuiFocus`, DUI, limiti (niente H.264, font offline). `html2rml.py` resta solo per progetti RmlUi legacy | `references/nucleon-loop.md` §7, `ui-bridge.md` §3b, `workers.md`, `SKILL.md`, `engines.md`, template |
| Raw MCP: elenco dei tool nuovi (cosa copre ora: terreno, foliage, lighting, livelli, build job); test funzionali `nc.test` / `play_test` accanto all'harness GDS | `references/nucleon-loop.md` §2, §6 |
| Note engine: D1 (`Raycast` con `instances`), default di D2 e natives.json (D4) risultano corretti nel sorgente `d241aa27` (letti, non eseguiti); B4 in gran parte risolto | `docs/NUCLEON-ENGINE-NOTES.md` |

Provato sull'editor congelato: `exe new-project --template first-person`, `ping`, `tools-check`, `api-refresh --from-editor`, `lua-check` (0 problemi), `play-test` con un test GDS che usa le natives del kit (Raycast con zone, sensibilita', look settings, parametri di movimento, crouch, `IsWebBrowserAvailable` = true: PASS; `Raycast` a 2 argomenti funziona), `call web_ui status`, `call play_test`, 68 test unitari. **Non provati**: la sensazione del mouse, il view model a schermo, una pagina NUI disegnata nel gioco, gameplay framework / abilita' / AI, `levels`, `landscape`, `foliage`, `build`.

## 2026-10-29: lato Nucleon riallineato all'engine attuale (`quality/q1@8e847b7d`, D3D12) e provato davvero

Tutto provato su un editor reale (Windows 11, D3D12, RTX 5060) pilotato da `ncli` su un progetto di prova, con l'editor **sempre su un desktop nascosto** e
preferenze in una cartella scratch.

| Cosa | Dove |
|---|---|
| Riconciliata la copia installata (Oct 24) con il repo: il lavoro Nucleon che esisteva solo nell'installata (`nc_gds_performance.py`, `instances`, `flat_under`/`ground`, sonda `gds_probe.lua`, test unitari) e' ora nel repo; i file solo installati (`config.json`, `install*.ps1`) restano fuori | `game-developer/scripts/`, `scripts/tests/` |
| **Editor sempre su desktop nascosto**: `nc_desktop_run.exe` + `NC_UNATTENDED=1` per stdio, `exe`, `run-game` e `nc_mat.py check` (prima `check` apriva una finestra sul desktop del proprietario); opzioni globali `--pref-dir` (mai le preferenze del proprietario), `--env K=V`, `--visible`, `--launcher` | `scripts/ncli.py`, `scripts/nc_mat.py` |
| Nuovi comandi `ncli`: `entities`, `entity get/set/add/rm/select`, `camera list/add/pilot/stop/shot`, `post list/add/set`, `material domain`, `assets`, `import`, `commands`, `command`, `input`, `docs`, `play`, `lua`, `profile`, `resources`, `tools`, `run-game` (gioco impacchettato, `--gds-test`); `exe` ora copre new-project, compile-blueprints, package (config/piattaforma/report), run-lua, migrate, hlod, build-gi, optimize-level, upgrade-ddc, raw | `scripts/ncli.py` |
| Spec: `cameras` (target o rotazione, lente fov / fisica, DOF), `postVolumes` (impostazioni, blendable), `renderFlags` su shapes/pieces, `instances` con collisione `box`/`capsule`; `flat.z` letto come `y` nei world JSON (i template usavano `z`, il codice `y`: KeyError) | `scripts/nc_gds.py`, `nc_gds_performance.py`, `nc_world.py`, `templates/world/` |
| Fix di ncli trovati provando: `lint --play` non va piu' in timeout (bug engine D1, aggira con collisione `none` temporanea), ack di `capture` atomico, `cycle` conta solo gli errori del proprio giro, lettere di livello del `log`, `lua-check --engine-syntax` senza `luac`, `--pos -12,-14,8` | `scripts/ncli.py` |
| Snapshot rinfrescati: 27 tool MCP (`profile_capture`, `camera_pilot`, `material_domain`, campi `wind`/`transforms`/`camera`/`render_flags`/`post_volume`), 404 natives (`api-refresh --from-editor` legge il registro dell'editor compilato: il `natives.json` dell'engine e' indietro di 5 natives Camera) | `scripts/data/` |
| Luci in unita' fisiche: l'esempio passa da 400 a 60 cd (400 cd bruciava la scena); guida a candele / lux nel loop | `templates/nucleon/specs/house_example.json`, `references/nucleon-loop.md` |
| `nucleon-loop.md` riscritto sulle parti vecchie (24 tool, 382 natives, verifica del 21/10): trasporti, desktop nascosto, tabella comandi, `instances`, camere, flag di render, post volume, Player Start / game mode, level streaming (sperimentale), pacchetti Development/Shipping + `run-game`, console solo Debug/Development, check materiali; `engines.md` e `SKILL.md` allineati | `references/`, `SKILL.md` |
| Note engine rifatte voce per voce sul sorgente attuale (aperte / corrette) con file:riga e nuovi bug **D1-D4** (`Raycast` rotto con `instances` che hanno collisione, default `mesh` non supportato, anteprima materiale vuota su D3D12, piccoli difetti) | `docs/NUCLEON-ENGINE-NOTES.md` |
| Nessun file dell'engine e' stato toccato | |

## 2026-10-26: UI concept-first e fix asmdef CLI

| Cosa | Dove |
|---|---|
| `ui-route: concept` = immagini per **tutte** le schermate, scelta in Variant Studio tra sole immagini, poi replica HTML della sola scelta; schermate per ruolo = un round per ruolo (3-4 immagini ciascuno); "usa Canva" del proprietario = `concept` ovunque | `game-developer/references/gdd-interview.md`, `workers.md`, `gdd-template.md` |
| `GDS.Editor.Cli.asmdef` referenzia `Unity.Pipeline.Attributes` (Pipeline 0.9.1 ha spostato `CliCommand`/`CliArg`: 204 errori CS0246 senza) | `game-developer/templates/Editor/GDS/Cli/GDS.Editor.Cli.asmdef` |

## 2026-10-25: nuovo installer (skillkit 1.1) e aggiornamento

Lo stesso installer gira anche in DesignerSkill e GameLaunchAnalyzer. Prima la skill compariva due volte in Claude, Codex e Kilo, e alcune copie restavano indietro di versione.

| Cosa | Dove |
|---|---|
| App da terminale (rail verticale, multiselect con le frecce, spinner, riepilogo; truecolor/256/16 colori, glifi full/cp437/ascii, it/en) | `installer/`, `installer/DESIGN.md` |
| Una copia in `~/.agents/skills`; link solo per Claude Code, Antigravity e Cline; copie doppie e nomi vecchi (`real-world-design`) spostati in un backup | `installer/lib/hosts.mjs` |
| Dipendenze dai loro repo, sempre all'ultimo commit: designer, game-launch-strategist (opzionale, proposta in tutte e due le direzioni), skill ufficiali Unity, TerminalMCP (Fonlogen/TerminalMCP: skill + MCP `terminal`), Blender MCP, VoxelAI | `skillkit.json` |
| MCP scritti nel formato di ogni host (Claude CLI, JSON/JSONC, TOML di Codex); le voci dell'utente non vengono toccate; le chiavi restano riferimenti a variabili d'ambiente | `installer/lib/mcp.mjs` |
| `update` (pull + dipendenze + reinstalla), `doctor [--fix]`, `uninstall`, `--dry-run`, `--dev`, ricevuta in `~/.agents/skillkit/game-developer.json` | `install.bat`, `update.bat`, `install.sh`, `update.sh` |
| `scripts/update.mjs` aggiorna dalla skill installata; console: la schermata design mostra lo stato e ha i pulsanti Aggiorna e Ripara | `game-developer/scripts/update.mjs`, `tools/tui/gds_tui.py` |
| Rimossi `install.ps1`, `install-mcp.ps1` e `scripts/update.ps1` | |

## 2026-10-24: Nucleon aggiornato a `5cf63bb` (sistema materiali in stile UE)

L'engine ha ricevuto 138 commit: il sistema materiali (14 shading model come preset di uno slab Substrate, layer e layer function,
World Position Offset e vento nei materiali, parallax/triplanar/detail normal, domini post-process/sky/fog/decal/light function/volume/UI,
Subsurface Profile `.ncsss`, Material Function `.ncmatfunc`, Parameter Collection `.ncmpc`), il fix dei motion vector di FSR 3 e
gli scalability preset che non cambiano più la risoluzione. MCP e natives sono invariati.

| Cosa | Dove |
|---|---|
| `nc_mat.py`: `auto` (ruolo per slot glTF da nomi materiale/texture/catalogo, atlanti protetti, materiali condivisi per il batching, ORM dalle mappe separate, immagini GLB estratte, vento della vegetazione solo sulle piante vere), `assign` (materiali + vento sul livello), `make` (39 preset: vetro, acqua, car paint, pelle, stoffa, neon...), `check` (anteprima del Material document con modelli on/off: nero, piatto o identico = fallito) | nuovo `scripts/nc_mat.py` |
| Provato su HEAD: kit KayKit → 8 materiali condivisi, 81 entità con materiali e 53 con vento; 7 shading model renderizzati per la prima volta (OpenGL): Car Paint, Cloth, Water e Skin funzionano; **Glass sospetto** (la sfera sparisce, nessun riflesso), segnalato in M1 | `docs/samples/nucleon-materials-*.jpg` |
| Lookdev Nucleon = `auto` → `assign` → `make` → `check` → `look` | `nucleon-loop.md` §8a, `workers.md` PHASE lookdev, `styles.md` |
| Benchmark: H10 costo del sistema materiali (models/sets/WPO/layers/deferred off, con screenshot), FSR 3 Quality/Performance in H9 | `tools/nucleon-bench` |
| Snapshot API aggiornato (601 nomi legacy: MaterialParameters, PostMaterial, RuntimeVirtualTexture) | `scripts/data/nucleon-api.json` |
| A1 ancora presente su `5cf63bb` (anche con i materiali assegnati); C1 non corretto | `docs/NUCLEON-ENGINE-NOTES.md` |

## 2026-10-21 (3): Nucleon bench, then execution plan

| Cosa | Dove |
|---|---|
| Kit benchmark: driver in gioco (camera, CSV per frame, marcatori), matrice di config (una modifica contro base), ipotesi H1-H9 con regole di verdetto | nuovo `tools/nucleon-bench/` (`bench.py`, `gds_bench.lua`, `configs.json`) |
| `analyze`: p50/p95/p99, hitch e correlazione con caricamenti di pagine/texture, passate GPU per scenario, contatori dell'engine, frame più lenti → REPORT.md | `bench.py analyze` |
| `plan`: EXECUTION-PLAN.md con i brief K1-K5 (bug noti) e solo le H confermate, in ordine di guadagno misurato, ciascuno con un prompt pronto per Claude Code | `bench.py plan`, `briefs.json` |
| A1 isolato su HEAD: il colpevole è il percorso **GPU-driven** (`NC_GPU_DRIVEN=0` corregge; basecolor, `NC_GD_COUNT=0` e `NC_PREPASS_MASKED=0` no) | `docs/NUCLEON-ENGINE-NOTES.md`, `docs/samples/nucleon-bug-a1-isolation.jpg` |
| Note dell'engine riviste con la lettura del codice (A2-A5, B1-B6, C1-C2); nuovi A6 (contatori del profiler con nomi pendenti: crash con `os.exit`) e A7 (readback di `makeSrgbCopy` dopo ogni restream) | `docs/NUCLEON-ENGINE-NOTES.md` |

## 2026-10-21 (2) — Nucleon: mondi, kit, lint in Play, sessione, capture, telemetria, bug dell'engine

Tutto provato sull'editor compilato da `main@d8e49bc` (Linux/Xvfb). Demo: `docs/samples/nucleon-glade-*.jpg` (terreno generato, foresta,
villaggio KayKit CC0, cielo e luce del tramonto; lint in Play 0 problemi su 275 oggetti).

| Cosa | Dove |
|---|---|
| `ncli cycle` (lock → build → lint → foto inquadrata → unlock in una chiamata), cache delle build (spec + catalog + builder invariati = salta) | `scripts/ncli.py` |
| Lint in Play: terreno vero, pendii, prop impilati, oggetti fuori dal terreno (`noGround`), via Raycast; zero falsi positivi sui test piantati | `ncli lint --play` + `templates/nucleon/Content/Scripts/gds_probe.lua` |
| Sessione persistente: un editor aperto per tutti i comandi (`serve` / `session-stop`) | `ncli serve` |
| Kit catalog offline (glTF/GLB/OBJ misurati, ruoli, modulo), stanze di pezzi kit, `kitScale`, pezzi per ruolo/nome, `origin` z `"ground"` | nuovo `scripts/nc_gds.py` |
| Mondi seedati: terreno/isola (heightmap, layer, foliage, radure, scatter all'altezza vera, acqua), dungeon/caverna, villaggio; blocco `reference` dai riferimenti; `look` (luce, cielo, nebbia, sole) | nuovo `scripts/nc_world.py` |
| `lua-check` (chiamate sconosciute con suggerimento, numero di argomenti delle native, sintassi) + `api-refresh`; `tools-check` (MCP cambiato) | `ncli.py`, `scripts/data/*.json` |
| Checkpoint incrementali (`ncli affected`), suite intera prima di art-review/playtest/slice | `task-decomposition.md` |
| Catture store/trailer in Play vero con GIF e manifest `produced: real-play` | `ncli capture` + `gds_capture.lua` |
| Telemetria opt-in del playtest + report | `gds_telemetry.lua`, nuovo `scripts/telemetry_report.py` |
| Budget di performance nel gate (`t.perf`, `play-test --fps`) | `gds_test.lua`, `playtest.md`, `gates.md` 25b |
| Repro-first dei bug (test che fallisce prima e passa dopo) + bisect sui checkpoint | `templates/nucleon/.../test_bug_template.lua`, nuovo `scripts/gds_bisect.py`, `workers.md`, `gates.md` 25a |
| Bug e lacune dell'engine con riproduzione (A1: modelli piccoli ripetuti col materiale sbagliato; MCP senza landscape/lighting; registry delle native) | nuovo `docs/NUCLEON-ENGINE-NOTES.md` |

## 2026-10-21 — Nucleon Engine, engine scelto dall'utente, run sempre continua e parallela

Fonti: sorgente `NucleonEngine/NucleonEngine` (`main`, `editor/src/mcp/*`, `docs/editor/MCP.md`, `docs/api/NATIVES.md`, `docs/engine/GAME_UI.md`, sample `ThirdPersonDemo`). Verificato sull'editor compilato da `main` (Linux, Xvfb, llvmpipe): `ncli` ping / build ×2 (rebuild in place) / lint `issues: 0` / shot / play-test, harness Lua PASS in Play In Editor con `SimulateKey`, `html2rml.py` aperto nell'UI editor senza errori. Non verificati: Windows/D3D12, trasporto HTTP con l'editor del proprietario, mondo landscape+foliage.

| Cosa | Dove |
|---|---|
| Engine = scelta dell'utente alla domanda Q0, definitiva; lo stile non sceglie più l'engine; contratto adapter a 8 verbi (ping, build, lint, shot, test, play, lock, package) per unity / nucleon / unreal / godot | nuovo `references/engines.md`, `gdd-interview.md` Q0, `styles.md`, `tool-stack.md`, `gdd-template.md`, `config/defaults.json` (`engines.preferred`) |
| Ponte Nucleon: MCP dell'editor via HTTP (token letto da `editor-settings.lua`) o stdio; batch JSON-RPC in un round trip; screenshot su file (mai base64 nel contesto); i worker non caricano gli schemi MCP | nuovo `scripts/ncli.py` |
| Layer deterministico Nucleon: spec JSON (stanze con varchi porta/finestra, pezzi, scatter seedato, shape, luci, player start) → entità sotto `BP_<nome>`, rebuild in place, `docs/lint/build-<nome>.json`; lint (kill Z, duplicati, floating/underground, primitive, errori di log) | `ncli build`, `ncli lint`, `templates/nucleon/specs/house_example.json` |
| Test dei verbi in Lua con input vero (`SimulateKey`), righe `GDS-TEST`, `GDS-FEEL` per la feel baseline; `play-test` si ferma al `DONE` | nuovo `templates/nucleon/Content/Scripts/gds_test.lua` + `test_move.lua`, `playtest.md` |
| UI: mock real-world-design → RmlUi (`.rml` + `.rcss` + `.preview.lua`, report dei cambi) | nuovo `scripts/html2rml.py`, `ui-bridge.md` §3b |
| Loop completo Nucleon (requisiti, coordinate Z up vs file Y up, fasi, regole) | nuovo `references/nucleon-loop.md`, PHASE project in `workers.md` |
| Godot minimo | nuovo `references/godot-loop.md` |
| Sessione sempre continua: tolti `session-mode`, `hard-stop`, banner e cambi chat; `/resumegame` solo dopo un crollo | via `references/session-cuts.md`; `context-management.md`, `SKILL.md`, `command/*.md` |
| Scheduler a ondate: tutti i task pronti con `OWNS` disgiunti in un messaggio (subagent in background, `parallel.maxWorkers` = 6), posto libero riempito subito, track ART / CODE / UI / AUDIO / QUALITY in parallelo, lock generico dell'editor | `workers.md` "Scheduler a ondate" e "Un solo editor: lock", `task-decomposition.md`, `pipeline.md`, colonna `Ed` in `templates/GAME_TASKS.md` |
| UI: varianti di tutte le schermate in parallelo, **una sola domanda** all'utente, implementazione in parallelo | `workers.md` PHASE ui-* |
| Doctor e installer: NucleonEditor (`paths.nucleon`), runtime accanto, `ncli ping` sul progetto, harness presente | `scripts/doctor.ps1`, `install.ps1`, `INSTALL.md` |

## 2026-10-21 — Nuova skill `fivem-sollumz` (Blender + Sollumz -> risorsa FiveM)

Fonti: sorgente Sollumz v2.9.0 e wiki ufficiale (GitHub Sollumz/Sollumz, Sollumz/wiki), docs Cfx.re
(citizenfx/fivem-docs: asset manual parti 1-9, legacy vs enhanced, DUI, resource manifest, Alchemist), dichiarazioni
native (citizenfx/natives, citizenfx/fivem ext/native-decls), CodeWalker.Core.

| Cosa | Dove |
|---|---|
| Libreria Python deterministica su Sollumz (drawable, shader, collisioni, LOD, luci, scheletri, YCD, UV anim, porte, fragment, YTD, YTYP, audit, export headless) | `fivem-sollumz/scripts/sz_fivem.py` |
| Spec JSON -> build -> export -> risorsa | `scripts/build_from_spec.py`, `templates/spec_examples/all_types.json` |
| PNG -> DDS con mipmap (texconv o Pillow), normal OpenGL -> DirectX, palette tint | `scripts/dds_convert.py` |
| Risorsa FiveM: `stream/` Gen8 + `stream_enhanced/` Gen9, Lua (spawn, anim, DUI, porte, tint, state bag) | `scripts/make_resource.py`, `templates/resource/` |
| Convertitore XML -> binario, Gen8 -> Gen9, `--info` di verifica (CodeWalker.Core) | `tools/CwXmlToBin/` |
| Ricette e riferimenti (statico, fisico/fragment, animato + trigger, DUI, porte, luci, mappa, veicoli/vestiti/armi) | `references/` |
| Self-test end-to-end (8 asset, verifica binari) | `scripts/selftest.py` |

## 2026-10-18 — Iterazione dopo la slice e contratto con `game-launch-strategist` (gdl-v2)

Fonti: `BuffetPanic/docs/gates/49-56*.md`, `launch/fg/waves/w09-*` (mappa del gioco, schermate, run a tempi, proposte, limite beta, sintesi), `launch/TODO.md`, `launch/00-intenzioni.md`, `launch/issue_status.json`, memoria delle decisioni del proprietario. Obiettivo: due skill complete da sole che collaborano senza attrito.

### Design review dentro la skill
| Lezione | Dove |
|---|---|
| Mappa totale del gioco dal codice (con file e discrepanze design ≠ codice), mappa delle schermate con raggiungibilità e voto evidente/trovabile/nascosta, run simulate a tempi con segni `[MORTO] [TOP] [FRUSTRA] [ABBANDONO] [CONFUSO] [TROPPA-UI:n] [SPIRALE]`, prima e dopo ogni gate | nuovo `references/design-review.md`, `workers.md` PHASE design-review, `pipeline.md` 15-18 |
| Controllo "funzione orfana" dopo ogni redesign (un negozio curato rimasto senza ingresso dopo il redesign del furgone) | `design-review.md` §2.3, `quality-baseline.md` §7, `gates.md` §24, SKILL.md hard rules |
| Script `design_review.py` (stdlib): `screens` (clic dalla radice, orfani, un solo ingresso, `--before` = chi ha perso l'ingresso), `runs` (secondi morti, tratto più lungo senza picco, UI insieme, `--before` = delta del gate), `self-test` | nuovo `scripts/design_review.py` |

### Gate di iterazione
| Lezione | Dove |
|---|---|
| Header leggibile da macchina (data, chiavi chiuse/da verificare, TODO, file, foto, rischi introdotti, cosa provare, scelte di design con `decided_by`, salvataggi, build) + sezione "Per il proprietario" | `launch-link.md` §7, nuovo `templates/gate.md`, `gates.md` §17 |
| Fix verificato nella meccanica vera in gioco normale, da ogni lato (un colpo che "non fa niente" di lato o da dietro), foto guardate, backup/ripristino dei salvataggi, niente build non chieste, niente suite di test se il proprietario prova da sé | `workers.md` PHASE iterate-gate + Contratto 9, `gates.md` §18-21, SKILL.md hard rules |
| Scelte di design cambiate dette chiaro; mai "il proprietario ha chiesto" senza fonte (un worker aveva attribuito al proprietario una sua scelta) | `workers.md` Contratto 7, `templates/worker-report.md` "Scelte di design", `gates.md` §22, `templates/DECISIONI.md` |
| Giro di regressione: ogni gate elenca i rischi di gameplay introdotti; la prossima ondata li ricontrolla (l'abbraccio dello zio del gate 56 è diventato un problema nuovo nell'ondata 9) | `launch-link.md` §8, `gates.md` §23 |
| Decisioni mai riaperte in silenzio: solo proposte etichettate "Riapre la decisione" con prove | `launch-link.md` §4, `workers.md` Contratto 8, `context-management.md`, `templates/DECISIONI.md`, SKILL.md |

### Contratto con `game-launch-strategist` (`references/launch-link.md` v2, testo condiviso)
| Cosa | Dove |
|---|---|
| Rilevamento reciproco e modi `linked` / `launch-only` / `solo`, ognuna completa da sola | `launch-link.md` §1, `gate_link.py detect` |
| Parole senza ambiguità (gate di sviluppo ≠ cancello Go/No-Go, `gate_dev`, chiave, `P-wNN-n`) e proprietà dei file | §2-3 |
| Lancio → sviluppo: pacchetto dell'ondata, quando una proposta è approvata, piano dei gate (un gate = blocco coerente, in ordine, con le ore) | §5, nuovo `templates/gate-plan.md`, `task-decomposition.md`, `templates/GAME_TASKS.md` (`fg:wNN key:… gate:NN`) |
| Sviluppo → lancio: `gate_link.py check` / `apply-status --write` / `todo --run` / `since --out docs/design-review/changes-since-wNN.md` (cambi, `fixes` per il JSON dell'ondata, rischi, cosa provare) | §6, nuovo `scripts/gate_link.py` (stdlib, `self-test`), `command/resumegame.md`, `context-management.md` |
| Vocabolario comune per mappa, schermate e run, così lo stesso script legge i file di tutte e due le skill | §9 |
| Controllo di mercato precoce (era §3) | §10 |

Altro: SKILL.md (descrizione, tabella strumenti, parent passo 11, hard rules), `README.md`.
Lato `game-launch-strategist`: le modifiche corrispondenti sono elencate a parte (copia identica del contratto in `references/dev-link.md` + adattamenti di wave_kit, sintesi, TODO, issue_status).

## 2026-10-17 — Lezioni dal progetto Buffet Panic!

Fonti: `BuffetPanic/docs/gates/45-52*.md`, `launch/00-intenzioni.md`, "Decisioni prese" di `launch/TODO.md`, `launch/fg/waves/w07-w08-sintesi.md`. Gruppi scelti dal proprietario: A+B, D, E (il gruppo C, pattern tecnici, è escluso; resta solo la regola su `Temp/`/`Library/`).

### A. Regressioni che nessuno vedeva
| Lezione | Dove |
|---|---|
| Sim di feel del verbo core nella **geometria vera** del livello (porte, muri, angoli, sprint); baseline in `docs/tests/feel-baseline.json`; peggio della baseline = gate FAIL salvo ok del proprietario (gate 46 → 49: vassoio nei muri, sim verde in scena vuota) | `references/playtest.md` § Feel in scena reale, `gates.md` §12, `workers.md` PHASE feel-baseline + playtest, `task-decomposition.md` (checkpoint), `templates/feel-baseline.json`, SKILL.md hard rules + slice |
| Gli helper di cattura non alterano le regole; set-up con seed/sistemi veri; ogni cattura etichettata `produced:`; controllo "catture vs regole" prima di playtest/store (gate 48 → 50: timer tenuto fermo dallo script = bug fantasma) | `playtest.md` § Catture fedeli alle regole, `gates.md` §13, `quality-baseline.md` §6, SKILL.md hard rules |
| Mai deliverable in `Temp/` o `Library/` di Unity (footage quasi perso) | `workers.md` § Contratto 6, `gates.md` §14, `pipeline.md` anti-pigrizia, SKILL.md hard rules |

### B. Worker
| Lezione | Dove |
|---|---|
| Proprietà dei file: `OWNS` in ogni prompt, stop e report prima di scrivere un file non suo o cambiato; worker paralleli senza file in comune; un solo worker con l'Editor (lock invariato), anche per gli helper | `workers.md` § Contratto 1-2 + lock, SKILL.md isolamento |
| Recinto DO / DO NOT + report a formato fisso (fatto con evidenza, deviazioni, aperto, file cambiati); report diverso dal brief = FAIL e rilancio | `workers.md` § Contratto 3-4 + Retry, `gates.md` §15, `templates/worker-report.md`, `command/resumegame.md` |
| Avanzamento riprendibile `docs/progress/<worker>.md`, aggiornato a ogni passo, letto per primo al rilancio (`RIPRENDI da PROGRESS`) | `workers.md` § Contratto 5, `task-decomposition.md` lifecycle 5, `context-management.md`, `templates/progress-checkpoint.md`, `command/resumegame.md` |
| `DECISIONI.md`: il parent aggiunge ogni decisione con data; ogni prompt dice "leggilo per primo, non riaprire" (lingue, stile, Steam Deck, quote riaperte più volte) | `context-management.md` § DECISIONI.md, `task-decomposition.md` § Owner decisions + lifecycle 6, `workers.md` § Contratto + PHASE project, `gdd-interview.md` lock, `gates.md` §16, `templates/DECISIONI.md`, SKILL.md |

### D. Cose che devono esistere dall'inizio (domande del GDD con default)
| Lezione | Dove |
|---|---|
| Nuovo **blocco E** dell'intervista (Q25-Q31) con default consigliati; ESSENZIALI dichiarati, non chiesti: rimappatura tastiera + pad con ripristino, dimensione testo, movimento ridotto, transizioni ≤ 0,5 s saltabili, hover/focus su ogni pulsante | `references/gdd-interview.md` blocco E, `gdd-template.md` § Quality baseline |
| Dettaglio di accessibilità, qualità UI (notifiche brevi, una alla volta, fonte unica dei numeri + controllo), onboarding (≤ 4 passi, suggerimenti alla prima occasione, comparsa graduale), localizzazione da subito (CSV `key,context,max_chars,<lingue>`, fallback CJK/RTL, niente stringhe nel codice), kit playtest (telemetria CSV opt-in locale, build profilo pulito, README tester), tool di cattura store (HUD full/minimal/none, seed fissi, screenshot + frame GIF) | nuovo `references/quality-baseline.md`, `ui-bridge.md` §4, `workers.md` PHASE baseline-* + systems |
| Task corrispondenti (LOC, A11Y, UIQ, ONB, FEEL, PKIT, CAP) con il momento giusto e l'evidenza | `task-decomposition.md` § Quality baseline tasks + budget, `pipeline.md` |
| README per i tester | `templates/TESTER_README.md` |

### E. Link con `game-launch-strategist`
| Lezione | Dove |
|---|---|
| Ondate del focus group → task con tag `fg:wNN key:<chiave>` (solo problemi aperti accettati dal proprietario); chiusura riportata in `launch/issue_status.json` (`status`, `note`, `gate`, `resolved`) | nuovo `references/launch-link.md` §2, `task-decomposition.md`, `templates/GAME_TASKS.md`, `context-management.md` /resumegame, `command/resumegame.md` |
| Controllo di mercato precoce offerto (non imposto) dopo il lock del GDD: modalità Mirata (posizionamento + comparabili + panel rapido) | `launch-link.md` §3, `gdd-interview.md`, `pipeline.md` 3m, SKILL.md parent 2 |
| Decisioni condivise: `launch/00-intenzioni.md` e "Decisioni prese" di `launch/TODO.md` | `launch-link.md` §1, `context-management.md`, `templates/GAME_CONTEXT.md`, SKILL.md |

Altro: `command/game.md` e `README.md` citano i blocchi A-E e le fasi nuove.
