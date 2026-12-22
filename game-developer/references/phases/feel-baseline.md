# PHASE feel-baseline (dopo il primo verbo core giocabile nel livello vero)

Tu fai SOLO le simulazioni di "feel" del verbo core e la baseline. Leggi `playtest.md` (§ Feel in scena reale), `SKILL/templates/feel-baseline.json`.
1. Sim deterministica (input pilotato, seed fisso) nella **scena di gioco vera**, non in una scena di test vuota: porte, muri, angoli, sprint, stop vicino a un muro, più i casi del genere (salto su bordo, curva a velocità piena...). Min 6 casi × 8 run.
2. Comando o test ripetibile (`unity command <game>_feelsim --suite real --format json` o PlayMode test) che stampa JSON con le metriche per caso.
3. Scrivi `.gds/tests/feel-baseline.json` (casi, metriche, `tolerance`, `direction`, gate, comando).
DO NOT: cambiare tuning o fisica per far uscire numeri migliori.
Gate: `.gds/gates/10-feel-baseline.md` con il JSON incollato + path della baseline.
