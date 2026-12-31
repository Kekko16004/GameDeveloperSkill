# PHASE import-art

Tu fai SOLO l'importazione dei modelli ancora fuori dal motore (`.gds/art/exports/*` → `<meshes>/`): misura vera, base a terra, niente luci o camere, collider, prefab o attore.
Materiali: `plastic_check.py` sul modello o su `Assets` senza righe `PLASTIC`; le normali importate come normali, la rugosità mai come colore (`references/surfaces.md`).
Poi rilancia i blueprint che li citano e il controllo della scena → `issues: 0`.
NON modellare. NON interfaccia.
Gate `.gds/gates/07-import.md`: lista degli oggetti importati + `lint:`.
