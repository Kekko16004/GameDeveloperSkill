# Nucleon look and materials (lookdev, art review)

## 8. Look

- **Render profile first** (`property` scope `render_profile`, CLI `NucleonEditor -set <project> render_profile: realistic`): `stylized | balanced | realistic | realisticUltra` sets the bottom layer of every look key; the project, then the level, then Post Process Volumes override it. Pick it from the GDD style, then tune.
- Project lighting `graphics.lighting = "modern"` (Lumen-like GI, reflections, volumetric fog) for stylized/realistic; `classic` for very low-end targets.
- Live edits with the editor open: `lighting_get` / `lighting_set` (the level's `lighting` table, `null` removes a key), `property` scope `lighting` with a layer (`project`, `level`, `*_gameplay`), `weather set` (preset, time of day, wind). World settings belong to the PERSISTENT level (take its lock, core.md §11).
- **Render layers** (MCP `render_layers`, docs/editor/RENDER_LAYERS.md; written, not run when checked): 32 named layers, one per object, a culling mask per camera / reflection capture; use them for editor-only markers, a minimap camera, a cutscene camera that hides the HUD props. Light layers are the lighting channels (spec `renderFlags.lightingChannels`).
- Record `feature_toggles list differs:true` next to every look shot and number: a switch someone left on changes both.
- Post process and sky: the Post Process panel / `lighting` table of the level or `project.ncproject`; sun = the Directional Light flagged `atmosphere_sun`.
- Lookdev preset = a `lighting`+`environment` table written by the lookdev worker into the level (`call entity_modify` on the sun + Project Settings) and a `shot` per preset view; art review as for Unity ([art-direction.md](../art-direction.md)).
- **One effect at a time** (noise, normals, roughness, occlusion, HDRI, soft shadows, puddle reflections, light under the skin, particles, beams, motion blur, grade): [render.md](render.md) says when each is worth it, how it is really switched on, how it goes wrong, and proves it with an A/B pair. Order of reading, lights with a job, camera, replay: [../staging.md](../staging.md).
- **Clean edges, fur and skin: turn these on until the engine has them by default.** Its temporal filter (`aa = "taa"`, native resolution, no upscaler) is held on one sample, so edges stay stepped and fur, whiskers and threads break into square dots.
  - Always: `NC_TAA_FIXED_SAMPLE=0 NC_TAA_STEADY_EDGES=1`. These two do nearly all the work. Hair and fur: `NC_HAIR_ENV=1`; cards with a masked picture also `NC_HAIR_MIPS=1 NC_MASK_MIP_PREMUL=1`. **Leave `NC_HAIR_DITHER` off**: on cards it adds square grain instead of removing it. Animated characters: `NC_SSS_SKINNED=1` (skin), `NC_EYE_V2=1` (adds a dark ring round the iris: leave it out for a soft eye).
  - Where: `ncli --env NC_X=1 …` for the editor and `run-game`; for the player's copy `NC_PACKAGE_GAME_ENV="NC_TAA_FIXED_SAMPLE=0;NC_TAA_STEADY_EDGES=1;…"` in the environment of `exe package` (at most 24 entries; its log says `[nc] package environment`). `.ncproject` does not accept them. Values are `0` or `1`: a word reads as 0.
  - Proof: Lua `FeatureToggles.explain(key).effective`, and an edge at 300 %. The hair and eye ones are read at start only. Write them in the look file and next to every shot; delete them when the engine's default changes.
- Software rendering (CI, Xvfb/llvmpipe): fine to prove that an effect works (`render_check.py`), never for the final colour verdict or a cost. Art review on screenshots from the owner's GPU.


## 8a. Materials: `scripts/nc_mat.py` (the material system of 21 October 2026)
Nucleon has Unreal's shading models as presets of one Substrate-style slab (engine docs `docs/rendering/MATERIAL_SYSTEM.md`,
`MATERIALS.md`): Default Lit, Unlit, Subsurface, Preintegrated Skin, Clear Coat, Subsurface Profile (`.ncsss`), Two Sided Foliage,
Hair, Cloth, Eye, Single Layer Water, Thin Translucent, Glass/Acrylic, Car Paint, Thin Film; plus layers (`layers`, `layerStack`
of `.ncmatfunc` layer functions), World Position Offset / material wind, parallax, triplanar, detail normals, material domains
(post process, sky, fog, decal, light function, volume, UI) and parameter collections (`.ncmpc`). A kit left on its glTF material is
Default Lit everywhere: the lookdev worker gives every surface its model.
- `nc_mat.py auto --project P --catalog .gds/art/kit-catalog.json --style <GDD style> --name <kit>`: every glTF/GLB slot gets a role
  (material and texture names; on an **atlas** texture only the catalog role, never water/glass/emissive guessed from an asset
  name), shared `.ncmat` in `<materials>/Auto/<kit>/` (one per role and texture set: the renderer batches **per material**,
  so few materials = few draws), separate PBR maps packed into ORM (`realistic`), GLB images extracted, and the vegetation wind of
  the plants (`wind = {type = "tree"|"bush"|"grass"}`: weighted by height, the trunk base stays; never on hills, buildings, stumps).
