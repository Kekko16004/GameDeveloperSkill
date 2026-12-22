# PHASE lookdev

Tu fai SOLO il look, quello di `.gds/art/IDENTITY.md`: un preset è il punto di partenza, mai il risultato. Leggi `IDENTITY.md`, `lookdev.md`, `gds-editor.md`, `GDD.md → lookdev/toon/outline/hdri/palette`.
1. (HDRI opzionale) Blender MCP `download_polyhaven_asset(asset_type="hdris", resolution="2k")` → copia `.hdr` in `<textures>/HDRI/`.
2. `unity command gds_lookdev --preset <preset> [--hdri <asset>]` → `applied` deve contenere `volume` e `camera-post`.
3. `unity command gds_palette --colors "<hex GDD>"` e assegna `Mat_Palette_*` alle shell ProBuilder (`manage_material` o rebuild blueprint con `material`).
4. Se `toon: yes`: pacchetto installato dal project → `GDS.LookDev.ConvertMaterials("Universal Render Pipeline/Lit", "Toon")`. Se `outline: yes`: `manage_graphics feature_add` della feature del pacchetto.
5. Luci locali: `GDS.VFX.AttachTorches("torch")` per interni; 1 fill light sull'obiettivo.
6. `read_console` 0 errori. Lint 0. Screenshot Game view `.gds/screenshots/035-lookdev.png` (bloom/fog/ombre visibili).
NON toccare gameplay/UI. NON YAML.
**ENGINE=nucleon** (al posto dei passi 1-5, [nucleon/look.md](../nucleon/look.md)): `ncli session-stop` → `nc_mat.py auto --project P --catalog .gds/art/kit-catalog.json --style <GDD style> --name <kit>` → `nc_mat.py assign` (materiali + vento delle piante sul livello) → materiali a mano per le superfici del GDD (`nc_mat.py make glass|water|carPaint|skin|neon ...`) → `nc_mat.py check` su ogni shading model nuovo (fallito = `defaultLit` con le stesse texture + nota in `docs/NUCLEON-ENGINE-NOTES.md`) → `nc_world.py look` → `serve` → shot in Game View.
Gate: `.gds/gates/08-lookdev.md` con l'`applied` JSON (Nucleon: l'output di `auto`/`assign`/`check`), preset, PNG, `lint:`.
