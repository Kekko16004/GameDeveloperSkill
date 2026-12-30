# Staging: what the player sees first, from where, under which light, at which instant (every engine)

Key scenes start from their movement page ([scene-movement.md](scene-movement.md)); this file is how the running game shows them. Tiers, switches and the event itself belong to [game-feel.md](game-feel.md). A whole scene goes up pass by pass in [scene-passes.md](scene-passes.md); its passes `light`, `life` and `response` take their numbers from here. Numbers are starting values: tune them, then write them in the game's data file.

## 1. One order of reading per shot

Write a line for each key shot: `first: … | then: … | must not compete: …`. Get the order with, in this order: light against dark, size and place, movement, the accent colour, sharpness.
- **Squint test**: the game frame at 160 pixels wide, in grey. If the first thing is not first there, colour and effects will not save it.
- The accent colour belongs to what matters (the hero's scarf, the way out). Use it nowhere else in the frame.
- Calm behind the action: least contrast and least small detail where the player must read a silhouette.

## 2. Every light has a place and a job

Keep a table in the look file: `light | where it hangs | job | what is lost without it`.
- **Place**: a lamp, a window, the moon, a sign. A light with no visible or believable source is moved or removed.
- **Job**: key (shape), fill (how dark the shade is), rim (parts the figure from the background), accent (looks here), practical (is seen itself). One key per shot.
- Key against fill: about 2:1 for a light mood, 4:1 for drama, 8:1 at night. Night is cold and readable, never black.
- **Test**: switch each light off alone. If nobody can say what is missing, delete it.

## 3. Camera

| Behaviour | Start from | Wrong if |
|---|---|---|
| Collision | a sphere of 0.2-0.3 m swept from the character's axis; in at once, never through the wall | the inside of a wall for a frame, a jump of the picture on a thin post |
| Soft return | wait 0.15 s of free way, then 0.6-1.0 s to go back out | it pumps along a row of columns or a door frame |
| Look-ahead | 0.2-0.4 s of the velocity, at most 15 % of the screen; through zero in 0.4 s when the direction flips | it swings on every tap of the stick |
| Height | ignores the small jump, follows stairs over 0.1-0.25 s, comes down with the landing | the horizon bobs with every hop |
| Back behind | only after 2 s without camera input, only while moving, in 1 s; the player's hand always wins | it fights the player in a tight room |
| Cut | for a reason, 30 degrees or more, same side of the movement, temporal history reset | left and right swap |

Test: walk the route with the back to every wall, round a post, down the stairs, reverse at full speed; read the strip, not the numbers.

<!-- engine: nucleon -->
Nucleon: Spring Arm of the pawn (`returnSpeed`, `returnDelay` 0.15, `thinWidth`, `stairSmoothing`) or a Virtual Camera: `deoccluder = "sphere"`, `deoccludeRadius` 0.3, `deoccludeHold` 0.15, `deoccludeThin` 0.35, `deoccludeRecover` 1.0, `lookAhead` (seconds, 0 by default), `dampingH` / `dampingV` 0.4, `recenter`, `recenterDelay` 2.0, `recenterTime` 1.0. The deoccluder is **off** by default (`none`). Trees and thin decoration: `cameraIgnore`. On a cut `Lighting.cameraCut()`. Engine docs `CAMERA.md`: the Virtual Camera was written and tested in Lua, not yet judged on screen, so look at yours.
<!-- /engine -->

## 4. One contact, one instant

The event is measured once and everyone listens (game-feel.md "One event"). In the frame of the contact start sound, particles, mark and rings, with the same `strength`; the body gives in the same frame; the camera answers 1-2 frames later and never moves twice.
- Order the ends, not the beginnings: spray 0.4 s, sound tail 0.5-1 s, rings 1-2 s, mark 5 s or more, then it fades.
- Marks are pooled with a maximum, lie on the surface that was hit and never hang over an edge.
- **Test**: log `event, frame, strength` in every listener. One contact gives one line each, on the same frame. Two sounds for one step means that two things measure it.

## 5. The replay with three moments

A fixed route that anybody can run again: fixed step, seed, recorded input (or a camera path), quality and resolution written down. Pick from the GDD three moments that prove three different things, for example the fine detail near the camera, the hardest contact, the wide shot in weather. For each: `moment | frame | what must be read first | picture`.
- Run it twice. Same event log and same pictures, or something reads the wall clock or an unseeded random: fix that first.
- Three pictures and the frames between them: a still frame does not show popping, sliding feet or a late splash.
- It proves pictures and costs, not controls: those need real input ([playtest.md](playtest.md)).

<!-- engine: nucleon -->
Nucleon: `NC_TEST_FIXED_TIME=1` gives 1/30 s a frame to the player; `scripts/render_check.py` drives a case this way (`moves` for things and camera, `series` for the frames); a finished shot is a sequence rendered with `nc.movierender`.
<!-- /engine -->

## 6. Less shaking, less flashing

- Options from the first playable: screen shake 0-100 %, flashes off, motion blur off, head bob off, field of view. Each applies at once, in the scene.
- Shake is rotation under 1-2 degrees, falls off in 0.3 s and scales with distance. Rain, footsteps and shots repeat: they never shake.
- No more than 3 flashes a second, none on more than a quarter of the screen; lightning brightens the sky, it does not whiten the picture.
- **Replace, do not remove**: with everything at zero the landing is still told by pose, rings and sound. Test: play the three moments again with everything at zero and say what happened in each.

Gate line: `staging: order <shots>/<ok> · lights <n>, jobless 0 · camera walls/stairs/reverse ok · contact same frame <n>/<n> · replay 2/2 equal · readable with effects at zero`.
