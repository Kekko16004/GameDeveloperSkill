# PHASE lookdev

Tu fai SOLO il look, quello di `.gds/art/IDENTITY.md`: un preset è il punto di partenza, mai il risultato. NON toccare gameplay o interfaccia.

<!-- engine: nucleon -->
`ncli session-stop` → `nc_mat.py auto --project P --catalog .gds/art/kit-catalog.json --style <GDD style> --name <kit>` → `nc_mat.py assign` (materiali + vento delle piante sul livello) → materiali a mano per le superfici del GDD (`nc_mat.py make glass|water|carPaint|skin|neon ...`) → `nc_mat.py check` su ogni shading model nuovo (fallito = `defaultLit` con le stesse texture + riga in `engine_issues:`) → `nc_world.py look` → `serve` → foto dalla camera di gioco.
<!-- /engine -->
<!-- engine: unity unreal godot web -->
1. `unity command gds_lookdev --preset <preset> [--hdri <asset>]` → `applied` contiene `volume` e `camera-post`.
2. `unity command gds_palette --colors "<hex GDD>"` e assegna `Mat_Palette_*` alle shell.
3. `toon: yes`: `GDS.LookDev.ConvertMaterials("Universal Render Pipeline/Lit", "Toon")`; `outline: yes`: `manage_graphics feature_add`.
4. Luci locali: `GDS.VFX.AttachTorches("torch")` per interni; una luce di riempimento sull'obiettivo.
<!-- /engine -->
HDRI (facoltativo): [Poly Haven](https://polyhaven.com/hdris), CC0, 2k, in `<textures>/HDRI/`.
Ordine di lettura e una riga per luce (dove sta, che lavoro fa): `references/staging.md` 1 e 2. Un effetto acceso si dimostra in coppia A/B (Nucleon: `references/nucleon/render.md`).
Prima delle luci: `plastic_check.py --unity Assets` (o i `.glb` della scena) senza righe `PLASTIC`; cura in `references/surfaces.md`.
Foto `.gds/screenshots/035-lookdev.png` con ombre, profondità e atmosfera visibili, accanto alla direzione scelta. Lint 0, 0 errori.
Gate `.gds/gates/08-lookdev.md`: `applied` (Nucleon: uscita di `auto`/`assign`/`check`), preset, PNG, `staging:`, `lint:`, `perf:`.
