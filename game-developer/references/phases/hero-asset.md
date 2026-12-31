# PHASE hero-asset (batch fino a 3)

Tu fai SOLO gli hero asset `$ASSET_ID_1..3` del ledger (oggetti unici che il kit non ha).

1. Con **master-modeller** installata: scrivi la richiesta (`asset_contract.py request`), segui la sua `SKILL.md` nella cartella `.gds/art/mm/$ASSET_ID/`, chiudi con la consegna. Senza: il percorso di `nmodeller.md`, stesso gate.
2. Script `Tools/$ASSET_ID.forma`, render accanto al riferimento, differenze scritte, correzioni finché ne sai nominare una che si vede.
3. `plastic_check.py` sul `.glb` senza righe `PLASTIC` (`surfaces.md`); `stand_check.py` senza `FALLS` se si regge da solo. Import nel motore, foto con le luci vere alla distanza del giocatore, ricevuta (`asset_contract.py receipt`), riga del ledger.
4. Aggiungi l'oggetto ai `props` del blueprint giusto e rilancia build e lint (se il file non è ancora in `<meshes>/` lo fa import-art).

Modello di libreria o generato **solo** se il GDD lo permette (`fill:`, `gen3d:`, budget): scarica, poi `library_model.py` ([cc0-sources.md](../cc0-sources.md)).
VIETATO: ritoccare il GLB, uno script che non ricostruisce lo stesso asset, un operatore usato senza averlo provato, cubi, muri e pavimenti, sforare il budget.
Gate: `.gds/gates/07-hero-$ASSET_ID.md`, voci in [nmodeller.md](../nmodeller.md) "Il gate".
