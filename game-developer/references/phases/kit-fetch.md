# PHASE kit-fetch (solo `kit: free` o la parte gratuita di `mixed`)

Tu fai SOLO download + catalogo dei pacchetti della famiglia del GDD. NON importare in scena, NON mischiare due famiglie, NON scaricare Quaternius Pro/Source né Sloyd.

1. `powershell -File SKILL/scripts/fetch-cc0-kits.ps1 -ProjectPath PROJECT -Genre <medieval|dungeon|scifi|city|pirate|interior|prototype|nature|characters|vfx>` (senza PowerShell: i link della guida).
2. Copia i modelli usati in `<meshes>/Kits/<family>/` (un solo formato).
<!-- engine: nucleon -->
3. `python SKILL/scripts/nc_gds.py catalog <meshes>/Kits/<family> --project . --out .gds/art/kit-catalog.json`; kit in miniatura → `kitScale` nella spec, una volta sola.
<!-- /engine -->
<!-- engine: unity unreal godot web -->
3. `unity command gds_catalog --folder …`; se `notes` dice che la scala non è metrica, `gds_kit_scale --scale <suggestedScale>` UNA volta e rifai il catalogo finché `scale looks metric`. Colori: `gds_recolor` per ogni materiale in `materials`. `assetStore: yes` con Synty: POLYGON Starter Pack da My Assets in `<meshes>/AssetStore/`.
<!-- /engine -->
4. **Un kit gratuito non resta com'è**: palette, materiali e proporzioni si portano a `IDENTITY.md`; l'oggetto simbolo del luogo e quelli che si toccano si fanno su misura (`hero-asset`).

Gate `.gds/gates/07-kit-fetch.md`: `.gds/art/cc0/` con almeno un pacchetto, `.gds/art/kit-catalog.json` con `count > 0`, `suggestedModule` e `notes`, licenze nel ledger.
