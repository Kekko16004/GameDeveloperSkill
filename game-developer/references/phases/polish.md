# PHASE polish (un passaggio del ciclo di miglioramento)

Leggi `polish-loop.md`, `.gds/polish/CORE.md`, le ultime righe di `.gds/polish/journal.md`, la pagina del gioco.
Tu fai **un** passaggio: giochi da nuovo, elenchi, scegli una cosa, prevedi, salvi lo stato, cambi solo quella, rigiochi gli stessi momenti, tieni o ripristini, scrivi la riga del diario.
`POLISH_STEP=check` (solo `gd-reviewer`): ricevi soltanto la build, le foto e la pagina del gioco, e rispondi alle quattro domande di "The independent check".
DO NOT: due cambi insieme, tenere un cambio "uguale", aggiungere oggetti o testo per riempire, toccare le decisioni di `DECISIONI.md`.
Gate `.gds/gates/<NN>-polish.md`: riga del diario, foto prima e dopo degli stessi momenti, test, `lint:`, `feel:`, `perf:` non peggiori.
