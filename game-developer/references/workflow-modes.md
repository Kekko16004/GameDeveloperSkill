# Modalità di lavoro: le quattro scelte dell'inizio e il fun gate

Quattro scelte di metodo. La modalità segue chi decide e non si chiede con un menu; gioco prima dell'aspetto si chiede ([gdd-interview.md](gdd-interview.md)); modellazione e scelta delle varianti le propone la scheda tecnica già compilata. Dal metodo di mango-gamedev (MIT, [PROVENANCE.md](../PROVENANCE.md)): gameplay prima del dettaglio, un regista che approva ciò che si vede, modellazione strutturata.

| Domanda | Scelta (consigliata per prima) | Effetto |
|---|---|---|
| direzione | **Modalità**: `director` con intervista guidata o delega parziale, `autonomous` con delega completa (`direction.py status`). Nei progetti vecchi vale il coinvolgimento registrato: `key` \| `low` = `autonomous`, `all` = `director` | `key`: si ferma per idea, prototipo, direzione visiva, interfaccia, primo pezzo. `low`: solo idea, prototipo e primo pezzo; il resto lo decide la skill e lo scrive in `DECISIONI.md` come `(provisional)`.  `autonomous`: il flusso continuo e parallelo di sempre, che mostra le cose ai gate. `director`: il proprietario **approva ogni passo visibile** (forme, look, movimento, divertimento) prima che entri nel gioco. |
| intervista | **Gameplay first**: `yes` \| `no` | `yes`: il primo tratto giocabile usa **solo forme grezze**; nessun modello avanzato entra nel gioco finché il tratto non è divertente (fun gate). |
| scheda | **Modellazione**: `classic` \| `structured` | I controlli forti valgono per **entrambe**: vista vera ricalcata, sagoma, pezzi staccati, critico fino a 8/10 ([asset-contract.md](asset-contract.md)). Consigliata `classic` per gli asset giudicati dall'aspetto; `structured` ([structured-assets.md](structured-assets.md)) per gli asset importanti di cui il gioco legge i numeri: parti che si muovono, porte e sedili usati dai personaggi, interni, disposizione dei livelli, punti fisici di un veicolo, o quando il proprietario vuole i disegni tecnici. Banco jeep 2026-12-11, revisore cieco: classic 7,0 e 6,0, structured 6,5 e 4,5, senza i controlli 3,5 e 3,0; stesso tempo e stessi token. I prop minori restano `classic`. |
| scheda | **Varianti 2D degli asset importanti** (solo se `structured`): `reviewer` \| `owner` | `reviewer`: un revisore cieco sceglie una di 3 varianti del `gd-concept-designer`. `owner`: le sceglie il proprietario. Con `mode: director` è sempre `owner`. |

Dove si registrano, subito dopo la risposta: `GDD.md` (`mode`, `gameplayFirst`, `modelling`, `variantPick`), una riga di `DECISIONI.md` per ciascuna (per la modellazione la riga contiene esattamente **`route: structured`** oppure **`route: classic`**: master-modeller la legge da lì, e se manca lo chiede), e `python SKILL/scripts/gds_paths.py workflow PROJECT --mode … --gameplay-first … --modelling … --variant-pick …` (`.gds/project.json` `workflow`). Lettura: `gds_paths.py workflow PROJECT` (`"ask": true` = mai chiesto; un progetto vecchio mantiene il comportamento di prima: autonomous, no, classic, reviewer). Le scelte sono definitive come il motore: un limite noto si dice una volta, poi decide lui. Con oggetti forniti dal proprietario la modellazione vale solo per i disegni e le spec.

## Modalità `director`

Il proprietario approva ogni passo visibile. Il parallelo **non si ferma**: si fermano solo i task che dipendono da un'approvazione.

- **Punti di approvazione** (ognuno è una riga di `GAME_TASKS.md`, Fase `OWNER`, Note `owner:ask`), oltre a quelli di tutti: coppia d'oro del kit; varianti 2D di ogni asset importante; forma grezza di ogni asset importante; look (preset di lookdev e palette, con foto del gioco); pagina del movimento di **ogni** scena chiave ([scene-movement.md](scene-movement.md)); galleria UI (già così); fun gate (gioca lui).
- **Come funziona**: il parent non lancia un worker per una riga `owner:ask`. Prepara il materiale (galleria, foto, pagina, build), lo mette nell'**unico indice** della domanda ([owner-communication.md](owner-communication.md)) con `panel.py --ask "…" --options "a|b|c"`, e continua con tutto il resto. Alla risposta la scrive in `DECISIONI.md` (data, fonte) e solo allora chiude la riga con `tasks.py done`; i task con quella riga in `Dipende` partono. Nessuna risposta = niente entra nel gioco.
- **Una sosta per giro**: tutte le approvazioni pronte vanno insieme in un solo messaggio, domande una alla volta dentro l'indice.
- Un dubbio sulla scelta visibile vale un via per la versione successiva (owner-communication.md). La modalità `director` rende `variantPick` sempre `owner`.
- **Lista dei modelli**: appena fatta, la skill scrive il foglio `.gds/art/ASSET_REFS.html` (ogni modello con nome e riferimento), lo mostra, fa **una sola domanda** per i mancanti e aspetta prima di modellare ([asset-refs.md](asset-refs.md)).
- **Riferimento non trovato** per un asset importante: con `director` si chiede una volta «mi mandi tu le foto o decido io (a mano libera)?»; con `autonomous` decide sempre la skill, a mano libera, senza chiedere ([structured-assets.md](structured-assets.md), passo 4).

