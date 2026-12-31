# Playtest

Una cosa non è finita finché **non gira**. "Dovrebbe funzionare" non conta.

## FAIL automatici (slice rossa)

- Nessun Main Menu: il giocatore spawna gia nel livello
- HUD senza frase obiettivo visibile nello screenshot
- Il lint della scena con `issues > 0` (sepolti, flottanti, senza collider, materiali rosa)
- Forme provvisorie visibili nel gioco (cubo, capsula del motore) o nessun blueprint in `.gds/art/blueprints/`
- Scena piatta, senza luce scelta, profondità e ombre (lookdev saltato)
- Due famiglie di kit nella stessa inquadratura, o un kit gratuito lasciato com'era
- Il giocatore resta incastrato da qualche parte (`stuck` diverso da 0), o non si vede (`hidden` diverso da 0, camere non in prima persona)
- Un bot non finisce il tratto da solo
- Console errori
- Test movimento non eseguito (manca job_id / output in `.gds/gates/`)
- Suite di feel nella scena vera peggiore di `.gds/tests/feel-baseline.json` senza ok del proprietario in `DECISIONI.md`
- Screenshot di playtest/store prodotti da un helper che ha alterato lo stato (timer fermo, punti aggiunti, eventi piazzati a mano)
- Manca un ESSENZIALE della baseline (rimappatura, dimensione testo, movimento ridotto, transizioni, hover/focus: [quality-baseline.md](quality-baseline.md))

## I bot (prima di chiedere a una persona)

Tre modi di giocare guidati da uno script, con gli stessi tasti del giocatore e l'orologio del gioco:

| Bot | Come gioca | Cosa scopre |
|---|---|---|
| **attento** | cammina, guarda, aspetta, sbaglia poco | il tratto si può finire; quanto dura |
| **normale** | corre quando può, sbaglia ogni tanto, si riprende | la difficoltà vera, i tempi morti |
| **maldestro** | tasti a caso per qualche secondo, torna indietro, si ferma nei posti sbagliati | dove ci si perde, cosa si rompe |

Ognuno segue quello che la scena mostra (il percorso, le luci, i segnali), non una linea retta verso l'arrivo: un bot che sa dove andare non prova niente. Se un bot si blocca, prima si sospetta il gioco e poi il bot.

- **`stuck`**: contro ogni tipo di ostacolo, negli angoli e tra due oggetti vicini, il bot corre per 2 s e poi preme ogni altra direzione. Se dopo 1 s non si è mosso, è incastrato. Con decine di ostacoli uguali se ne prova uno per tipo e per misura, più tutte le coppie a meno di un corpo di distanza.
- **`hidden`**: lungo il percorso, dalla camera di gioco, si conta quando il giocatore o chi lo minaccia è coperto per più di mezzo secondo; una foto guardata per ogni luogo stretto, tetto, balcone, porta.
- **`seconds_to_rule`**: quanto passa prima che il bot attento veda succedere la regola del gioco (la cosa che nella pagina del gioco lo rende diverso). Oltre 40 secondi si rivede l'inizio.

## Verbi

| verb | test | live |
|---|---|---|
| move | posizione cambia | WASD + screenshot |
| jump | y sale da terra | Space |
| interact | flag / porta | E + prompt HUD visibile |
| pause | timeScale 0 + UI pause | Esc |
| win / fail | flag | schermata dedicata, non “ti svegli” |

Stesso commit: script + test.

