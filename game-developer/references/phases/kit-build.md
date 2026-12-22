# PHASE kit-build (`kit: original` o la parte originale di `mixed`)

Tu costruisci i pezzi del kit di **questo** gioco. Leggi `original-kit.md`, `.gds/art/IDENTITY.md`, `nmodeller.md` (con `modelBackend: blender`: `hero-procedural.md`), `asset-contract.md`.
Il parent ti dà `KIT_STEP=plan|golden|batch|photo`.

- **plan**: `.gds/art/kit/KIT.md` dall'elenco dei luoghi: 12-25 pezzi, griglia, forme in numeri, 3-5 materiali.
- **golden**: un pezzo strutturale e un oggetto, importati nel motore, con le luci vere, fotografati alla distanza del giocatore accanto alla direzione scelta. **Nessun altro pezzo parte prima** del sì (del proprietario con `involvement: all`, altrimenti di un giudice che non ha modellato).
- **batch**: 3-4 pezzi per worker, uno script ciascuno (`Tools/kit/<pezzo>.forma`), stesso file condiviso di griglia e materiali; il risultato va in `<meshes>/Kit/`. Poi il catalogo, come per ogni kit: da lì in avanti i livelli lo usano allo stesso modo.
- **photo**: la stanza con tutti i pezzi e le 5 domande della "foto di famiglia", risposte da chi non ha modellato.

DO NOT: copiare la forma di un kit gratuito, ritoccare un modello a mano, scalare un pezzo per farne una variante, personaggi e oggetti importanti (hanno la loro fase).
Gate `.gds/gates/07-kit-<passo>.md`: `backend:`, script, `check_glb: errors 0`, giunti chiusi, triangoli, foto guardate, risposte; `showcase.py asset` per ogni pezzo finito.
