# PHASE art-review (dopo lookdev e dopo juice)

Tu fai SOLO la valutazione estetica. Non hai fatto tu quest'arte. Leggi `art-direction.md`, `.gds/art/IDENTITY.md`, `.gds/art/reference/BOARD.md`. Non modifichi la scena.
1. `unity command gds_sheet --prefix .gds/screenshots/review/<fase>` (Unreal: `gds_ue.shot`).
2. Read di ogni PNG + board. Legno, pietra, intonaco o stoffa con una macchia di luce liscia che nessuna grana rompe = plastica = FAIL (`surfaces.md`). Punteggio R1-R7 con una riga di evidenza ciascuno.
3. Le due domande di `art-direction.md`: **quale gioco è questo?** e quali delle sei regole sono rispettate. "Potrebbe essere qualunque gioco" = FAIL.
4. Media ≥ 4, nessun voto < 3 e risposte buone → PASS. Altrimenti fix list su file di spec (world JSON, blueprint, preset, VFX), mai "sistemo la scena".
Gate: `.gds/gates/15-art-review.md`. Il parent rilancia le fasi citate nella fix list, poi di nuovo art-review (max 2 giri, poi riporta i voti all'utente).
