# Surfaces: noise, normals, roughness, light under the skin (Nucleon)

Material files are `.ncmat` tables (engine docs `MATERIALS.md`, `MATERIAL_GRAPH.md`, `MATERIAL_SYSTEM.md`). Set one at run time with `model:setMaterial(slot, file)`; it may answer true and still be loading, so wait for `getMaterialState(slot) == "ready"`.

## 01 Procedural noise
- **Use** three scales on the same surface: broad patches (0.5-1 per metre), grain (about 10), pores (about 60). Let them move colour **and** roughness together: a damp patch is darker and smoother.
- **On**: a graph `.ncmatgraph` with nodes `noise.noise` (`Perlin | Simplex | Value`, octaves 1-8) or `noise.voronoi` into `output.material`; the material says `graph = "path"`, variants change `params`. Position left unconnected is the world position: no seams, no repeat. For something that moves connect the object position, or the pattern swims through it.
- **Trap**: `values` holds **one entry per pin**, also for a vec3. `values = {0, 9, 2.1, 0.5}` is Position, Scale, Lacunarity, Gain. One entry too many makes Scale 0: a flat grey and no error.
- **Never `Value` through a threshold** (pores, chips, stains): it lives on a square grid and the spots come out as little right-angled pieces. `Simplex` has no such grid.
- **Wrong if** it crawls when the camera moves (grain finer than a pixel at that distance), you can count its period, or a real material looks like camouflage (one scale only).
- **Pair**: the same material in one tone, then the graph; plus the camera moving closer.
- **Limit**: evaluated per pixel. Bake it to a texture when the object never changes.

## 02 Normal maps
- **Use** for relief that does not change the outline: grain, stitches, chisel marks. An outline that must change needs geometry.
- **On**: `normalTexture` (green up, +Y, linear), `normalScale`, a close-up layer with `detailNormalTexture`, `detailNormalTiling`, `detailNormalStrength`.
- **Check the green channel with a known shape**: a dome lit from the left and above is bright on the left and above. A flipped green lights it from below and nobody notices on a random texture.
- **Wrong if** hollows look like bumps, a seam shows where two UV islands meet (tangents), or the relief is still strong where the light does not reach.
- **Teeth along a rim** come from the height, not from the engine: a relief that goes from its steepest slope to flat in one texel. Let the foot flatten out over 4 texels or more, in the source, before baking.
- **Pair**: no map, then map, under **one grazing light**; a frontal light hides the difference.
- **Limit**: no self shadow and no outline. Bake from a high mesh, never from the colour photo.

## 03 Roughness maps
- **Use** always, after the relief and in the range of the real thing ([surfaces.md](../surfaces.md)): roughness is what tells stone from copper from leather. Vary it inside one material (worn edges, damp patches).
- **On**: `ormTexture`, linear: R occlusion, G roughness, B metal. `roughness` and `metallic` **multiply** the map: leave them at 1 when the map is there. A metal is 0 or 1, never 0.5; wet stone is not a metal, it is smooth (0.05-0.15) and darker.
- **Wrong if** the highlight has the same size on every material, wet looks like chrome (metal raised), or the map was read as sRGB (everything too rough).
- **Pair**: the mean value of the map as one number, then the map; with the camera moving round, since a highlight is only judged in motion.
- **Limit**: with no environment (05) and no lamp there is nothing to reflect, and any roughness looks the same.

## 08 Light under the surface
- **Use** for skin, ears, wax, snow, leaves, marble. Judge it **against the light**.
- **On**: `shadingModel = "subsurface"` with `sssColor` and `thickness` for thin and back-lit things. Despite its name `thickness` is a **translucency**: 0 is a solid body, 1 lets the light through (start at 0.3; one table of the engine docs says the opposite, the shader decides); `"subsurfaceProfile"` with `sssProfile` (1 skin, 2 marble, 3 wax, 4 jade, 5 milk, 6 leaf) for soft shade on thick ones; `"preintegratedSkin"` for faces on low presets. No key in `getStats()` names it: prove it with the material state and the picture, and with `NC_SSS=0`, which turns the screen pass off.
- **Wrong if** the whole thing glows (`thickness` too high everywhere, or a back lamp too strong): one must read a lit thin rim and a dark thick middle, the colour is the skin's instead of the blood's (ears go red, snow goes blue), or details vanish at a distance.
- **Pair**: the same colour and roughness as `defaultLit`, then the model; lamp behind, then the lamp walking to the front, where the two must nearly match.
- **Limit**: the engine does not measure the mesh. Bake `thicknessTexture` (white where the body is thin, black where it is thick; `translucency()` in `scripts/render_scene.py` does it for a simple shape), or give the thick part a second material.
