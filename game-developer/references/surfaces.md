# Surfaces: two fixed rules, every material, every engine

1. **Never plastic**: a pattern in the colour has its relief and the roughness of the real thing. 2. **Never paint made of mesh**: what has no thickness in life is a decal or a layer of the material.

## 1. Never plastic

A colour with a grain on a surface without one reads as a sticker on plastic. The eye tells wood from plastic by the relief that breaks the light first, by the roughness second, by the colour last. **Every material whose colour has a pattern carries the relief of that pattern, in the same places, and the roughness of the real thing.** Only a look that is flat by choice (cel, low-poly palette) is excused, in words.

| Real surface (112 CC0 scans, 1K, measured) | Normals lean, flattest tenth to typical | Roughness, shiniest tenth to typical | Smoothness in Unity |
|---|---|---|---|
| raw or worn wood | 1.8 to 9.3 degrees | 0.50 to 0.72 | 0.28 to 0.50 |
| parquet, polished or varnished wood | 0.8 to 1.7 | 0.17 to 0.45 | 0.55 to 0.83 |
| plaster | 3.2 to 6.3 | 0.69 to 0.86 | 0.14 to 0.31 |
| stone / brick / roof tile | 7.7 to 18.9 / 7.6 to 11.3 / 10.3 to 18.6 | 0.58 to 0.81 / 0.80 to 0.88 / 0.51 to 0.81 | 0.12 to 0.49 |
| cloth | 2.7 to 6.4 | 0.59 to 0.71 | 0.29 to 0.41 |
| metal, painted or rusty | 1.1 to 11.5 | 0.50 to 0.69 | 0.31 to 0.50 |

### The check

```
python SKILL/scripts/plastic_check.py model.glb                            any program
python SKILL/scripts/plastic_check.py --unity Assets [--only "Level_*"]    every .mat with its textures, without opening Unity
python SKILL/scripts/plastic_check.py --normal N.png --rough R.png --name "old oak" [--smoothness]    loose maps: Unreal, Godot, a downloaded set
```

`PLASTIC` stops: flatter than every scan of its kind. `LOOK` asks: flatter or shinier than nine in ten. Smooth on purpose, or relief cut in the mesh: `--allow "Mug=glazed on purpose"`. The `materials` pass of a scene closes only with `--surfaces MODELS` ([scene-passes.md](scene-passes.md)).

### Cure, in this order

1. **Relief** from the same height as the colour: pores and fibres 0.5 to 1 mm deep, plaster 2 to 4, joints 3 to 10. The pore is dark, deep and dull in the same spot. NucleonModeller: `smart(part, "oak", gloss=0.1)`, or `bump(h, strength=1, distance=METRES)` in a material of your own. A photo without maps: `nmodeller maps`, or take a CC0 set that has them ([cc0-sources.md](cc0-sources.md)).
2. **Roughness** into the range of the table, as a map. Varnish is another material, never raw wood at 0.4.
3. **Colour** last. A noisier roughness on a flat relief cures nothing: real wood changes by 2 % from pixel to pixel too.
4. **Then the place**: in a closed room a surface that mirrors the sky shines like plastic whatever its maps say. Give it a local reflection and occlusion.

### Where each engine makes plastic by itself

| Engine | Trap | Setting |
|---|---|---|
| Unity URP, Built-in | a new Lit material has smoothness 0.5 on everything | alpha of the metallic map = 1 - roughness, slider at 1; without a map, the value of the table |
| Unity, all | normal texture imported as a colour | Texture Type = Normal map, strength 1, detail normal for what the player holds or touches |
| Unity, all | indoors, the sky in every floor | a Reflection Probe per room with box projection, occlusion map, SSAO |
| Unity HDRP | mask map with the smoothness squeezed by its remap | remap 0 to 1; Geometric Specular AA on what glitters far away |
| Unreal | roughness read as sRGB (too shiny in the darks); relief lost far away | sRGB off, compression Masks; Composite Texture = the normal map, mode Normal Roughness To Green (of an ORM) |
| Godot | normal map assigned but not enabled; relief lost far away | Normal Map > Enabled; roughness texture imported with Src Normal |
| Web (three.js) | maps read as sRGB, one bright environment | `NoColorSpace` on normal and roughness; `roughness = 1` when the map is there; lower `envMapIntensity` indoors |
| Nucleon | `roughness` under 1 multiplies the map down | `roughness = 1`, `normalScale = 1` with an `ormTexture`; a close-up layer with `detailNormalTexture` ([nucleon/render-surface.md](nucleon/render-surface.md)) |