**Ogni input della tabella controlli (verbi del GDD, `verbs`) è provato dal percorso vero** (`t.hold`/`t.tap`, l'iniezione di input del motore), non chiamando la funzione: la rotella del mouse **e** i tasti numerici cambiano davvero arma (cambia l'arma attiva, non solo un'animazione), la pausa si apre e si chiude, la ricarica parte dal tasto. Se l'harness non sa produrre un input, è un `engine_gap:` nel gate, mai un input non testato. Motivo: un test che chiama la funzione passa anche quando l'input vero non arriva.

Unity: `run_tests`. Fallback `unity test <project> --mode EditMode --timeout 300 --format json`.
Play Mode input: MCP inject, altrimenti TerminalMCP `window: Unity` + `shot: true`.

Nucleon: un `Content/Scripts/test_<verbo>.lua` per verbo con l'harness `gds_test.lua` ([nucleon/tests.md](nucleon/tests.md)): input vero con `t.hold("W", 1)` / `t.tap("E")` (`SimulateKey` passa da `Settings/Input.lua` e dallo script del pawn), numeri nel messaggio di FAIL. Si lancia con `NC_GDS_TEST=1` nell'ambiente dell'editor e `ncli play-test --seconds 120 --expect "GDS-TEST DONE pass=<n> fail=0" --shot .gds/screenshots/play.png` (si ferma da solo al `DONE`). Build pacchettizzata: `NC_GDS_TEST=1 NC_GDS_TEST_EXIT=1` → exit code 0/3.

Nucleon su Linux senza schermo (cloud, CI): `linux-player.sh run` avvia un server, dove `SimulateKey` risponde ma il tasto non arriva mai al gioco e `ShowUI` dà errore. Per premere tasti veri serve il gioco in una finestra nascosta, senza schermo virtuale. Dalla cartella del gioco, con `PLAYER` = il programma `Nucleon` costruito da `linux-player.sh build`:

```bash
SDL_VIDEO_DRIVER=offscreen EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 GALLIVM_PERF=nopt ALSOFT_DRIVERS=null \
NC_UNATTENDED=1 NC_CRASH_DIALOG=0 NC_BATCH_WINDOW=hidden NC_TEST_BACKGROUND=1 NC_TEST_FIXED_TIME=1 NC_BATCH_WINDOW_SIZE=160x90 \
NC_GDS_TEST=1 NC_GDS_TEST_EXIT=1 "$PLAYER" -nosetup
```

Finestra piccola e illuminazione `classic` nel progetto di prova: le regole si provano in fretta, le foto si fanno a parte con `linux-player.sh shot`. I millisecondi letti così non dicono niente sul gioco vero.

## Feel in scena reale (suite di regressione)

Lezione Buffet Panic! (gate 46 → 49): la "body clearance" del gate 46 spingeva il vassoio nei muri e la pila esplodeva sulle porte. La sim del vassoio è rimasta verde (8/8) perché girava in una scena vuota, senza muri.

- Le sim di "feel" del verbo core girano nella **geometria vera del livello**: porte, muri, angoli, sprint, stop vicino a un muro. Una scena di test vuota non vale come prova.
- Input pilotato e seed fisso; ≥ 6 casi × 8 run; output JSON (Nucleon: `t.feel({...})` → righe `GDS-FEEL {json}` lette da `ncli play-test --grep GDS-FEEL --verbose`).
- Baseline in `.gds/tests/feel-baseline.json` ([template](../templates/feel-baseline.json)), scritta dalla fase feel-baseline.
- **Ogni gate** che tocca fisica, controller, tuning, collider o la scena del livello rilancia la suite e incolla `feel: {"baseline":..., "worse":[...]}`. Un caso peggiore oltre la `tolerance` = **FAIL**, a meno che il proprietario lo approvi: allora riga in `DECISIONI.md`, voce in `approvedRegressions` e baseline aggiornata.
- Un miglioramento si registra solo aggiornando la baseline nello stesso gate.

## Budget di performance (gate)

Il GDD fissa `targetFps`. **La performance si misura dal primo giocabile e a ogni gate, non alla fine**: ogni gate con una scena che si gioca misura il frame nella scena vera (la camminata del livello), con **vsync spento** (Nucleon `NC_D3D12_VSYNC=0`; Unity `QualitySettings.vsyncCount = 0` e `Application.targetFrameRate = -1`: con vsync un frame da 16 ms nasconde il costo vero) e incolla `perf:` nel gate; ogni gate di scena aggiunge anche `scene: {instances, drawCalls, outOfReach}` ([gates.md](gates.md) 26). **Mai chiamare «giocabile» qualcosa senza un tempo di frame.** Nucleon: il **gate del profiler** ([nucleon/perf.md](nucleon/perf.md)): la camminata di `test_perf.lua` (o il percorso `<livello>.benchmark.txt`) registrata in un `.ncprof`, letta con `profile_read` e spiegata con `perf_check`; nel gate la riga `perf:` con FPS medi, ms medi / mediana / p95 / p99 / massimo, GPU e CPU (main, render), il colpevole principale, risoluzione nativa, upscaler e vsync spenti, e il record `.gds/perf/<gate>.perf.json`; ripiego `ncli play-test --fps` / `ncli bench` se gli strumenti del profiler mancano nella build. Due soglie ([optimization.md](optimization.md)): mediana sopra l'85 % di `1000/targetFps` **o** p95 sopra `1000/targetFps` = FAIL salvo ok del proprietario (riga in `DECISIONI.md`). Un difetto del motore trovato qui va nella **inbox del motore** con la riproduzione ([nucleon/core.md](nucleon/core.md) §12), e nel gate solo il percorso (`engine_issues:`). Unity: Profiler/`FrameTimingManager` nella stessa camminata (stesso record, stessi campi: [optimization.md](optimization.md)). Solo su GPU vera: con rendering software (CI, Xvfb, llvmpipe) il numero non vale e il gate lo dice (`perf: skipped: software renderer`). Nucleon limita il dt a 100 ms: un p95 di 100 ms vuol dire "≤ 10 fps", non 100 ms esatti.

## Controllo del look al primo giocabile

Appena la scena e' giocabile, il parent guarda frame veri del gioco dalla camera di gioco (non anteprime di asset) e li confronta con la reference board di stile ([art-direction.md](art-direction.md), [styles.md](styles.md)): se non si riconosce lo stesso gioco, torna a lookdev prima di costruire altro.

## Passeggiata del parent (prima di dire al proprietario «la build si apre»)

I PASS dei worker non bastano: una partita vera in prima persona ha trovato ciò che i test verdi non vedono (cambio arma da un input, arma senza inerzia, frame spesi in zone irraggiungibili). Il **parent stesso**, sulla build che consegna, con input veri e guardando i frame (dietro il lock dell'editor):

1. **cammina** per tutto il percorso giocabile (avanti, laterale, salto/accovacciata se nel GDD) e legge il frame time (`perf:`, vsync spento);
2. **guarda** attorno col mouse: sway visibile, niente clipping, niente zone vuote o rotte;
3. **ogni verbo del GDD**; per un FPS: spara con ogni arma, ricarica, mira (ADS), cambia arma con **ogni** input (rotella e tasti numerici), pausa e ripresa ([genres.md](genres.md) regole FPS);
4. uno screenshot per passo, **letto** (una riga su cosa mostra), tabella passo / input / esito / foto in `.gds/gates/playthrough-NN.md`.

Un passo rosso = niente «apri». Un input che non si riesce a produrre si dice al proprietario (`engine_gap:`), non si salta. Vale dopo ogni gate di iterazione che cambia controlli, armi o livello.

## Telemetria del playtest (kit di playtest, opt-in)

Nucleon: `Content/Scripts/gds_telemetry.lua` (`ncli setup`): registra solo con il consenso del giocatore (`exports.gds_telemetry:SetOptIn(true)` da un prompt al primo avvio o dalle opzioni) o con `NC_GDS_TELEMETRY=1` nelle build dei tester; CSV locale in `Saved/telemetry/` (posizione ogni 2 s, idle, quit, eventi del gioco `exports.gds_telemetry:Log("death", {cause = "spikes"})`). I file tornano a mano (canale scelto al `playtestKit`). `python SKILL/scripts/telemetry_report.py <cartella> --out .gds/playtest/telemetry.md --json .gds/playtest/telemetry.json`: dove si muore e perché, dove si smette, tempo al primo obiettivo, zone mai visitate. Il JSON è "test reale" per game-launch-strategist (mai mescolato con le critiche simulate).

## Catture per store e trailer

Nucleon: `ncli capture plan.json` (harness `gds_capture.lua`) in Play vero: camera (`position`/`lookAt`/`fov`, `follow`), tasti premuti come un giocatore, HUD nascosto, 40 fotogrammi fermi dopo ogni spostamento della camera (`settle`: pelo, lucidi e luce rimbalzata si formano lì; prima si giudicavano al buio), sequenze di frame → GIF (con Pillow). `manifest.json` etichetta ogni file `produced: real-play`. Dall'editor la foto è la vista di gioco (MCP); per le misure da store (1920×1080) `ncli capture plan.json --write-only <cartella del gioco pacchettizzato>` e si avvia il gioco.

## Catture fedeli alle regole

Lezione Buffet Panic! (gate 48 → 50): lo script di cattura teneva fermo il timer (l'HUD nascondeva l'orologio → "bug" fantasma), aggiungeva mance senza piatti, piazzava disturbi a mano contro le regole di estrazione. I tester simulati hanno segnalato problemi che il gioco non aveva.

- Gli helper di screenshot/clip sono **in sola lettura sulle regole**: possono muovere la camera, cambiare modo HUD, mettere in pausa *dopo* lo stato, mai alterare timer, punteggi, economia, spawn o estrazioni.
- Lo stato si prepara con **seed veri o sistemi veri** (giocare fino al momento, `--seed`, debug spawn che passa dalle stesse regole del gioco).
- Ogni cattura ha un'etichetta (in `.gds/captures/<data>/manifest.json` o `.gds/screenshots/000-index.md`): `produced: real-play | seed:<n> | debug-spawn:<rule> | staged:<cosa>`.
- Prima che le catture vadano al playtest, a un focus group o allo store: controllo **"catture vs regole"**, una riga per immagine: HUD coerente (orologio, numeri, quota), eventi possibili con le regole, niente prompt se il modo è `minimal/none`. Una `staged` non va allo store senza ok del proprietario.
- Un "bug" visto solo in una cattura si riproduce in Play prima di aprire un task.

## Cosa espone il gioco per essere giocato da fuori

Dal primo tratto giocabile (idea ripresa dal metodo di mango-gamedev, MIT, [docs/PROVENANCE.md](../PROVENANCE.md)); un gioco che si può giocare solo con una mano umana non si testa due volte uguale.

- **Lo stato come testo**: una funzione, un comando di console o una riga di log (Nucleon: nello stesso formato di `GDS-FEEL`, letta con `ncli play-test --grep`) che dà in JSON dove è il giocatore, cosa tiene, punteggio, tempo, fase. Un test che legge solo numeri non vede una cosa che fluttua o uno schermo rimasto nero: gli screenshot si guardano comunque.
- **Un orologio che lo script comanda**: passo fisso e seme; da un certo punto il gioco avanza solo quando lo script lo fa avanzare, così un test porta il gioco a un momento noto e lo legge lì. I millisecondi che non riempiono un passo si tengono per la chiamata dopo. Stessi input, stessa partita.
- **Un segnale di pronto**, emesso una volta dopo il primo frame davvero disegnato: le misure partono tutte dallo stesso punto.
- **Interruttori da riga di comando** per ciò che serve ai test: seme, punto di partenza, un pilota automatico che percorre un tracciato fisso, la vista di una foto (come già `NC_GDS_TEST=1` e `--seed`).
- Senza finestra i frame girano molto più veloci del gioco: uno script che guida il giocatore si pianifica sul **tempo di gioco** che somma, mai sul numero di frame. Chi gioca al posto del giocatore segue ciò che la scena indica (il percorso segnato), non una linea retta verso l'obiettivo.

## Quando qualcosa non sembra giusto

Quando il proprietario dice che una cosa è innaturale, galleggia o è ridicola, **si confronta con la realtà in numeri prima di toccarla**: lunghezza e rimbalzo di un passo contro una persona alla stessa velocità, una caduta contro la gravità, il tempo di apertura di una porta contro una porta vera, il tempo di un'arma contro il suo riferimento. Gli si dice la causa in una riga, poi si cambia la causa. Un ritocco che lascia la causa dov'è, per lui, è "non è cambiato niente".

## Il proprietario che gioca

- Gioca un tratto **intero**, uguale a quello approvato, mai un pezzo a metà; lo giochiamo prima noi, nello stesso programma e sullo stesso tipo di dispositivo, e lo mostriamo in una foto prima di aprirlo a lui.
- Una riga su cosa la prova deve decidere; se non decide niente di suo, non si chiede.
- I difetti noti si dicono prima; si apre **già pronto** (il gioco sul suo schermo, il suono sul dispositivo da cui ascolta, niente da configurare).
- Dopo la partita si **legge cosa ha fatto** (il log di sessione, la telemetria opt-in) prima di fargli domande.
- Un tratto si rigioca solo per controllare una correzione, mai come giro a vuoto.

## La carta onesta

Ogni consegna che include qualcosa da giocare dice in una riga se una persona l'ha giocato: **«Giocato dal proprietario»**, **«Giocato da noi nel gioco»** (parent o worker con input veri, foto lette: la passeggiata) oppure **«Non ancora giocato da una persona»**. Test verdi e lint 0 non sono "giocato". La riga va nel gate `slice`, nella passeggiata (`playthrough-NN.md`) e nel messaggio al proprietario.

## Report

`.gds/playtest.md` tabella verb / test / result / screenshot / console.
`.gds/screenshots/000-index.md` aggiornato.
Gate: `.gds/gates/13-playtest.md` (con la riga `lint:`).
