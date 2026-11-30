# Engines — the user picks, the skill adapts

**The engine is the user's choice, always.** It is the first question of the GDD (Q0) and nothing overrides it: not the style, not the genre, not the hardware. The skill gives facts (what each engine does well for this game, what it costs), never picks. **Nucleon is the default and is proposed first** (owner decision 2026-11-30: the skill is built around it: game specialists, one editor per level, the engine inbox, profiler gates); Unity, Unreal and Godot follow (`config.json` `engines.preferred` orders them) and get the same tasks, gates, panel, specialists and optimization loop through their rows below. Q0b, in the same turn, is the content folder ([gdd-interview.md](gdd-interview.md), [project-attach.md](project-attach.md)).

| engine | use it for (the skill's notes, not a rule) | bridge | deterministic layer | loop |
|---|---|---|---|---|
| `nucleon` (default) | 3D PC games, Lua gameplay, modern lighting (Lumen/Nanite-like), HTML/CSS UI, text assets git can diff, procedural worlds, terrain caves, sublevels built in parallel, a profiler the gates read; 2D templates (young) | `scripts/ncli.py` → editor MCP (HTTP or stdio); any tool: `ncli tool NAME --args JSON`; the tool list of the build: [nucleon/tools.generated.md](nucleon/tools.generated.md) (`ncli sync` regenerates it) | `ncli build` specs + `templates/nucleon` (test harness) | [nucleon-loop.md](nucleon-loop.md) |
| `unity` | everything; strongest kit/CC0 pipeline, 2D, voxel, WebGL/mobile | Unity CLI `unity command gds_*` (+ CoplayDev MCP fallback) | `templates/Editor/GDS` + `Runtime/GDS` | [unity-loop.md](unity-loop.md), [unity-cli.md](unity-cli.md) |
| `unreal` | photoreal, Megascans/Fab, big landscapes | Unreal 5.8 MCP (first-party) + `gds_ue.py` | `templates/unreal/gds_ue.py` | [unreal-loop.md](unreal-loop.md) |
| `godot` | small 2D/3D, web export, open source | a Godot MCP addon if the project has one, else files + `godot --headless` | none yet (specs written as `.tscn` by script) | [godot-loop.md](godot-loop.md) (minimal) |

## The adapter contract (what every engine must give a worker)

Every phase in [workers.md](workers.md) talks to the engine only through these eight verbs. A worker reads the row of its `ENGINE=` and never mixes rows.

| verb | nucleon | unity | unreal | godot |
|---|---|---|---|---|
| **ping** | `ncli ping` (`state`: the raw editor state) | `unity command gds_ping` | MCP `list_toolsets` + `gds_ue` import | `godot --headless --version` |
| **build** (spec → scene) | `ncli build spec.json` / `cycle` (+ `worldgen`, `landscape`, `exe run-lua` world scripts; `entity add` for one-offs; cameras, `instances`, render flags in the spec) | `gds_build` / `gds_world` / `gds_village` | `gds_ue` + PCG | script writes `.tscn` |
| **lint** → `{"issues":0}` | `ncli lint --write .gds/lint/scene-lint-<level>.json` | `gds_lint` | `gds_ue.lint` | `godot --headless --check-only` + scene scan |
| **shot** | `ncli shot` / `camera shot NAME out.png` | `gds_shot` / `screenshot` | `gds_ue.shot` | `--write-movie` frame / viewport capture |
| **test** | `NC_GDS_TEST=1` + `ncli play-test --expect "GDS-TEST DONE ... fail=0"`; on a package `ncli run-game <dir> --gds-test` | `run_tests` (EditMode/PlayMode) | automation tests toolset | GUT / `godot --headless -s` |
| **play** | `ncli play-test` (`play_world` edits the running game) | `editor_play` | PIE toolset | `godot --headless` run |
| **lock** | per run, automatic; **one editor per level or sublevel** (`--lock-level`), up to `ncli lock max-parallel` editors, which scales with the machine ([nucleon/core.md](nucleon/core.md) §11) | `scripts/unity-lock.ps1` (one editor per project) | one MCP client (same rule) | one editor |
| **package** (only if asked) | `ncli exe package --config Development\|Shipping` (or the `build` job) + `run-game` | Unity build | UAT | `godot --export-release` |

## Optimization row (loop: [optimization.md](optimization.md))

Measure with vsync off in the real scene, moving, top preset, native resolution; same walk every time.

| step | nucleon | unity | unreal | godot |
|---|---|---|---|---|
| **vsync off** | `ncli perf-gate` / `bench` do it (`NC_D3D12_VSYNC=0`; native: `graphics.upscaling = native`) | `QualitySettings.vsyncCount = 0`, `Application.targetFrameRate = -1` | `t.MaxFPS 0`, `r.VSync 0` | `DisplayServer.window_set_vsync_mode(VSYNC_DISABLED)`, `Engine.max_fps = 0` |
| **measure** (FPS, frame ms mean/p95/p99, CPU/GPU) | `ncli perf-gate --out .gds/perf/<gate>.perf.json` (a `.ncprof` read with `profile_read`; [nucleon/perf.md](nucleon/perf.md)); fallback `ncli bench` (baseline in `.gds/bench/`) | `FrameTimingManager` (CPU/GPU frame time) in a PlayMode test over the fixed walk, Profiler capture saved as `.data` | `stat unit` + `stat gpu` over the walk, an Unreal Insights trace (`-trace=cpu,gpu,frame`) | monitors `TIME_PROCESS`, `RENDER_*`; `RenderingServer.viewport_get_measured_render_time_cpu/gpu` |
| **attribute** (which pass or system) | `perf_check` (Performance Advisor), `profile_read worst`, the GPU passes of the capture, `tools/nucleon-bench` | Profiler (CPU) + Frame Debugger / RenderDoc (GPU, draw calls) | `ProfileGPU`, Insights, `stat scenerendering` | Visual Profiler, `--print-fps`, monitors |
| **scene counts** | `stats_get`, `object_stats level`, `memory_stats`, the `scene:` line of `lint` | Stats window / `UnityStats` | `stat rhi`, `stat memory` | monitors `RENDER_TOTAL_DRAW_CALLS_IN_FRAME` |

Only the Nucleon `bench` / `profile` routes have been run by the skill (the profiler tools are newer than any run, nucleon/perf.md); the Unity, Unreal and Godot rows are the engines' documented commands, **not run here**: the first worker that uses one fixes this table if it is wrong.

Gates are identical across engines: the same `.gds/gates/NN-*.md`, the same `lint:` line, the same evidence rules. "Engine X does not support Y" is written in the gate as `engine_gap:` with the workaround; it never silently lowers the bar.

## Style is independent of the engine

`style:` picks assets, look and art-review focus ([styles.md](styles.md)); the engine renders it. Known limits the skill tells the user once, at Q0, without deciding for them:

- `realistic` on Unity URP = stylized-realistic; Nucleon modern lighting and Unreal go further.
- `2d-pixel`: Unity (2D URP) or Godot are proven; Nucleon has 2D templates (`platformer-2d`, `topdown-rpg-2d`) and a 2D toolkit that are young (written late November 2026): say so, the user decides; Unreal is 3D-first.
- `voxel`: Unity has `GDS.VoxelWorld`; elsewhere voxel meshes come from VoxelAI/Blender as models.
- WebGL / mobile target: Unity or Godot.

## What changes per engine in the pipeline

Nothing in the order of phases, the contract, the parallel scheduler or the gates. Per engine only: the bridge commands, the language of `systems` (C# / Lua natives / Blueprint-C++ / GDScript), the UI target (UI Toolkit UXML / web page on CEF (NUI; RmlUi legacy) / UMG / Control scenes) and the asset import step.
