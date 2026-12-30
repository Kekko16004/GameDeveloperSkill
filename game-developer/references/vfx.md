# VFX — particles, feedback, juice that ships

<!-- engine: unity unreal godot web -->
Order of preference (all $0):

1. `GDS.VFX.CreateAll()` — six stylized prefabs from code (`dust`, `hit`, `pickup`, `torch`+light, `smoke`, `sparkle`) in `<vfx>/`. Zero downloads, URP particle material.
2. **Cartoon FX Remaster Free** (Jean Moreno, Asset Store, free, URP) — 50+ stylized prefabs (explosions, magic, smoke). Requires Unity account; `Window > Package Manager > My Assets` after adding it on the store (TerminalMCP browser if headless). Only if the GDD allowed Asset Store (interview `assetStore`).
3. **Kenney Particle Pack** (CC0 sprites) — `fetch-cc0-kits.ps1 -Genre vfx` → use as `_BaseMap` on the GDS particle material for custom shapes.
4. `manage_vfx` (CoplayDev) for tuning: `create_particle_system`, `set_particle_properties`, `create_trail_renderer`, `create_line_renderer`.
5. VFX Graph only for GPU-heavy effects (rain, embers ×10k). `<vfx>/` + `VisualEffect` component; drive via `SendEvent`.
<!-- /engine -->
<!-- engine: nucleon -->
Effects are `.ncfx` files played by `nc.fx` (engine docs `EFFECTS.md`); `ParticleEmitter` is for tests. Layers, traps and the A/B pair of a burst: [nucleon/render-air.md](nucleon/render-air.md) "09 Particles". A burst with a contact also carries its mark (`DecalRenderer` in the same `.ncfx`), and on water its rings (`Water.splash`).
<!-- /engine -->

## Wiring (worker `juice`)

| Event | Effect | Code |
|---|---|---|
| footstep | `VFX_dust` at the foot that lands, on the clip's contact event (never a timer: it drifts from the feet as soon as the speed changes) | the `step` event of [game-feel.md](game-feel.md) "One event" → dust + sound together |
| interact / pickup | `VFX_pickup` at object | + UI prompt flash |
| landing, splash | drops, spray and mist sized by the fall speed + the mark on the ground that was hit | same `land` event as pose and sound; order of the ends in [staging.md](staging.md) 4 |
| damage / hit | `VFX_hit` + hit-stop on the two actors (their animation and motion pause, the world and the input go on: never the global time scale) + Cinemachine impulse | `manage_camera` add `CinemachineImpulseSource` |
| torches / lamps | `GDS.VFX.AttachTorches("torch")` | after level-build |
| win | `VFX_sparkle` burst + UI |  |

Impacts and tracers follow the hit material; a tracer ends at the hit point ([genres.md](genres.md) FPS hard rules). Keep every effect ≤ 60 particles. Trail on projectiles via `manage_vfx create_trail_renderer`. No screen-filling explosions in the slice.

Gate `.gds/gates/10-juice.md`: VFX prefabs listed, `.gds/screenshots/060-juice.png` captured during a hit/pickup (particles visible), console 0 errors.
