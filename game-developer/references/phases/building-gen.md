# PHASE building-gen (batch fino a 5 edifici)

Tu fai SOLO gli edifici esterni di `.gds/art/blueprints/PLAN.md` marcati `source: native`. Stile e palette da `IDENTITY.md`.

1. `Tools/buildings/<name>.forma`: casa intera con `building(..)`, cambiata prima con le parole (stile, tetto, pendenza, finestre, altezza), poi con i pezzi del kit del gioco (travi, balconi, scale, abbaini, insegna). Se il kit non li ha ancora, modellali una volta sola e registrali nel kit.
2. Render dalla strada e a tre quarti con `--scene`; leggi l'immagine. Una casa uguale alla vicina, o senza niente di questo gioco, non passa.
3. Export, `check-glb`, import, riga del ledger (`source: procedural (Tools/buildings/<name>.forma)`).

VIETATO: ritoccare il GLB, edifici tutti uguali con altri colori, più di 5 per run.
Gate: `.gds/gates/07-building-<name>.md`. Il piazzamento lo fa village / level-build, con lint.
