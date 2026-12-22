# World generation — `GDS.World`

One seeded JSON → a whole world in one call. Same seed + same spec = same world, so a worker fixes the **spec** and rebuilds; it never patches the scene by hand. The commands below are Unity's; **Nucleon** (the default engine) has its own routes: section "Nucleon" below. Worker: `gd-level-designer` ([specialists.md](specialists.md)).

```
unity command gds_world --spec .gds/art/world/<name>.json            # CLI (primary)
unity command eval "return GDS.World.BuildFromFile(\".gds/art/world/<name>.json\");"
execute_code: return GDS.World.BuildFromFile(".gds/art/world/<name>.json");   # CoplayDev fallback
```

Result (also written to `.gds/lint/world-<name>.json`): `status`, `rooms`, `cells`, `scattered`, `props`, `chunks`, `water`, `spawn`, `goal`, `villages`, `warnings`. `PlayerSpawn` (and `spawn_goal` for dungeon/cave) are placed; an existing `Player` is moved to the spawn.

Examples ship in `templates/world/` and are copied to `.gds/art/world/example_*.json` by `install-gds-editor.ps1`.

## Which mode

| GDD world (`world`) | mode | Notes |
|---|---|---|
| Open nature, hills, mountains, survival, exploration | `terrain` | Unity Terrain: warped fBm + ridged mountains + thermal erosion, height/slope layers, water, kit scatter |
| Island, archipelago, coast | `island` | `terrain` + radial falloff into the sea (`seaLevel` auto 0.12) |
| Village / town in a landscape | `terrain` + `flat[].village` | Flat spot + `GDS.Village` on top (village terrain disabled automatically) |
| Dungeon, crypt, roguelite floors, base interiors | `dungeon` | Rooms + corridors on a grid; kit tiles (`floorFile`/`wallFile`) or merged meshes; `.gds/art/world/<name>.layout.json` with room centres for enemies/loot |
| Cave, mine, grotto | `cave` | Cellular automata, largest region kept, jittered organic walls, optional ceiling |
| Minecraft-like, destructible, building game | `voxel` | `GDS.VoxelWorld` runtime: chunks, greedy meshing, caves, trees, water, streaming, `VoxelInteractor` dig/place |
| Hand-authored level (arena, house, street) | — | Not world-gen: `GDS.LevelBuilder` blueprints |

Worlds and blueprints compose: build the world first, then level-build blueprints with `origin` on a flat spot, then `GDS.SceneLint`.

## Schema

```jsonc
{
  "name": "Overworld", "mode": "terrain|island|dungeon|cave|voxel", "seed": 42, "spawn": true,
  "terrain": {                     // terrain + island
    "size": 400, "height": 60, "resolution": 513,   // metres; heightmap 2^n+1
    "scale": 0.006, "octaves": 5, "warp": 1.5,      // lower scale = bigger features; warp 0-3 = organic coasts/valleys
    "mountains": 0.45, "erosion": 20,               // ridged peaks weight; thermal erosion iterations
    "seaLevel": 0.12, "islandFalloff": 0.55,        // 0..1 of height; 0 = no water
    "flat": [ { "x": 0, "z": 0, "r": 35, "village": ".gds/art/blueprints/village_a.json" } ]
  },
  "layers": [                      // later layers override earlier ones; texture = Poly Haven PBR if you have it
    { "name": "sand", "color": "#D6C38E", "maxHeight": 0.15 },
    { "name": "grass", "color": "#6B8E4E", "maxSlope": 28, "texture": "<textures>/Terrain/grass_diff.png", "normal": "...", "tile": 8 },
    { "name": "rock", "color": "#7D7872", "minSlope": 28 },
    { "name": "snow", "color": "#EEF1F4", "minHeight": 0.82 }
  ],
  "scatter": [                     // names from .gds/art/kit-catalog.json
    { "file": "tree_pineRoundA", "count": 250, "minHeight": 0.16, "maxHeight": 0.7, "maxSlope": 25,
      "minDist": 5, "clusters": 0.5, "scaleMin": 0.85, "scaleMax": 1.25, "collider": "trunk|box|convex|mesh|none", "alignToSlope": false }
  ],
  "grid": {                        // dungeon + cave
    "cell": 4, "wallHeight": 4, "width": 26, "depth": 26,
    "rooms": 9, "minRoom": 3, "maxRoom": 6, "corridorWidth": 1,       // dungeon
    "fill": 0.46, "smooth": 5, "jitter": 0.7,                           // cave
    "floorFile": "floor_tile", "wallFile": "wall", "floorMaterial": "", "wallMaterial": "",
    "floorColor": "#4E4945", "wallColor": "#6A635C", "ceiling": false,
    "wallProps": [ { "file": "torch_wall", "every": 5 } ],
    "roomProps": [ { "file": "chest", "perRoom": 1, "collider": "box" } ]
  },
  "voxel": {
    "chunkSize": 16, "height": 64, "baseHeight": 20, "heightAmp": 20, "scale": 0.018, "octaves": 4, "mountains": 0.55,
    "seaLevel": 17, "snowLine": 44, "caves": true, "caveThreshold": 0.64, "treeChance": 0.012,
    "viewRadiusChunks": 5, "editorRadiusChunks": 3, "stream": true, "interact": true,
    "palette": ["", "#6AAA4A", "#866043"]          // optional hex per Block id (Air, Grass, Dirt, Stone, Sand, Water, Wood, Leaves, Snow, Gravel, Planks, Brick)
  }
}
```

