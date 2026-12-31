# Twelve rendering techniques: index and proof (Nucleon)

Read this page, then only the file of the technique you touch. Keys and traps come from the engine's sources and `docs/rendering/`; "seen" means drawn by the player and looked at (OpenGL, software renderer).

| N. | Technique | Reach for it when the picture shows | File |
|---|---|---|---|
| 01 | Procedural noise | one flat tone over a big surface, or a tile that repeats | [render-surface.md](render-surface.md) |
| 02 | Normal maps | relief that is right from the front and dead under a side light | render-surface.md |
| 03 | Roughness maps | everything shines alike, so everything is plastic | render-surface.md |
| 08 | Light under the surface | ears, snow, wax, leaves like painted plaster against the light | render-surface.md |
| 04 | Ambient occlusion | things that float, corners as bright as open wall | [render-light.md](render-light.md) |
| 05 | HDRI and image light | black or empty metal, shade without a colour | render-light.md |
| 06 | Soft shadows | an edge as sharp far from its caster as at its foot, or stepped in little squares | render-light.md |
| 07 | Planar reflection | a puddle that loses what leaves the screen | render-light.md |
| 09 | Particles | a contact with no answer | [render-air.md](render-air.md) |
| 10 | Volumetric light | a lamp with no body in fog, silhouettes that sink | render-air.md |
| 11 | Motion blur | a fast action that strobes | render-air.md |
| 12 | Colour grade | shots of one place that do not belong together | render-air.md |

## Rules for all twelve

1. **Order**: exposure, key light, material, then 04-08, then 09-11, the grade last. A grade never repairs a light.
2. **Presets switch things on by themselves.** With `autoFeatures` (on by default) High turns on occlusion, soft shadows, fog and temporal smoothing even where the settings say off. For a pair set `lighting = {autoFeatures = false}`: the preset then only scales what the project asked for.
3. **Ask the player, not the settings.** The path really used is in `Lighting.getStats()`, `Water.getStats()` and `model:getMaterialState(slot)`; the parity dump shows what was written, not what ran.
4. **One change per pair.** Same camera, exposure (automatic exposure off), clock, seed, frame. Then look at it with the grade on and off.
5. A surface too bright or too dull: `require("nc.lookreport").start()` in the running game splits it into light, base colour and roughness before you touch anything.
6. Edges in little squares have five causes, each with its own cure: an engine older than `f4cc298`, whose temporal filter holds one sample ("Engine switches" below), a coarse mesh (more segments or a remesh, never blur), a shadow map (06), a sky picture under 2k (05), a low internal resolution (native before judging).

## Engine switches

- From engine commit `f4cc298` (30 December 2026) the temporal filter (`aa = "taa"`, native resolution, no upscaler) moves its sample and keeps still edges steady: no stepped edges. Fur needs time to settle: on a furry arm the dots are there at frame 16 and gone at frame 64, so photograph a coat from frame 64 on, standing still, and look at it once while it moves too. Still open: in fast motion the picture is nearly as before, a whisker under a pixel stays dashed, a wire a quarter of a pixel wide nearly disappears. Make such things a pixel wide at the distance of the shot, or set `NC_TAA_FIXED_SAMPLE = true` for that project.
- `.ncproject`, top level: `featureToggles = { NC_HAIR_ENV = true, NC_SSS_SKINNED = true }`, booleans only, read once at start; editor, player and package all use it. Keys: `NC_HAIR_ENV`, `NC_HAIR_DITHER`, `NC_HAIR_MIPS`, `NC_MASK_MIP_PREMUL`, `NC_EYE_LID`, `NC_EYE_V2`, `NC_SSS_SKINNED`, `NC_SKIN_DETAIL_DEFERRED`, `NC_SKIN_CAVITY`, `NC_SKIN_WRINKLES`, `NC_TAA_FIXED_SAMPLE`, `NC_TAA_STEADY_EDGES`, `NC_TAA_THIN_KEEP`. Any other key is ignored with a line in the log: read it.
- Leave `NC_HAIR_DITHER` off (square grain on hair cards); `NC_HAIR_MIPS` does nothing without it. `NC_EYE_V2` adds a dark ring round the iris: leave it out for a soft eye.
- **Older engine**: the block is refused and the sample is held. Use `ncli --env NC_TAA_FIXED_SAMPLE=0 --env NC_TAA_STEADY_EDGES=1 …`; for the package the same list, `;` between, in `NC_PACKAGE_GAME_ENV` (at most 24 entries, the game's log says `[nc] package environment`). Values are `0` or `1`: a word reads as 0. A variable wins over the project's block.
- Proof: Lua `FeatureToggles.explain(key).effective`, then an edge at 300 %. Write the values next to every shot.
## Prove it: `scripts/render_check.py`

Twelve A/B pairs drawn by the real player in an isolated project, a numbered board and `Verifica_rendering_12.md` with exactly twelve rows.

```
python SKILL/scripts/render_check.py --dir OUT init                       # the built-in wet roof; OUT outside the game
python SKILL/scripts/render_check.py --dir OUT run --engine ENGINE [--only 04,06]     # also NUCLEON_ROOT
python SKILL/scripts/render_check.py --dir OUT judge 04 --state verificato --note "A: ... B: ..." [--limit "..."] [--gap G1]
python SKILL/scripts/render_check.py --dir OUT report && python SKILL/scripts/render_check.py --dir OUT check
```

- **In your game**: `render_check.py plan > PLAN.json`, change `level`, cameras, entity names and materials, then `init --from GAME --plan PLAN.json`. It works on a copy; `switches = {NC_X = 0 or 1}` (whole plan, case or side) go to the player, are asked back from it and are written in every row; 04, 05, 06, 10, 11 and 12 usually need only the camera and the names to hide.
- **Look at every picture** before `judge`: B next to A, the map of the difference, then the sequence. `run` never gives a state. `verificato` is refused when a picture is missing or was replaced, A equals B, the difference is no larger than between two equal runs or **changes less than 1 % of the picture to the eye**, the player used another path, or something else changed too.
- A pair nobody can tell apart is a badly placed camera: go closer, to the spot where the technique works (a contact, a shadow edge, still water at a low angle). Each case says in `look` what to watch. Final pictures at 960x540 or more.
- States: `verificato`, `parziale`, `non supportato`, `non verificato`. The last three need `--limit`.
- Machine shared with other agents: `--prefix CMD` (or `GDS_PLAYER_PREFIX`) goes before every single run of the player, for a queue or `nice`; the turn is given back after each picture.
- A software renderer draws, it does not measure: the cost stays `N/D`. On a real card add `--time 600` for the median and p95 difference (written, not yet run on one).
- An engine limit is written down (what, proof, consequence, what it would take) and goes to the engine inbox ([core.md](core.md) §12). Never hide it behind a trick in the scene.