Con `autonomous` il foglio dei riferimenti si scrive lo stesso, per gli atti: ogni modello senza riferimento passa a mano libera (`decide-yourself`), senza chiedere né aspettare ([asset-refs.md](asset-refs.md)).

## Gameplay first e il fun gate

Con `gameplayFirst: yes`:

1. **Primo tratto con forme grezze**: greybox, verbi, controller, regole e UI minima giocabili con le primitive del motore. `ncli lint --no-primitives` e il controllo "primitive visibili" **non** valgono prima del fun gate; valgono dopo, e la slice resta FAIL con primitive visibili.
2. **Nessun modello avanzato nel gioco prima del gate**: né hero, né edifici costruiti dai kit, né personaggi veri, né GLB importati in un livello, un blueprint o una scena. Ammesso: lookdev minimo (luci, cielo) perché il tratto si veda.
3. **L'arte si prepara in parallelo ma non si integra**: i worker di `asset-design`, `asset-variants`, `hero-asset` e `world-gen` lavorano e producono in `.gds/art/` (spec, disegni, GLB in `.gds/art/exports/`, righe del ledger con stato `staged`). I task `import-art`, `level-build` con kit, `lookdev` d'arte e `art-review` hanno `Dipende` sulla riga `FUN-<tratto>`: partono solo a gate superato.
4. **Un fun gate per tratto**: il primo tratto giocabile del loop, e poi ogni tratto che la decomposizione marca `FUN` (un nuovo livello, un nuovo verbo di peso, una nuova sezione del loop): al massimo uno per blocco, mai uno per task. Riga `FUN-<tratto>` (Fase `FUN`, Note `owner:ask`) in `GAME_TASKS.md`.

### A OGNI fun gate la skill CHIEDE come procedere

Quando il tratto è giocabile e `gd-qa-performance` ha il gate verde (test, lint, `perf:`, passeggiata), il parent chiede (`panel.py --ask`, con il contesto dentro: cosa può fare il giocatore, cosa sta per entrare se passa):

> «Il tratto *<nome>* gira con forme grezze. Come procediamo?
> 1. **Lo giochi tu** (consigliato per il primo tratto e in modalità `director`): ti apro la build pronta, una riga su cosa deve decidere la prova.
> 2. **Lo provo io**: playtest con input veri, run simulate e focus group; ti dico l'esito e tu decidi se fidarti.»

Per i fun gate successivi al primo, con `autonomous`, la consigliata è la 2; la domanda si fa comunque, sempre. Le altre tracce (codice, UI, audio, preparazione dell'arte) **continuano** mentre aspetta.

- **1 · Lo gioca il proprietario**: regole di [playtest.md](playtest.md) "Il proprietario che gioca" e "La carta onesta". Il suo «è divertente» chiude il gate; «non lo è» + note → task di taratura **uno alla volta**, ognuno con una riga su cosa deve cambiare, poi si ripete la prova solo per controllare la correzione. L'arte resta `staged`.
- **2 · Lo prova la skill** (`gd-qa-performance`, in sola lettura sul gioco): passeggiata con input veri, `playthrough-NN.md`; suite di feel; run simulate a tempi (`design_review.py runs`); **focus group**: con `game-launch-strategist` installato (`gate_link.py detect` ≠ `solo`) una sua ondata sul tratto ([launch-link.md](launch-link.md)); altrimenti la skill `focusgroup` se c'è; altrimenti un worker con 5 persone diverse. Le persone sono **simulate** e si dice. Passa se: nessun FAIL del playtest, il verbo core è chiaro entro 60 s per la maggioranza, la maggior parte rigiocherebbe, nessun bloccante. Carta onesta: «Giocato da noi nel gioco (persone simulate)». Un esito dubbio non passa da solo: si chiede al proprietario.
- **Registrazione**: `.gds/gates/fun-<tratto>.md` con `fun: {"by":"owner|skill","verdict":"pass|fail"}`, poi `python SKILL/scripts/gds_paths.py fun-gate PROJECT <tratto> --passed-by owner|skill`, `tasks.py done FUN-<tratto>` e l'arte `staged` di quel tratto si integra.

Il revisore cieco ([review.md](review.md)) controlla nel diff che nessun modello avanzato sia entrato prima del gate (`gds_paths.py fun-gate PROJECT <tratto>` dice se è passato).

## PHASE fun-gate

Tu prepari la domanda del fun gate e, se il parent te lo chiede, fai la prova della skill. Leggi `playtest.md`, `DECISIONI.md`, `GDD.md`.
1. Controlla che il tratto sia giocabile da zero (build, lint, test, `perf:`), foto guardate; elenca i difetti noti in tre righe.
2. Scrivi `.gds/gates/fun-<tratto>-prep.md`: cosa si può fare, cosa deve decidere la prova, come si apre la build, la lista dell'arte `staged` che entrerebbe.
3. Solo se richiesto («lo provo io»): passeggiata, run simulate, focus group come sopra, con `fun:` nel gate.
OWNS: `.gds/gates/fun-*.md`, `.gds/design-review/**`. DO NOT: modificare il gioco, integrare arte, decidere al posto del proprietario.
