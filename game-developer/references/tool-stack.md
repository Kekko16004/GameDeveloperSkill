# Tool stack — default for the whole game

Not a question: the parent copies it into `GDD.md` "Tool stack" for the engine chosen ([engines.md](engines.md)). One table covers **every later worker**; the hardware is detected, not asked. The rows name the Unity tools; the other engines are in [engines.md](engines.md).

Recommended (free, unlimited, already wired):

| Job | Tool | Why this one |
|---|---|---|
| Engine | the owner's answer: Unity 6 URP · Nucleon · Unreal 5.8 · Godot 4 ([engines.md](engines.md)) | One engine per game, never re-picked by style |
| Editor bridge | Unity CLI (`unity command gds_*`); Nucleon `scripts/ncli.py` (editor MCP via HTTP/stdio, batches, PNG to disk); Unreal MCP (5.8); Godot headless | Fast, JSON, few tokens ([unity-cli.md](unity-cli.md), [nucleon-loop.md](nucleon-loop.md), [unreal-loop.md](unreal-loop.md)) |
| World | `GDS.World` spec (terrain / island / dungeon / cave / voxel) | Seeded, rebuildable ([world-gen.md](world-gen.md)) |
| Deterministic layer | `<content>/Editor/GDS/*` ([gds-editor.md](gds-editor.md)) | Buildings from JSON, lint, lookdev, characters, VFX — no LLM eyeballing |
| Buildings / rooms | blueprint JSON → `GDS.LevelBuilder` (kit) / `GDS.PB` (ProBuilder shells) | One call per building; pivot-agnostic; door/window gaps without CSG |
| Modular look | the game's own kit ([original-kit.md](original-kit.md)); with `kit: free` **one** family: Kenney zips **or** KayKit GitHub **or** Quaternius MegaKit Standard **or** Synty POLYGON Starter (Asset Store, `assetStore`) | Same palette, snap |
| Hero object, character, creature | `Tools/<asset>.forma` in NucleonModeller ([nmodeller.md](nmodeller.md)), skill `master-modeller`; library or gen3d models only if the GDD allows them | One script rebuilds it, judged in the engine |
| Look | `GDS.LookDev.Apply(<`lookdev` preset>)` + palette; optional toon (Delt06) / outline (CristianQiu) | Sun, fog, skybox/HDRI, ACES, bloom, AO, vignette in one call |
| Characters | KayKit / Kenney Animated / Quaternius UBC + UAL → `GDS.Characters` | Humanoid, Animator, CharacterController from code |
| Enemies / AI | skill `initialize-ai-navigation` + `NavMeshAgent` | Already installed |
| VFX | `GDS.VFX` + `manage_vfx` (+ Cartoon FX Free if `assetStore` yes) | Stylized prefabs from code |
| Voxel games | VoxelAI MCP | Only if GDD style=voxel |
| UI | 3-4 variants over a real picture → the engine's own UI ([ui-bridge.md](ui-bridge.md)) | Born from the world of the game |
| Audio | Kenney Audio CC0 + `AudioManager` | [audio-pipeline.md](audio-pipeline.md) |
| QA | `GDS.SceneLint` (issues 0) + Unity Play Mode + TerminalMCP WASD | Numbers, then real input |

Optional, chosen once in `gen3d` (never mid-pipeline):

| Tier | Needs | Use |
|---|---|---|
| `local` (Modly: Hunyuan3D-2mini / TripoSG / TRELLIS2) | NVIDIA ≥ 8 GB VRAM (detected, `hwdetect.py`) | hero props offline |
| `meshy` / `tripo` | API key in MCP env + credit budget | CoplayDev `generate_model` |

Never (unless user overrides in GDD and has the hardware/licence):

- meshes modelled or retouched by hand: the script changes and rebuilds
- placing walls/floors one by one with `manage_gameobject`, or ProBuilder MCP face-index edits for rooms
- Sloyd Guest, Blockbench / Dust3D (extra app, no gain)
- Quaternius Pro/Source paid zips, paid Asset Store packs, Fantasy Kingdom assets in a shipped build (non-commercial EULA)
- Mix two kit families in one room
- Unity official MCP / Unity AI (paywalled after 14 days) — CoplayDev covers it

Alternatives if CoplayDev is missing a tool: IvanMurzak Unity-MCP (Apache, extensions Terrain / Navigation / Splines / Timeline / ProBuilder) or AnkleBreaker unity-mcp-server (268 tools incl. terrain, NavMesh, CSG, Shader Graph; attribution licence). Do not run two Unity MCP plugins in the same project.

User may pick family + optional tiers. That lock is `GDD.md` → `## Tool stack`.
