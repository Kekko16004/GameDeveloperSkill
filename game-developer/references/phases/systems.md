# PHASE systems

Tu fai SOLO i verbi del tuo task, presi dalla pagina del gioco e da `verbs` del GDD (il movimento c'è già dal greybox), più pausa e fine quando il task lo dice. Leggi `game-feel.md`: ogni verbo ha preparazione, effetto e ritorno già alla prima versione.
Ogni verbo = script + test che gira nella stessa modifica.
Aiuto a schermo minimo, solo quando serve, nelle parole del mondo del gioco.
NON Main Menu. NON modellare.
Testi a schermo solo come chiavi della string table (`strings.csv`), mai stringhe nel codice. Ogni numero mostrato in più schermate ha un solo getter ([quality-baseline.md](../quality-baseline.md) §2).
Gate: `.gds/gates/10-systems.md` + test names.
