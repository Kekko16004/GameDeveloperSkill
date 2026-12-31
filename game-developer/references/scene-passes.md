# Scene passes: from placed objects to a place

A scene with the right objects, a light preset and a clean lint is a **draft**. Every scene the player will see climbs this ladder. One pass changes one thing, is photographed from the same three cameras before and after, and closes only when the picture is better. `scripts/scene_passes.py` keeps the state and refuses to skip.

```
python SKILL/scripts/scene_passes.py init  --scene rooftops --sentence "..." --cameras wide,play,close
python SKILL/scripts/scene_passes.py shot  --scene rooftops --pass forms --camera play --image shots/play.png
python SKILL/scripts/scene_passes.py close --scene rooftops --pass forms --verdict better --weakest "..." --by gd-level-designer --judge gd-reviewer
python SKILL/scripts/scene_passes.py status|check|board --scene rooftops
```

## Before the first pass

- One sentence: where are we, who lives here, what happened just before the player arrived.
- Three references looked at and written down as **decisions** (how the light falls, what the ground is made of, how things lean), not as links.
- Three fixed cameras: `wide` (the whole place), `play` (what the player really sees), `close` (one metre from a surface). They never move again.
- **Photograph a finished scene.** Shoot only when nothing is still loading: count the models and textures expected and present, and repeat the shot after 30 more frames, the two must match. A roof or a head that arrives late has already been judged as a design fault.

## The ladder

| Pass | Changes | Closes when |
|---|---|---|
| `forms` | grey masses only | one dominant shape, three depths, the route reads in a 160 px picture. No grid: heights differ 15-30 %, walls and roofs turn 2-7 degrees |
| `secondary` | eaves, chimneys, dormers, gutters, frames, thickness | no plane wider than 3 m without something that casts a shadow; roofs sag 1-3 %; nothing is thinner than it would be in life |
| `contact` | where two things meet | bases, corners and joints have trim, dirt, moss, debris or snow; nothing stands on a perfect line; **what stands free would stay up**: look at it from the side and the back, `--things MODELS` measures it (`stand_check.py`) |
| `materials` | surfaces at three scales | tone over 1-5 m, pattern over 10-50 cm, grain under 5 mm; colour, normal and roughness change together; no repeat visible from `play`; wet and dry differ. `close` takes `--surfaces MODELS` and refuses what looks like plastic ([surfaces.md](surfaces.md)) |
| `story` | dressing in groups of 3, 5, 7 | someone lives here: three things say who. Busy, medium and quiet areas about 10/30/60; one spot worth a stop |
| `accident` | what time and people did | missing and crooked pieces, chips where things hit, streaks under metal, one repair. Never the same on two sides |
| `light` | sources and their jobs | every light has an object that makes it; the route is the brightest path; three groups of values in greyscale; one warm against cold; shadow still shows shape |
| `air` | sky, fog, depth | three to five planes separated by tone; the sky has a story too (moon, cloud, glow of the town); shafts only where something blocks the light |
| `life` | movement without the player | at least three speeds (slow smoke, cloth, quick flicker), one wind direction, no two copies in step |
| `response` | movement because of the player | steps, landings, touches answer with sound, particles and marks that match the surface |
| `picture` | exposure, tone, grade, bloom | a neutral version is saved; highlights keep detail; the accent colour is still the accent |
| `cost` | LOD, instances, shadow casters, probes | frame target met at the median **and** at the 95th percentile, and the three pictures are still the same |

Hero and ordinary scenes climb the whole ladder. A background-only scene may skip `story`, `accident` and `response`, written with the reason (`--skip`).

## How one pass works

1. Photograph the three cameras. 2. Name the **weakest thing in the picture** for this pass. 3. Change it, with real assets (kit pieces, NucleonModeller) and numbers in the scene source, never by hand in one shot. 4. Photograph again: same cameras, exposure, time, seed. 5. Give both sets to a fresh judge without saying which is new: `better`, `same`, `worse`. 6. `better` closes. `same` or `worse`: go back, try another idea. Twice in a row: the problem is in an earlier pass, usually `forms` or `light`; reopen it.

Adding objects is the last idea, not the first: move, enlarge, remove, turn and light come before.

## The bar

After the last pass a reviewer who has not built it scores 0-4 (0 broken, 1 prototype, 2 decent indie, 3 good, 4 would sit in a big studio's trailer), looking at the three pictures and ten seconds of movement:

composition · shape language · materials · sense of scale · contact · light · depth and air · life · story · finish (no seams, repeats, popping, speckle)

Pass: no score under 3 and an average of at least 3.4: `scene_passes.py score --scene rooftops --judge gd-reviewer --values 4,3,3,4,3,4,3,3,4,3`. Otherwise reopen the pass of the lowest score and climb again. Report honest numbers: a 2 written as 3 costs another week later. When the engine or the modeller is the limit, say which and what is missing, and use the best supported alternative.

## Usual shortcuts, refused

- A preset instead of a light plan. Fog that hides an empty scene. Bloom that hides flat materials.
- The same prop copied in a row; three rocks, three sizes, same rotation.
- Textures that are photos of a pattern without height or roughness: a sticker on plastic ([surfaces.md](surfaces.md)).
- Pictures from new angles after every pass: nobody can compare them.
- Speckle and stair-stepped edges in the evidence: wait for the temporal filter to settle (30 still frames) and photograph at twice the size.
