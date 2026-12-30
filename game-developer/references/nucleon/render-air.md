# Air, motion and the final colour: particles, beams, blur, grade (Nucleon)

Engine docs `EFFECTS.md`, `LIGHTING.md` (fog), `POSTPROCESS.md`. When and how strong is decided by the event, not here: [../staging.md](../staging.md).

## 09 Particles
- **Use** to answer a contact. Three layers with different lives beat one cloud: heavy drops (0.6 s, fall), fine spray (0.4 s), mist (0.7 s, almost still); on water also rings, `Water.splash(x, y, z, strength, radius)`.
- **On**: an `.ncfx` played by `nc.fx` in the game; `ParticleEmitter(capacity)` with `rate = 0` and `burstAt(n, x, y, z)` in a test. `seed` makes it repeat. `align = "velocity"` with `stretch` turns dots into drops; `soft` hides the cut where a sprite meets the ground.
- **Strength comes from the contact** (fall speed), and changes count, speed and size together: a light step gives a few low drops.
- **Wrong if** sprites are visible as squares (no soft edge, too big), everything starts at one height or lives equally long, drops hang in the air, or the burst comes a frame before the foot.
- **Pair**: no burst, then burst, at the same frame; then the sequence with a strong and a light contact.
- **Path**: `getStats().particleRecords`. The preset scales the count (Low 0.25 to Cinematic 1.5): judge on the target preset.

## 10 Volumetric light
- **Use** when a lamp must have a body: signal in fog, window in dust. It separates planes; it is not a filter over the picture.
- **On**: `volumetricFog = {density, height, falloff, anisotropy, distance, quality}`. Start at density 0.02-0.05, anisotropy 0.3-0.5, `distance` as short as the scene allows: the depth slices are spread over it. Per lamp: `fogScatter`, `volumetricScattering` (1 = physical), `castShadows` so that a post cuts the beam. Local fog: a fog volume.
- `heightFog` is another, analytic effect: haze over distance, no beams.
- **Wrong if** the hero turns grey (density too high or fog between camera and hero), the beam is a hard cone from its first centimetre, steps run along it, or it trails behind a moving blocker (temporal history).
- **A hard white disc on the sky, cut by a wall, is not fog**: it is the glow sprite the engine puts on every lamp. `light:setSize(0)` removes it (then give the lamp a glowing bulb), `NC_GLOW_DEPTH=1` hides it behind things and fades it.
- **Pair**: with a blocker crossing the beam. The shadow inside the beam is the proof.
- **Path**: `fogActive` and `fogLights` above 0. **Limit**: a coarse grid (the balanced profile caps it at High): a post 10 cm wide leaves no shadow in the beam, a bar of 20 cm across it does.

## 11 Motion blur
- **Use** little: to join the poses of something fast. Never on the interface, never to hide a poor clip.
- **On**: `motionBlur = {intensity = 1, shutter = 180, max = 5, camera = true, objects = true}`. For comfort start with `camera = false`: turning the view stays sharp and only the fast thing blurs. Always a switch in the options; `allowMotionBlur = false` turns it off at every preset.
- **Wrong if** the background smears round a moving hero, a still thing blurs, a cut leaves a trail (`Lighting.cameraCut()` on every cut), or feet look soft while planted.
- **Pair**: the same frame of the same movement, then the sequence. One still picture proves the trail, only the sequence proves the reading.
- **Path**: `getStats().motionBlur`. It is off at Low.

## 12 Colour grade
- **Use** last, when exposure and light already work without it: to join shots, set shade against light, keep the accent colour.
- **On**: small moves first (`whiteTemp`, `colorContrast`, `colorSaturation`, `colorGain`, the `Shadows` / `Midtones` / `Highlights` versions), then `lut = "file.png"` (a strip of N slices of N x N: red along x, green down, blue from slice to slice) with `lutIntensity`. `tonemapper` is `filmic`, `aces`, `agx` or `linear`: choose it before the grade, changing it later undoes the grade.
- **Wrong if** blacks are lifted to grey, whites clip, skin or the accent colour turns, or the picture with the grade off is not readable.
- **Pair**: grade off and on, plus a neutral strip (it must change nothing).
- **Path**: `getStats().grade`. **Limit**: a strip of 16 slices bands on smooth skies: use 32.
