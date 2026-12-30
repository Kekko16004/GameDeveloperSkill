# Pipeline: l'ordine dei lavori

Il parent distribuisce, i worker fanno. Fasi e guide: [workers.md](workers.md) "Le fasi"; dati in `config/phases.json`. Strumento deterministico di ogni motore: [engines.md](engines.md).

```
IDEA            intervista creativa → tre idee → il proprietario ne sceglie due                     parent        creative.md
PROTOTIPO       due prove grezze in parallelo → le gioca → sceglie                                  prototype ×2  prototype.md
DOCUMENTO       mondo + decisioni + scheda tecnica già compilata → GDD.md locked                    parent        gdd-interview.md
                (offerta, mai imposta: revisione dell'idea con dati di mercato, launch-link.md §10)
--- PRIMO PEZZO ---------------------------------------------------------------------------------------------------
03  visual-identity   tre direzioni → scelta → IDENTITY.md + palette + luci        (insieme a 04)
04  project           collega o crea il progetto, strumenti del motore, cartelle confermate, git
05  task-decomposition   GAME_TASKS, GAME_CONTEXT, ledger, lista dei blueprint
06  greybox           spazio giocabile grezzo + movimento provato
06f fun-gate          con gameplayFirst: yes. È divertente così? Prima del sì nessun modello entra nel gioco
07  kit-build | kit-fetch   kit del gioco (piano → coppia d'oro → gruppi → foto di famiglia) o kit gratuito ridipinto
07  world-gen · building-gen · level-build ×N · world-assembly · village      solo quelli che servono al luogo
07  hero-asset ×N · characters
08  lookdev           luci e atmosfera dalla direzione scelta
08s scene-passes      ogni scena che si vede sale 12 passate, una alla volta, fino al livello AAA    scene-passes.md
08r art-review
09  systems           un verbo = script + test · feel-baseline appena il verbo principale gira nel livello vero
10  ui variants       sopra una foto vera del gioco → una domanda sola → ui build
11  baseline-*        lingue, accessibilità, primo avvio, catture
12  juice             movimento, suono, effetti, reazione firma · 12r art-review
13  playtest          partita intera, tre bot, mai bloccato, sempre visibile, prestazioni
13p polish            fino a 8 passaggi, uno alla volta, con controllo indipendente            polish-loop.md
14  slice             riepilogo + il proprietario gioca e dice sì
--- GIOCO COMPLETO (solo dopo quel sì) ----------------------------------------------------------------------------
15  full-game         dimensione → curva → gruppi di 2-3 luoghi → partita intera → versione pulita     full-game.md
--- ITERAZIONE (ondate del focus group o note del proprietario) ---------------------------------------------------
16  design-review → piano dei gate (solo proposte approvate, launch-link.md §5) → iterate-gate ×N → design-review "dopo"
```

I numeri sono dipendenze, non una coda: dopo il greybox le tracce LOOK, ART, CODE, UI, SOUND e QUALITY girano insieme con lo scheduler. Il proprietario viene fermato solo per le sue scelte, raggruppate; quali sono lo dice `direction.py status`. Il campo `phase:` di `GDD.md` lo aggiorna il parent dopo ogni prova superata; a ogni tappa `showcase.py stage`.

**Greybox e arte.** Il greybox si **gioca**; l'arte lo sostituisce con lo stesso `name` (si ricostruisce sul posto). Il pezzo non è finito finché si vede una forma provvisoria.

## Memoria su disco

Ogni fase legge e scrive file piccoli, mai la conversazione. Dove non è scritto altro, i file stanno in `.gds/`.

