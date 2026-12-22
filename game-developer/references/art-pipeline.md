# Art pipeline: which tool makes which object

The owner's `kit:` answer comes first: `original` = the family of pieces made for this game ([original-kit.md](original-kit.md)) takes the place of the free kit everywhere below, with the same catalog and the same blueprints; `mixed` = original up close, free in the background; `free` = one free family, repainted, with the landmark and the interactive objects made by us.

AI `execute_blender_code` modelling is banned (hero props are built by a script run with `blender -b`, [hero-procedural.md](hero-procedural.md): that is allowed and is the default). It drifts, floats pivots, leaks light. Hand-placing 40 kit walls via MCP calls never finishes either. A playable slice uses pieces that already exist, assembled by `GDS.LevelBuilder` from a JSON blueprint ([level-builder.md](level-builder.md)), then lit by `GDS.LookDev` ([lookdev.md](lookdev.md)).

## Rank (first that fits)

| Rank | Tool | Cost | Use for | Never for |
|---|---|---|---|---|
| **1** | **Blender building generator** (`gds-building.ps1`, spec JSON) | $0, seconds | Every exterior building that must look finished: houses, inns, tower-houses, shops, sheds | Curved towers (PB), furniture (kits) |
| **0** | **Original kit** (`kit-build`, `kit: original\|mixed`) via the same blueprints | $0, longer | Structure, props that fill, landmark pieces: everything the player sees up close | Characters, one-off heroes (they have their own phase) |
| **1b** | **Free kit family** (Kenney zips / KayKit / Quaternius Standard / Synty Starter if `assetStore`) via blueprint `mode: kit` + `attach` | $0 | Buildings in the kit's own style, furniture, props, fences, lanterns, trees, rocks | Mixing families in one room; left as downloaded |
| **2** | **ProBuilder** via `GDS.PB` / blueprint `mode: probuilder` + palette material | $0 | Rooms, corridors, towers, stairs, arches, collision shell when the kit has no walls | Hero props, characters |
| **2b** | **Procedural hero script** (`Tools/<asset>_build.py` + `scripts/blender/hero_kit.py`, `blender -b`) | $0, seconds | Every unique hero prop from a reference: badges, clocks, furniture pieces, machines, signs, weapons, statues of objects | Characters, animals, faces |
| **2c** | **NModeller** (`.forma` / CLI sessions, `--profile nucleon`, `check-glb`; GDD D5 `nmodeller` or `auto`) | $0, seconds | Same jobs as 2b where the probe finds the operators, plus custom kits and characters of a body it can sculpt and rig ([nmodeller.md](nmodeller.md)); `master-modeller` for hero / reference / style / kit / character | Hair strands, cloth simulation, cinematic renders (Blender) |
| **3** | **Poly Pizza / Poly Haven models / Sketchfab CC0** (Blender MCP, sanitize, export) | $0 | Characters / organic props a script cannot reach; normalize to Geometra metres | Levels, dioramas, 50k scans next to Kenney |
| **4** | **gen3d tier from GDD `gen3d`, D7** (Modly local / Meshy / Tripo / Hyper3D) | $0 local or credits | ≤ `gen3dMaxAssets` unique hero props | Modular pieces, anything a kit has |
| **X** | bpy modelling by MCP calls, Sloyd, Blockbench, Dust3D, Unity primitives after greybox | — | — | Default path |

## Beta-ready checklist (enforced by SceneLint + LookDev, not by eye)

1. Scale 1u = 1m (`GDS.KitCatalog` reports; `SetImportScale` once per kit folder).
2. Pivot irrelevant: builder aligns by bounds. Lint flags anything > 2 cm buried / > 5 cm floating.
3. Box/Capsule collider on every prop (builder adds; lint flags).
4. No cameras/lights in the file (`Common.Spawn` strips).
5. Snap 1m / 2m / 4m for env via blueprint cells. Props may sit off-grid.
6. **One family** per slice. Hero CC0 props may dress it if low-poly and palette-matched.
7. Lookdev applied (Volume, fog, sun, skybox) before any UI/playtest screenshot.
8. Materials: URP/Lit or toon; no Standard/Legacy (lint flags `nonUrpShader`), no pink.

## Per-genre default

| GDD | Family (fetch-cc0-kits.ps1 -Genre) | Extras | Lookdev preset |
|---|---|---|---|
| Medieval / village | Kenney Castle + Furniture + Nature (`medieval`); or KayKit Medieval Hex; or Quaternius Medieval Village Standard | KayKit Adventurers (`characters`) | `stylized-day` / `stylized-sunset` |
| Dungeon | Kenney Modular Dungeon + Mini Dungeon (`dungeon`); or KayKit Dungeon Remastered | KayKit Skeletons | `dungeon-torch` |
| Sci-fi / space | Kenney Modular Space (`scifi`); KayKit Space Base; Quaternius Sci-Fi Standard | Kenney Animated Protagonists | `scifi-cold` |
| City | Kenney City Suburban (`city`); Quaternius Downtown Standard | Kenney Animated Survivors | `stylized-day` / `night-moon` |
| Pirate | Kenney Pirate (`pirate`) + Nature | Kenney Animated Retro | `stylized-sunset` |
| Interior | Kenney Furniture (`interior`); KayKit Furniture Bits | — | `pastel-bright` / `dungeon-torch` |
| Nature extra | Kenney Nature Kit (`nature`); Quaternius Stylized Nature Standard | — | — |
| Any stylized (`assetStore` yes) | Synty POLYGON Starter Pack | Cartoon FX Free | any |

Fetch: `scripts/fetch-cc0-kits.ps1`. If `paths.kenneyAllInOne` exists, copy from that folder instead of re-downloading zips.

## Worker routing

The list of models comes from the GDD `## Assets` table. Right after it is made, before any modelling, the parent writes the asset reference sheet, `.gds/art/ASSET_REFS.html`, one card per model with its reference ([asset-refs.md](asset-refs.md): director shows it and asks once, autonomous records it and goes freehand). Every hero, vehicle, building, weapon or character also passes the acceptance gates of [asset-contract.md](asset-contract.md) (no floating parts, silhouette against a real reference, detail critic).

```
GDD asset row
  ├─ exterior building             → building-gen (Blender spec → FBX), placed by village or as a blueprint prop
  ├─ settlement / outdoor map      → village (roads, plaza, lots, terrain, forest)
  ├─ interior / dungeon / area     → level-build (blueprint: shell + partitions + interior props + attach)
  ├─ pieces of the game's own kit   → kit-build (plan → golden pair → batches → family photo), then blueprints
  ├─ prop in kit                   → row in a blueprint `props` list
  ├─ prop missing in kit           → hero-asset (backend of D5: Blender script or NModeller session, see nmodeller.md; procedural script first; organic: Poly Pizza → Poly Haven → Sketchfab → gen3d tier) then `props` row
  ├─ character                     → characters (KayKit / Kenney / Quaternius UAL)
  ├─ trees / rocks / clutter       → blueprint `scatter`
  └─ voxel GDD                     → voxel worker
```

Do not spawn hero-asset for a Kenney crate. Do not `execute_blender_code` a mesh. Do not `manage_gameobject` a wall.

## Slice evidence

≥ 2 blueprints (`.gds/art/blueprints/*.json` + `.gds/lint/build-*.json` PASS) + hero rows in ledger with `.gds/screenshots/blender-$ID.png` + `.gds/lint/scene-lint.json` `issues: 0` + `.gds/screenshots/035-lookdev.png`.
