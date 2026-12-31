# Characters & animation — CC0, no Mixamo dependency

Mixamo is unmaintained since 2025 (auto-rigger often down). Use CC0 packs that already ship a humanoid rig + clips.

| Need | Source | License | Notes |
|---|---|---|---|
| Stylized player/enemies **with animations** | KayKit Adventurers / Skeletons (`fetch-cc0-kits.ps1 -Genre characters`) | CC0 | glTF + FBX, ~20 clips each, matches KayKit kits |
| Blocky / prototype chars with animations | Kenney Animated Characters (Protagonists / Survivors / Retro), Kenney Prototype Kit | CC0 | FBX/glTF, 8–27 clips |
| Any humanoid + big clip library | Quaternius **Universal Base Characters** (6 bodies, 20 hairstyles) + **Universal Animation Library** Standard (45 clips: locomotion, combat, emotes) | CC0 | Humanoid rig, retargets in Unity; itch "name your price" → $0 |
| Realistic-ish | Poly Haven models (no rig) — avoid for characters | CC0 | props only |

**Custom character or creature** ([nmodeller.md](nmodeller.md)): made in NucleonModeller through the `master-modeller` skill, by request, delivery and receipt. Body, garments, hair or fur, one skeleton, IK, expressions, clips with their speed and events all come in the delivery. CC0 packs above stay the choice for minor characters.

Worker: `gd-character-artist` ([specialists.md](specialists.md)); for the engine side of a hero character built from references it follows the Nucleon team's `nc-character-artist` method (skin, eye and hair materials, face shapes, Character Lab checks) on the game's own files.

## Nucleon setup (default engine)

1. Import the pack: `ncli import <files> --folder <meshes>/Characters/<pack>` (or `asset_import`); scale fixed at import (`Config/AssetDatabase.json` `import.scale`), never on the actor. Height 1.6-2.0 m for a human, measured with `measure` or `entity_get` bounds.
2. The player is the template pawn `Content/Actors/Player.ncactor` (Character Movement; FPS: the first-person kit, [nucleon/first-person.md](nucleon/first-person.md)): swap its Mesh component's model (`component set`), keep the movement component.
3. Animation graph `.ncanim` through the MCP `anim_graph` tool (parameters, states, 1D / 2D blend spaces, transitions, notifies, root motion off unless the GDD wants it; `validate` before Play); `RetargetAnimations` when the clips come from another rig (UAL). Montages, foot IK, sockets only when the GDD needs them ([nucleon/gameplay-extra.md](nucleon/gameplay-extra.md)).
4. Materials: `nc_mat.py make skin|eye|hair|cloth` (Preintegrated Skin or Subsurface Profile, Eye, Hair cards, Cloth); each model is "written, never run" until a shot shows it: look at the PNG, fall back to `defaultLit` with the same textures if it renders black or flat, and file an inbox bug.
5. Check in Play: `animation_state` (graph state, parameters, clips) while a GDS test walks / runs / jumps from real keys; clip frames read (first, middle, extreme, last) from the game camera; `.gds/screenshots/050-characters-<name>-*.png`.
6. Faces and hair close-ups: a lab level of the game (turntable camera, neutral sun, the same head with two skin models side by side), after the engine team's Character Lab (`D:\NucleonTests\staging\characters\c0`, a generated test level, written 30 Nov 2026, not run yet) when it has numbers to compare with.
7. Enemies: navigation volume + `build {kind: navmesh}` job (or `command tools.build_navigation`), `nc.ai` controller (`AddAIController`, perception, State Tree or behavior tree in `Content/AI/*.lua` through `gameplay_assets`, `validate` first), one GDS test per behaviour; `gameplay_state {what: ai}` in Play shows what each one perceives.

## Change of direction

A character that slides round like a figurine is the first thing a player feels. Above walking speed a turn over 90 degrees has its own moment:

1. **Brake**, 2-4 frames: the body leans back against the run, the feet get ahead of the hips.
2. **Plant** one foot: it stays still in the world, the hips turn on that pivot foot, the head already looks the new way.
3. **Push out**: the first step is the longest. The speed of the game and the speed of the clip change on the same frame.

The controls answer at once: the brake is what is seen, never a delay on the key. Check: record the turn from the game camera and from the side, step the frames; the planted foot moves less than 2 cm in the world.

## Unity setup (worker `characters`)

1. Copy chosen FBX/GLB to `<meshes>/Characters/<pack>/`. Copy UAL clips to `<meshes>/Characters/UAL/` if using a rig without clips.
2. `return GDS.Characters.SetHumanoidFolder("<meshes>/Characters/<pack>");` → Humanoid rig, loop on all clips except death.
3. `return GDS.Characters.ListClips();` → pick names.
4. `return GDS.Characters.BuildController("Player", "Idle", "Walk", "Run", "Jump", "Attack", "Hit", "Death");` → `<animations>/Player.controller` (Speed blend tree + triggers). Missing clip names come back in `missingClips`; pick another or omit.
5. `return GDS.Characters.MakePrefab("Knight.fbx", "<animations>/Player.controller", "char_player");` → prefab with Animator + CharacterController sized from bounds.
6. Wire `PlayerController` (template) → `animator.SetFloat("Speed", velocity.magnitude)`, `SetTrigger("Jump")`.
7. Enemies: same controller pattern (`char_enemy_*`) + NavMesh: run skill **`initialize-ai-navigation`** (installed) → NavMeshSurface bake, `NavMeshAgent` on enemies, one `EnemyChase.cs` (set destination = player if distance < aggro).
8. Scale check: player bounds height 1.6–2.0 m (Geometra). If not, fix `SetImportScale` on the pack folder, not the prefab.
9. Screenshot Play Mode `.gds/screenshots/050-characters.png` with the character walking (Speed > 0). Gate `.gds/gates/09-characters.md` with the JSON returns.

Rules: Humanoid, not Generic, for anything that will use UAL/Mixamo clips. Root motion off (CharacterController drives). One character family per slice (KayKit chars with KayKit kits; Kenney with Kenney; UBC with any low-poly).
