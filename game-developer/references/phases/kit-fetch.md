# PHASE kit-fetch (solo `kit: free` o la parte gratuita di `mixed`)

Tu fai SOLO download + catalogo dei pack della famiglia GDD.
Leggi `cc0-sources.md`, `art-pipeline.md`, `gds-editor.md`. Esegui:

```
powershell -File SKILL/scripts/fetch-cc0-kits.ps1 -ProjectPath PROJECT -Genre <medieval|dungeon|scifi|city|pirate|interior|prototype|nature|characters|vfx>
```

Se `GDD assetStore: yes` e famiglia = Synty: apri Package Manager > My Assets (TerminalMCP browser se serve) e importa POLYGON Starter Pack in `<meshes>/AssetStore/`.
Copia i modelli usati in `<meshes>/Kits/<family>/` (FBX o glTF, non entrambi). Poi:
`unity command gds_catalog --folder <meshes>/Kits/<family>/<pack>` → se `notes` dice che la scala non è metrica: `unity command gds_kit_scale --folder <kit> --scale <suggestedScale>` UNA volta (è relativo) e rifai il catalogo finché `scale looks metric`. Colori fuori palette GDD: `gds_recolor` per ogni materiale in `materials` del catalogo.
**Un kit gratuito non resta com'è**: palette, materiali e proporzioni si portano a `IDENTITY.md`, e l'oggetto simbolo del luogo e quelli che si toccano si fanno su misura (`hero-asset`).
NON importare in scena. NON mischiare due famiglie. NON scaricare Quaternius Pro/Source né Sloyd.
Gate: `.gds/art/cc0/` con almeno un pack + `.gds/art/kit-catalog.json` con `count > 0` + `.gds/gates/07-kit-fetch.md` (incolla `suggestedModule` e `notes`).
