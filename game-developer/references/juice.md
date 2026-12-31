# Juice (after verbs work)

Do not add juice before movement tests are green. How strong each answer is and who owns the time: [game-feel.md](game-feel.md), which wins over this page. Details: [vfx.md](vfx.md), [audio-pipeline.md](audio-pipeline.md). The names below are Unity's; on Nucleon keep the rules and take the calls from [nucleon/gameplay.md](nucleon/gameplay.md) and [nucleon/render-air.md](nucleon/render-air.md).

- `GDS.VFX.CreateAll()` → dust on footsteps, pickup on interact, hit on damage, sparkle on win, torch on lamps (`AttachTorches`)
- CC0 SFX (Kenney) on jump/interact/win required if those verbs exist; footsteps via `AudioManager`
- Hit-stop 0.04-0.06 s on damage, on the two actors only: their animation and motion pause (`Animator.speed = 0`, or the clip speed), the world, the timers and the player's input go on. Never the global time scale: it also freezes the other players, the sounds and the jump already pressed
- Camera shake tiny (Cinemachine impulse via `manage_camera`), never earthquake
- UI click sound on every button (`AudioManager.PlayUI`)
- Pause already a verb: Esc → the one place that owns the time stops it + pause UI. This is the only use of a global `timeScale = 0`

Keep it cheap. ≤ 60 particles per effect. No music bed required for the slice (ambient loop optional). Then turn each effect off and look again: one that nobody misses goes away.
