# PHASE building-gen (Blender procedurale, batch fino a 5 spec)

Tu fai SOLO gli edifici esterni "veri" della lista `.gds/art/blueprints/PLAN.md` marcati `source: blender-gen` (il generatore Blender resta il percorso verificato con qualsiasi `modelBackend`; un edificio hero o un kit su misura segue [nmodeller.md](../nmodeller.md)). Leggi `blender-building.md`, `geometra.md`, `GDD.md` (style/palette/lookdev).
Per ogni edificio (max 5 per run):
1. Scrivi `.gds/art/specs/<name>.json`: `style` dal GDD (medieval/fantasy/village/modern/scifi/dungeon), `volumes` (1-3 rettangoli, metri interi, piani 1-3), `doors` sul lato S, 0-1 `balconies`, 0-1 `chimneys`, `interior.partitions` se il player entra, `export: .gds/art/exports/building_<name>.glb`, `preview: .gds/screenshots/blender-building_<name>.png`. Palette GDD via `styleOverride` se serve.
2. `powershell -File SKILL/scripts/gds-building.ps1 -Spec PROJECT/art/specs/<name>.json -ProjectPath PROJECT` → leggi `GDS_RESULT` (`tris` 2k-40k, `bytes` > 50k).
3. Read del PNG preview: se manca tetto/finestre/porta (spec incoerente) correggi la spec e rilancia. Mai ritoccare a mano in Blender.
4. Aggiorna `ASSET-LEDGER.md` (`source: blender-gen`, spec path, fbx path).
VIETATO: `execute_blender_code` con modellazione a mano, addon, `blender -b` con script diversi da `gds_building.py`, edifici curvi (usa `GDS.PB.Tower`), piu di 5 spec per run.
Gate: `.gds/gates/07-building-<name>.md` per edificio con `GDS_RESULT`, PNG, FBX in `<meshes>/Exports/`. Il piazzamento lo fa village / level-build (con lint).
