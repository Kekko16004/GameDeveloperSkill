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
- **Clean edges are on since engine commit `f4cc298`** (30 December 2026); fur, eye and skin switches are still off. Set them once in `.ncproject`, top level, `featureToggles = { NC_HAIR_ENV = true }`: hair and fur `NC_HAIR_ENV`, cards with a masked picture also `NC_MASK_MIP_PREMUL`, animated characters `NC_SSS_SKINNED`. **Leave `NC_HAIR_DITHER` off**: on cards it adds square grain. An older engine ignores the block and shows stepped edges and fur in square dots: `ncli --env NC_TAA_FIXED_SAMPLE=0 --env NC_TAA_STEADY_EDGES=1 …`. Details and proof: [render.md](render.md) "Engine switches".
- **No graphics card** (CI, a cloud machine, llvmpipe): good for shapes, composition, light and materials, and to prove that an effect works (`render_check.py`). Never for speed, smoothness or the final verdict: those need the owner's GPU, and the report says which pictures came from where. On Linux `ENGINE/tools/build/linux-player.sh` is enough for the whole loop: `run GAME` plays it with no picture (rules, physics, clips), `shot GAME out.png [frame]` draws one frame; `NC_BATCH_WINDOW_SIZE=1920x1080` sets its size and `NC_TEST_FIXED_TIME=1` makes it repeatable. One engine at a time under 16 GB of memory.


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
- **Parallax occlusion mapping: always ask the question.** Walls, floors, paving, roofs, bark, rubble and carved panels seen from less than about 5 m look painted without depth. For every such surface write in the material list either the height map or the reason why not:
  `heightTexture = "Textures/wall_h.png", heightScale = 0.03, heightReference = 1, parallaxSteps = 24, parallaxShadow = 1` (R, 1 = top; `heightScale` is the real thickness in metres: plaster 0.004, brick joints 0.012, cobbles 0.03, rubble 0.06). With a height map the engine turns it on by itself (`parallaxMode = 0`).
  Real geometry where the outline shows (corners, steps, window reveals, roof edges, anything thicker than 0.08) and POM on the field between; `parallaxClip = 1` gives a single tile a bumpy edge. Low quality falls back to one step by itself; at grazing angles it costs the most, so check the frame time there. Glass, skin, cloth, thin or small parts: no.
  Proof: two shots at a grazing light and a low angle, with and without; the joints must hide each other when the camera moves.
- Triplanar / parallax replace or displace the mesh UVs: only on tileable sets or a part with one large flat UV island, never on a kit atlas or a part cut in many islands (it tears at their borders).

Material graph nodes added on 2026-10-29 (engine docs `MATERIAL_GRAPH.md`): Two Sided Sign, Shadow Pass Switch, Per Instance Random (variation per instance of an `instances` entity without a texture), Scene Color, Distance To Nearest Surface. Post Process materials (domain `postProcess`) are applied by a Post Process Volume `blendables` list or by the level's Post Process panel.

Texture generate (materiali senza set CC0): solo se il proprietario ha consentito la generazione e ha un provider (`nmodeller provider list`, `nmodeller models`; regista chiede una volta, automatico usa il predefinito o ripiega su CC0 o procedurale). Prompt sempre dall'alto, luce piatta, tileable; mappe con `nmodeller texgen "PROMPT" --tileable --maps normal,height,rough,ao,orm --out FILE.png`, controllate sulla sfera. Per il motore: lati multipli di 4, normali +Y, ORM (R AO, G rugosità, B metallo), tutte le mappe nel `.ncmat`. Dettagli: [asset-contract.md](../asset-contract.md).
