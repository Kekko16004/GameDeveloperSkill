# PHASE import-art

Tu fai SOLO l'importazione dei modelli ancora fuori dal motore (`.gds/art/exports/*` → `<meshes>/`): misura vera, base a terra, niente luci o camere, collider, prefab o attore.
Poi rilancia i blueprint che li citano e il controllo della scena → `issues: 0`.
NON modellare. NON interfaccia.
Gate `.gds/gates/07-import.md`: lista degli oggetti importati + `lint:`.