| File | Chi lo scrive | Chi lo legge |
|---|---|---|
| `GDD.md` (radice; "The game in one page" in cima) | parent | tutti |
| `DECISIONI.md` (radice) | parent, ogni decisione con data e fonte | **tutti, per primo** |
| `project.json` (cartelle, modalità, strumento dei modelli) | `gds_paths.py` | parent → `FOLDERS=` di ogni worker |
| `art/IDENTITY.md` | visual-identity | arte, livelli, luci, effetti, interfaccia, revisore |
| `art/kit/KIT.md`, `art/kit-catalog.json` | kit-build, kit-fetch | level-build, village, world-gen |
| `GAME_TASKS.md`, `GAME_CONTEXT.md` | task-decomposition; lo stato solo `tasks.py` | tutti, `/resumegame` |
| `ASSET-LEDGER.md` | chi aggiunge un asset | level-build, slice, crediti |
| `art/specs`, `art/world`, `art/blueprints` (`*.json`) | building-gen, world-gen, level-build, village | gli stessi per ricostruire, playtest |
| `art/reference/BOARD.md` | task-decomposition | art-review |
| `scenes/<id>/passes.json`, foto e `board.jpg` | scene-passes (`scene_passes.py`) | scene-passes, art-review, slice |
| `lint/*.json`, `gates/NN-*.md` | strumenti, ogni worker | parent, slice |
| `progress/<FASE>-<TASK>.md` | il worker, a ogni passo | lo stesso worker quando riparte |
| `tests/feel-baseline.json` | feel-baseline | ogni lavoro che tocca il verbo principale |
| `polish/CORE.md`, `polish/journal.md` | polish | polish, slice |
| `design/CURVE.md` | full-game | full-game, level-build |
| `design-review/*.md` | design-review; `gate_link.py since` | parent, iterate-gate, game-launch-strategist |
| `gates/plan-wNN.md` | parent | iterate-gate, game-launch-strategist |
| `launch/**` (radice) | game-launch-strategist; `issue_status.json` dal parent solo con `gate_link.py apply-status` | parent |

## La prova di ogni lavoro

`.gds/gates/NN-nome.md` ([gates.md](gates.md) è l'unico elenco delle condizioni):

```
phase: level-build
status: PASS|FAIL
blueprint: .gds/art/blueprints/house_a.json
build: {"status":"PASS","pieces":38,"props":6,"scattered":25,"missingRoles":[],"warnings":[]}
lint: {"issues":0,"buried":0,"floating":0,"noCollider":0,"pinkMaterial":0}
folders: ok
evidence:
  - .gds/screenshots/020-build-house_a.png
notes: ...
```

Senza questo file la fase non è fatta. Senza `lint:` con `issues: 0` è FAIL ogni lavoro che tocca la scena.

## Quando un worker prende una scorciatoia

| Sintomo | Azione del parent |
|---|---|
| Pezzi messi uno a uno, facce modificate a mano | scarta; la specifica si corregge e si ricostruisce |
| Scena chiusa dopo oggetti e luci, senza `scene_passes.py check` verde | FAIL: è una bozza, si riprende dalla prima passata aperta |
| Forme provvisorie visibili dopo l'arte, scena piatta e grigia | FAIL: catalogo o luci, non altri cubi |
| Un modello ritoccato a mano o senza script che lo ricostruisce | FAIL |
| Due famiglie di kit nella stessa scena, kit gratuito lasciato com'era | FAIL |
| Modello importante sotto i 15 KB | retry: è un cubo |
| Interfaccia senza varianti sopra una foto vera, o che cade in `slop_check.py` | rifai le varianti |
| Il gioco parte senza titolo | FAIL, si torna alla fase ui |
| File fuori posto secondo `gds_paths.py check` | si spostano coi riferimenti prima di chiudere |
| Tre fasi in un turno, report vago, file fuori da `OWNS` | si tiene solo il richiesto, rilancio con la differenza |
| Ripropone una cosa di `DECISIONI.md`, o attribuisce al proprietario una scelta sua | si toglie, si corregge in `decided_by: implementer` |
| Correzione provata solo nel caso segnalato | rilancio: gioco normale, tutte le direzioni |
| Redesign che lascia una schermata senza ingresso | `design_review.py screens --before` |
| Gate senza `risks` in iterazione | FAIL: la prossima ondata non sa cosa ricontrollare |
| Sim di feel in scena vuota, cattura con stato finto | non valgono: scena vera, semi e sistemi veri |
| Prova in `Temp/` o `Library/` | si sposta in `.gds/captures/` prima di chiudere |
| Il parent si riempie di contesto | non implementa: lancia il prossimo worker |