### Judge it in the engine

One photo at 0.5 m and one from the player's camera, with one lamp 10 to 20 degrees above the surface. A clean white patch with a soft edge on wood, stone, plaster or cloth is the sign: the light must break along the grain. Then the same surface at 8 m: a highlight that grows sharper with distance has lost its relief in the small mips (last column of the table).

## 2. Paint, relief or mesh

Zebra crossings, road lines, numbers, graffiti, posters, stains, cracks, puddles and bullet holes built as white boxes 2 cm high are the mark of a careless scene: hard edges, a shadow under the paint, flicker where two faces meet, and triangles spent on nothing. Decide by what is there in life:

| In life | Make it | Say |
|---|---|---|
| no thickness: paint, dirt, damp, soot, cracks under 2 mm, print | **decal**, or a layer of the material when it always lies in the same place | colour with torn edges, its own roughness (road paint 0.5 to 0.6 on asphalt 0.85 to 0.9), no normal of its own (normal weight 0: the stones show through the paint); the ground shows through where it is worn |
| under about 5 mm: scratches, seams, weave, pores, shallow cracks | **normal map** | from the same height as the colour |
| 5 mm to 8 cm on a wide flat surface: brick joints, cobbles, planks, gravel, deep cracks | **parallax** (POM) with height and normal | thickness in metres; not at outlines, corners or on small parts |
| it changes the outline, throws a shadow of its own, is touched, opened or broken | **geometry** | kerbs, steps, frames, raised metal letters |

- In doubt measure: `paint_or_mesh.py --depth 0.003 --distance 2` says how many pixels the step is worth from the nearest camera of the player. Under half a pixel it is colour, under three a normal map.
- **A close-up in a cutscene** lifts the choice by one row for that place alone: paint gets the relief of its edge, joints become real displacement.
- **A road, with its numbers:** two triangles; grain of the asphalt in parallax, 3 mm deep over one metre at 1024 texels; crossing and words as decals worn at the edges, 2048 texels for 3 m; the crack is a decal over the paint, nearly black where it is open, with a normal of its own; a kerb, a hole or a raised manhole is geometry, because a foot or a wheel meets it.
- **The check:** `paint_or_mesh.py scene.glb` or `--unity Assets` (squashed cubes in scenes and prefabs); on a Nucleon level it is `paintAsMesh` of `ncli lint`. `PAINT` stops; `LOOK` asks whether a thin sheet is an object. The `materials` pass of a scene runs both checks. Raised after all: `--allow "Line_L=thermoplastic 4 mm, seen from the ground"`.

| Engine | Decal | Trap |
|---|---|---|
| Unity URP | Decal Projector, material `Shader Graphs/Decal` | does nothing until the Decal feature is added to the URP renderer |
| Unity HDRP | Decal Projector, `HDRP/Decal` | decals off in the frame settings or on the receiving material |
| Unreal | Decal Actor, domain Deferred Decal, blend DBuffer | a decal seen edge on stretches: Decal Fade or a smaller box |
| Godot | `Decal` node | Forward+ and Mobile only, not Compatibility |
| Web (three.js) | `DecalGeometry`, or a quad with `polygonOffset` and `depthWrite: false` | two of them in one place need `renderOrder` |
| Nucleon | Decal entity of the editor, or `DecalVolume.add{position=, rotation=, size=, colorMap=, normalMap=, ormMap=}` (engine docs `LIGHTING.md`); axis +Y of the box = the normal of the surface | every map is reduced to **256 x 256**: over about half a metre the edge goes soft or stepped. Longer marks: a layer in the ground's material, or one decal per metre |

Moving things stay clean: turn off "receive decals" on what drives or walks over the mark. On a surface with parallax look at the mark while the camera moves: it must not slide over the stones.
