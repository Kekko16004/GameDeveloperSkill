# Memoria su disco e ripresa

La run è **sempre continua**: il parent incatena i worker (subagent) senza fermarsi e senza cambi chat; il contesto del parent resta piccolo perché legge solo gate e JSON, mai i transcript dei worker. Memoria su disco: `GAME_CONTEXT.md`, `GAME_TASKS.md`, **`DECISIONI.md`** (decisioni del proprietario), `.gds/progress/*.md` (avanzamento dei worker), `.gds/art/blueprints/PLAN.md` + `*.json` (il livello), `.gds/art/kit-catalog.json` (misure kit), `.gds/lint/*.json` (stato scena), `.gds/gates/*.md` (cosa e PASS), `.gds/tests/feel-baseline.json` (feel del verbo core).

## DECISIONI.md (sempre)

Su Buffet Panic! decisioni già prese (lingue, stile, Steam Deck, quote) sono state riaperte più volte da worker che non le conoscevano: il proprietario si è stancato.

- Il progetto ha `DECISIONI.md` ([template](../templates/DECISIONI.md)), creato dall'intervista alla prima risposta.
- Il parent **aggiunge ogni decisione del proprietario con la data** appena viene presa (anche detta in chat, anche "va bene così"): ID, data, area, decisione, fonte. Non si cancella: un cambio è una riga nuova che "sostituisce D-NNN".
- **Ogni foglio di lavoro** (`brief.py`) contiene: `DECISIONI=<path> — leggilo per primo; non riaprire e non segnalare come problema ciò che è deciso lì` ([worker-contract.md](worker-contract.md)).
- Se esistono `launch/00-intenzioni.md` e la sezione "Decisioni prese" di `launch/TODO.md` (skill `game-launch-strategist`), valgono anche quelle ([launch-link.md](launch-link.md) §4): quelle che mancano in `DECISIONI.md` si copiano con `fonte:`.
- Una decisione si riapre **solo** come proposta etichettata (`Riapre la decisione: D-NNN — prove — proposta`) e diventa lavoro solo con una riga nuova del proprietario che "sostituisce D-NNN". Mai cambiata in silenzio, mai contata come problema.

- **Una proposta nostra non è una decisione** finché il proprietario non risponde, e cambia stato solo per la parte a cui ha risposto. Quando una decisione cambia, nello stesso lavoro cambia ogni posto che la dice (`Anche scritta in:` nella `Note`): il revisore cieco ([review.md](review.md)) controlla che non ne resti uno vecchio. Prima che una pagina o un'immagine del repository vada al proprietario si confronta con `DECISIONI.md`: ciò che è superato si toglie, non si mostra.

## Avanzamento dei worker

Ogni worker tiene `.gds/progress/<PHASE>-<TASK>.md` ([template](../templates/progress-checkpoint.md)) aggiornato dopo ogni passo. Se un worker muore (rate limit, chat chiusa), si rilancia con lo stesso prompt + `RIPRENDI da PROGRESS`: legge il file per primo e continua dal "Prossimo passo".

## Contesto del parent

- Il parent non legge mai l'output lungo di un worker: solo il report a formato fisso (workers.md) e i file del gate.
- Dopo ogni ondata del scheduler aggiorna `GAME_TASKS.md` + `GAME_CONTEXT.md` (puntatore "Prossimo Task Immediato" = la prossima ondata). Così una chat nuova o un crollo ripartono in < 2k token.
- Se il client compatta la conversazione, nessun problema: lo stato è su disco. Non si chiede mai all'utente di aprire una chat nuova.

## `/resumegame` (solo dopo un crollo: rate limit, client chiuso, PC riavviato)

Leggi **per primo il riassunto di sessione più recente** `.gds/progress/SESSION-*.md` (scritto da `tasks.py summary`: fatto, in corso, bloccato, cosa serviva al proprietario), poi `DECISIONI.md` (+ i file di launch se esistono), `GAME_CONTEXT.md`, `GAME_TASKS.md` (con `tasks.py verify`: uno Stato cambiato a mano si sistema prima di ripartire), `.gds/gates/` (solo i nomi + status), `.gds/progress/` dei task `[/]` e, se la fase e art, `.gds/art/blueprints/PLAN.md` + `.gds/art/kit-catalog.json` (solo `suggestedModule`/`notes`). Se ci sono ondate nuove del focus group (`launch/fg/waves/*-sintesi.md` più recente dell'ultimo `.gds/gates/plan-wNN.md`), scrivi il piano dei gate con le sole proposte approvate e mostra le altre al proprietario in una riga ciascuna ([launch-link.md](launch-link.md) §5). Se `.gds/design-review/` è più vecchia dell'ultimo gate, il primo worker è la design review. Poi riprendi lo scheduler a ondate da lì e vai avanti fino alla slice. Non rifare GDD.