## Rules

- **Kit dungeon**: set `cell` to the kit module size from `.gds/art/kit-catalog.json` (`suggestedModule`), then `floorFile`/`wallFile`. Without them the builder makes merged meshes with palette materials (fine for toon/low-poly greybox, not for the final look of a kit-family game).
- **Scatter only where the player can go** (reachable area plus the sight lines next to it); beyond it, cheap silhouettes ([level-builder.md](level-builder.md) Rules, [gates.md](gates.md) item 26).
- **Scatter before props**: world scatter is the vegetation layer; hero props and buildings come later from blueprints.
- **Fog scales itself**: `GDS.LookDev.Apply` thins fog on terrains > 150 m, so run lookdev after the world.
- **Dark worlds need light**: `dungeon`/`cave` + `dungeon-torch` without `wallProps` torches (or `GDS.VFX.AttachTorches`) is a black screen = FAIL at the art review.
- **Voxel**: the VoxelWorld streams around `target` (the Player) at runtime; in the editor it bakes `editorRadiusChunks` for .gds/screenshots/lint. Game systems use `world.SetBlock`, `world.GetBlock`, `world.RaycastBlock`, `world.SpawnPoint`. Hotbar keys 1-9 in `VoxelInteractor`. Up to 16 block types (palette texture 16x4).
- Gate: `status: PASS`, `warnings` reviewed (missing kit names = fix the spec), `gds_lint` → `issues: 0`, `gds_sheet` screenshots.

## Nucleon (default engine)

Pick the route from the GDD world (`world`). Every route is seeded: same recipe + seed + size = same world, so the worker fixes the data and generates again.

| GDD world | Nucleon route | Then |
|---|---|---|
| Open nature, hills, forest, highlands, island | **Procedural World component** (`environment.worldgen`, docs/editor/WORLDGEN.md, manual `procedural-world.md`): presets `Temperate Hills`, `Temperate Biomes` (meadow / forest / alpine), `Cartoon Isles`, `Rocky Highlands`; biomes by height, slope and moisture; props through Procedural Placement; one undo step; up to about 1025 x 1025 vertices | buildings by blueprint on flat areas, `lint --play`, shots |
| Caves, mines, tunnels under a terrain | `landscape` `terraform` (dig / fill / tunnel with profiles round, arched, flat floor, rectangle; material sets for floor / walls / ceiling; `terraform_lights`), tunnels that start on a mesh opening (`terraform_portal`, `terraform_from_mesh`; Feature Toggle `NC_TUNNEL_FROM_MESH`, default off) | `scene:refreshTerraformCollision` is automatic in the editor; `lint --play` walks the floor |
| Dungeon, crypt, cave grid, village | `nc_world.py build` (+ `ncli build _world_<name>.json`) as before ([nucleon/spec.md](nucleon/spec.md) §4b) | the `layout.json` for the systems |
| Big world in areas | persistent level + one sublevel per area, each generated / built by its own worker in its own editor ([nucleon/core.md](nucleon/core.md) §11) | world-assembly lists them, streaming by volume or distance |

**Procedural World, step by step** (tools written on 30 Nov 2026, not yet run by the engine team: if `worldgen presets` fails or `generate` makes nothing, fall back to `nc_world.py` and file an inbox bug):
1. `entity_add` an empty object (or the terrain), `component add {entity, type: "environment.worldgen"}`, `property set` scope component: `recipe` (`preset:<id>` or `Content/WorldGen/<name>.ncworld`), `kit` (`preset:stylized_temperate` or a project `.ncworldkit`), `seed`, `width`, `length`, `height`. CLI: `NucleonEditor -component add <project> --level L --entity World --type environment.worldgen --properties '{"recipe":"preset:temperate_biomes"}'`.
2. `worldgen preview {entity, grid: 64}`: height range, paint share per role, biome shares, what the kit lacks (nothing is written). Fix the recipe / kit until the kit lacks nothing.
3. `worldgen generate {entity, seed, wait: true}` (or `ncli worldgen generate ...`, or `NucleonEditor -worldgen generate <project> --level L --entity World --seed 42`, which also saves). The answer has fingerprints (`#XXXXXXXX`): the same fingerprint = the same world; write it in the gate.
4. Own the result as data: `Save Recipe` / `Save Kit` copies (`Content/WorldGen/*.ncworld`, `*.ncworldkit`, JSON, git-diffable); reference numbers from `.gds/art/reference/BOARD.md` go into the recipe (`world.height`, stage `scale`, prop `density`, `spacing`). Hand sculpting goes in an edit layer of its own, never in `WorldGen` (the next Generate rewrites that layer).
5. Limits to plan around: at most 8 paint layers per terrain; props do not avoid what already stands there (place buildings after generating, or delete the few trees on them); no realistic preset (photographic ground and trees are the game's own kit).

## Unreal

Realistic worlds on Unreal ([unreal-loop.md](unreal-loop.md)): Landscape + PCG graphs + Megascans. The `GDS.World` spec at the top is Unity-only; Nucleon has its own routes above.