- `nc_mat.py assign --project P --map .gds/art/materials/<kit>.map.json` (editor CLOSED, `session-stop` first): `materials` and `wind` on the
  level's model entities. Run it after every `build --save` that placed kit pieces (the MCP `entity_add` has no materials field).
- `nc_mat.py make <role> OUT.ncmat [--texture T] [--set k=v]` for one surface: `glass`, `frosted`, `ice`, `crystal`, `stained`,
  `water`/`ocean`/`pool`/`swamp` (Single Layer Water, the engine's Ocean/Lake/Pool/Swamp numbers), `carPaint`, `lacquer`, `painted`,
  `cloth`, `velvet`, `skin`, `wax`, `jade`, `marble`, `hair`, `eye`, `neon`, `screen`, `holo`, `film`, `foliage`, `grass`... (`presets`
  lists them with their keys). Big water surfaces stay the Water entity (its own pass); the material is for ponds, pools, troughs.
- `nc_mat.py check --project P --editor NucleonEditor <files>`: every NEW shading model is "written and built, never run" in the engine:
  the check renders the Material document with models on and with `NC_MATERIAL_MODELS=0` (on the hidden desktop), and fails a black, flat or unchanged preview. The D3D12 editor draws the big preview blank in a window shot (engine notes D3): the check then measures the strip of model spheres under it, so a pass means "the models render", not "this material looks right": look at the PNG.
  A failing model goes to the engine notes (`docs/NUCLEON-ENGINE-NOTES.md`) and the material falls back to `defaultLit` with the
  same textures: never ship a surface nobody saw.
- A material replaces the slot completely (textures too): `auto` copies the glTF's maps; a hand-made `.ncmat` must name its maps.
- Triplanar / parallax replace or displace the mesh UVs: only on tileable sets, never on a kit atlas.

Material graph nodes added on 2026-10-29 (engine docs `MATERIAL_GRAPH.md`): Two Sided Sign, Shadow Pass Switch, Per Instance Random (variation per instance of an `instances` entity without a texture), Scene Color, Distance To Nearest Surface. Post Process materials (domain `postProcess`) are applied by a Post Process Volume `blendables` list or by the level's Post Process panel.

Texture generate (materiali senza set CC0): solo se il proprietario ha consentito la generazione e ha un provider (`nmodeller provider list`, `nmodeller models`; regista chiede una volta, automatico usa il predefinito o ripiega su CC0 o procedurale). Prompt sempre dall'alto, luce piatta, tileable; mappe con `nmodeller texgen "PROMPT" --tileable --maps normal,height,rough,ao,orm --out FILE.png`, controllate sulla sfera. Per il motore: lati multipli di 4, normali +Y, ORM (R AO, G rugosità, B metallo), tutte le mappe nel `.ncmat`. Dettagli: [asset-contract.md](../asset-contract.md).
