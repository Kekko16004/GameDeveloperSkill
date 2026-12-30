# Light and what it leaves: occlusion, sky, shadows, puddles (Nucleon)

Keys of the level or project `lighting` table; engine docs `LIGHTING.md`, `WATER.md`, `REFLECTIONS.md`.

## 04 Ambient occlusion
- **Use** when objects float or corners stay bright.
- **On**: `ssao = {radius = 0.5, intensity = 1}`, `ssaoMethod = "gtao"`. Radius is the size of the contact you want (0.3-0.6 m for props, 1-2 m for rooms). Contact right under a foot: `contactShadows`, which is a shadow, not occlusion.
- **Wrong if** there are dark halos round things in front of a far wall (radius too big), a lit wall gets dirty (someone baked it into the colour map), or it crawls when the camera turns.
- **Pair**: with real sky light in the scene. It darkens **indirect** light only: under a strong lamp the pair looks equal and the setting looks broken.
- **Path**: `getStats().ssao`. **Limits**: it knows only what is on the screen (for big shapes `dfao` or a bake), and in the engine of December 2026 it leaves a dark frame about 5 pixels wide on the right and top edges: look there before you approve a wall that touches them.

## 05 HDRI and image light
- **Use** in every scene that is not fully enclosed: it gives shade a colour and metal something to show.
- **On**: `environment = "file.hdr"` or `"sky:sunset"` (also `clear_noon`, `partly_cloudy`, `overcast`), `environmentRotation` in degrees, `ambient` for the diffuse part, `reflections` for the mirrored part, `skyIntensity` for both and the visible sky.
- **Turn the picture until its sun stands where the level's sun does.** Two suns are the commonest mistake. Proof: rotate it by 90 degrees, the highlight and the light side must turn together.
- **Wrong if** squares show in the visible sky (picture under 2k wide), interiors glow (put a reflection capture inside), or the mood changes with the preset (someone left `environment` empty and got the procedural sky).
- **Path**: `environmentSource` is `image`, not `procedural`. **Limit**: it lights from infinity, with no shadow and no occlusion of its own.

## 06 Soft shadows
- **Use** for any lamp or sun that has a size. The edge is sharp at the contact and widens with distance.
- **On**: `softShadows = true`, `sunAngle` (the real sun 0.53 degrees; 1-2 for a soft day), `lightSize` = radius in metres of the local lamps, `pcssTaps` 1-16 (default 6: raise it when a big lamp shows steps).
- **Little squares along the shadow edge of a round thing** are the texels of the local lamp's map, stretched where the light grazes. First raise `spotResolution` (512 by default; `getStats().pointShadowResolution` says what you got, 1024 at most with `shadowBudget`), then give `softShadows` an honest `lightSize`. Seen on snow and in an ear under a raking lamp: finer facets changed nothing, 1024 texels halved the steps, none of it hid the seam between two faces of a point lamp. For a close-up use a spot (one map) or move the lamp until the light no longer grazes. Only then the mesh: a sphere of 20 segments has a stepped outline whatever the shadow does. It costs: keep it for the lamps near the camera.
- **Wrong if** the shadow is as soft at the foot as far away (a plain blur), detaches from the foot (bias), or flickers when the caster moves.
- **Pair**: one caster moving away from a wall, the lamp to the side so that the shadow is not hidden behind the thing.
- **Path**: `getStats().softShadows`. **Limit**: one `lightSize` for all the local lamps; only paged shadows read each lamp's own `sourceRadius`, so fill in both with the same number.

## 07 Planar reflection
- **Use** for one flat surface that matters: a puddle in front of the hero, a floor, a pool. Everything else takes screen reflections and captures.
- **On**: a **Water** entity with `fx = {planarReflection = true}`, High preset or more (Medium with tiers v2). One body at a time: the nearest visible one, within 250 m at High. The camera must be above the water and the water flat.
- **A puddle without a square edge**: keep the water level constant and give the floor a hollow; the shore is where the ground crosses it. Never a water rectangle on a flat floor.
- **Wrong if** the image slides when the camera bobs, a rough surface mirrors like glass, or the reflection of a thing dies as it leaves the screen (that is SSR, not the planar path).
- **Path**: `Water.getStats().planar`. It says that the pass ran, not that it shows what you expect: look.
- **Limits**: the mirrored view has **no point, spot or area lamps** (only the sun, the sky and glowing materials), no blended draws, no fog beams, and it draws only what the main view also sees (seen: tilt the camera until the wall leaves the frame and it leaves the puddle too). A night puddle lit by lamps reflects a dark street: give the lamp a glowing bulb or sign, keep a weak moon, and say so in the gate.
