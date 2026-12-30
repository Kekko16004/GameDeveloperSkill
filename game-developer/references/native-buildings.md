# Buildings, made natively

A building is a **shell** the generator draws from the rooms, plus the **pieces of the game's own kit** that make it belong here. One script, `Tools/buildings/<name>.forma`, rebuilds it. The shell alone is a dollhouse: it never ships without the second half.

```
inn = building("hall: 0,0,6,5; kitchen: 6,0,4,5", floors=2, style="cottage", cell=0.5)
inn = inn | mat("plaster", color=(0.86,0.80,0.68), roughness=0.9, faces=faces(tag="wall")) | mat("planks", color=(0.42,0.28,0.18), roughness=0.8, faces=faces(tag="floor")) | mat("tiles", color=(0.55,0.22,0.14), roughness=0.85, faces=faces(tag="roof"))
Beam_01 = box(10.6,0.18,0.24) | bevel("all", 0.02) | move(5,-0.28,2.95) | mat("oak", color=(0.30,0.18,0.10), roughness=0.8)
```

- **Plan:** rooms as `name: x, y, width, depth` in metres, or a letter raster `"AAB/AAB"`. One door for each pair of neighbouring rooms, the entrance on the south side, windows by style (`house`, `cottage`, `modern`, `industrial`). Faces carry the tags `wall`, `floor`, `roof`. The answer says rooms, doors, windows and real size: read it.
- **What the generator does not make:** window frames, shutters, sills, door leaves, trims, beams, chimneys, balconies, stairs, roof tiles, curved walls, towers. Model them once as kit pieces ([original-kit.md](original-kit.md)) and place them with `inst(piece, at=[..], rot=[..])`.
- **Character:** the rule from `IDENTITY.md` in numbers (lean, taper, how wide the eaves are, one odd detail), wear where water and hands arrive, a lived-in side.
- **Interior:** real rooms when the player enters; furniture comes from blueprint `props`.

Look at it with `nmodeller render --scene --look pbr --size 640 --camera 30,18,35 --out a.png FILE.forma`: without `--scene` only the last part is drawn. Export as in [nmodeller.md](nmodeller.md), then `props` or `buildings[]` of the level spec, `"collider": "mesh"`.

**Gate `.gds/gates/07-building-<name>.md`:** script, the answer of the generator, triangles and bytes, `check_glb: errors 0`, picture from the street and from the game camera read in one line each, doors and stairs walked through in Play when the player enters.
