# Buildings, made natively

`building()` makes a finished house from the rooms: roof with boards, courses and gutters, casements with sills, doors, plinth, chimney, and maps with real relief in ten materials. What it cannot know is **this** game: that comes from the words below, then from the pieces of the game's own kit. One script, `Tools/buildings/<name>.forma`, rebuilds it.

```
inn = building("hall: 0,0,6,5; kitchen: 6,0,4,5", floors=2, style="cottage", roof="gable tiles", pitch=42, windows="shutters", cell=0.5)
```

- **Plan:** rooms as `name: x, y, width, depth` in metres, or a letter raster `"AAB/AAB"`. One door for each pair of neighbouring rooms, the entrance on the south side. The answer says rooms, doors, windows, real size and `tris=`: read it. Eaves reach over the walls by up to 0.6 m: leave room between houses.
- **Words first:** `style` (`house`, `cottage`, `modern`, `industrial`), `roof` (gable, hip, flat; tiles, shingles, slate, metal), `pitch` in degrees, `windows` (`plain`, `shutters`, `grid`, `none`), `door="open"`, `height=` for the whole height to the ridge. A street of five houses changes plan, roof, height and windows, not only the colour.
- **Distance:** `detail="low"` for the background (about 4,000 triangles), plain for the street (about 15,000), `"high"` for close-ups. Levels of detail at the export for all of them.
- **An older nmodeller** answers with bare walls, no `tris=` in the note: update it, or model frames, sills, roof and chimney as kit pieces ([original-kit.md](original-kit.md)).
- **What it does not make:** beams and half-timber, balconies, outside stairs, dormers, porches, curved walls, towers, signs. Model them once as kit pieces and place them with `inst(piece, at=[..], rot=[..])`.
- **Character:** the rule from `IDENTITY.md` in numbers (lean, taper, how wide the eaves are, one odd detail), wear where water and hands arrive, a lived-in side.
- **Interior:** real rooms when the player enters; furniture comes from blueprint `props`.

Look at it with `nmodeller render --scene --look pbr --size 640 --camera 30,18,35 --out a.png FILE.forma`: without `--scene` only the last part is drawn. Export as in [nmodeller.md](nmodeller.md), then `props` or `buildings[]` of the level spec, `"collider": "mesh"`.

**Gate `.gds/gates/07-building-<name>.md`:** script, the answer of the generator, triangles and bytes, `check_glb: errors 0`, picture from the street and from the game camera read in one line each, doors and stairs walked through in Play when the player enters.
