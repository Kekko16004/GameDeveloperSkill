# PHASE import-art

Tu fai SOLO import GLB/FBX ancora fuori da Unity (`.gds/art/exports/*` → `<meshes>/Exports/`), strip luci/camere, collider, prefab.
Poi rilancia i blueprint che li citano (`GDS.LevelBuilder.BuildFromFile`) e lint 0.
NON modellare. NON UI.
Gate: `.gds/gates/07-import.md` con lista prefab + `lint:`.
