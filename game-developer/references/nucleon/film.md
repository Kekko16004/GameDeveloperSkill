# Nucleon: shoot a sequence offline

For a cutscene, a trailer or a picture that must be clean. Never film the running game with screenshots: the offline renderer waits for textures, shaders and light, steps the time by itself and gives the same files twice. What makes the scene worth watching is in [cutscenes.md](../cutscenes.md).

## The command

```
NucleonEditor -render-movie PROJECT Content/Sequences/intro.ncseq -out OUT -level Content/Levels/Room.nclevel
  -width 1920 -height 1080 -fps 24 -quality Cinematic -warmup 40 -cut-warmup 24 -spatial-samples 4 -temporal-samples 4 -shutter 0.5
```

`-warmup` counts frames before the first one. The same job: `ncli tool movie_render --args '{"action":"start","sequence":"..","out":".."}'`, or `require("nc.movierender").start{..}` in Lua (`warmUp`, `cutWarmUp`, `spatialSamples`, `temporalSamples`, `holdFrames`). Exit code 0 means every frame is written. No MP4: `ffmpeg -framerate 24 -i intro.%04d.png -c:v libx264 -crf 16 -pix_fmt yuv420p intro.mp4`.

| Value | Default | Use | Why |
|---|---|---|---|
| `-warmup` | 8 | **40** with fur, foliage, gloss or bounced light | at 23-28 frames a coat still missed 5 % of its light and the gloss of a table was at half |
| `-cut-warmup` | 4 | 24 | the same, after each cut |
| `-spatial-samples` | 1 | 4, 8 for the final | temporal anti-aliasing is off in this mode: one sample leaves stairs and broken hair |
| `-temporal-samples` | 1 | 4; 8 for quick hands | this is the motion blur, and it takes the dots off the outline of what moves |
| `-shutter` | 0.5 | 0.5 | half a frame, as on film |

First one frame per shot with **the same values** (`-start-frame N -end-frame N`): a test with less warm-up has specks that the take will not have, or hides those it will.

**Three traps of an engine up to 31 December 2026**, measured and corrected after that date:

- A range does not fire the event keys before it, and a key at 0 s acts from the second frame: what an event sets must be in the level too, or start one second earlier and throw that second away.
- The automatic exposure does not settle in the warm-up, however long: a take went from 128 to 120 of brightness in its first four frames. Fix the exposure of the level for the shot, or call `getCamera():cut(true)` on its first frames.
- A job started from a running game (`MovieRender.start`) has the loading screen in its first frame: use the command.

## What the camera needs

- **Scripts are off** in this mode: the level and the sequence play, `Content/Scripts` does not. What the take needs goes in the sequence (event keys may carry `lua`), or add `-scripts` and keep the player out of the shot.
- **Focus on the eye:** `Lighting.set{dof = {aperture = 2.8, focalLength = 85, maxBlur = 18}, dofFocusMethod = "tracking", dofTrackPoint = {x, y, z}, dofFocusSmooth = true, dofFocusSmoothSpeed = 8}`. The point is in world metres and somebody has to write it at every frame, from the head bone: a script, so run with `-scripts`. For a still subject one event key at 0 s is enough (up to 31 December 2026 its `lua` reaches the engine as `require("_G").Lighting`). The camera track has no focus of its own yet.
- **Near plane:** from main `14eab86` the engine lowers it by itself. Before that, a tenth of the closest object, set again at each cut.
- **Fur against the light:** look at one test frame at three times its size before the take. Dots on the edge of the coat: lower or drop the light that skims it.
- **Light on one subject only:** `lightingChannels` on the light and on the model in the level, a mask of three bits (`SetLightLightingChannels`, `SetEntityLightingChannels` in a script). A light left on channel 0 still reaches everything on it: list the lights of the level and check each.
- **Rain under a roof:** the roof must have been in view, or put a shelter volume there; otherwise the floor of a hall shines as if it were outside.
- **Eyes:** a cornea shows what is in front of it. In a dark room put a pale card, out of frame, where the key light is.

## Before comparing two takes

Write down for each: level, model file and its triangles, materials, quality, samples. A wrong model on one side is the commonest reason for a wrong verdict: a light coat of 288 000 triangles was once judged in place of the full one of 624 000.

Run so far: Direct3D 12 on Windows; on Linux with a software renderer, OpenGL and Vulkan, four frames of a small scene: from the second frame on, two OpenGL runs gave the same bytes. The path tracer option has never been run.
