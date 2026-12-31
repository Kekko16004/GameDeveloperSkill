# Engines — the user picks, the skill adapts

**The engine is the user's choice, always.** It is asked during the interview, when the talk reaches it ([gdd-interview.md](gdd-interview.md)) and nothing overrides it: not the style, not the genre, not the hardware. The skill gives facts (what each engine does well for this game, what it costs) and picks only when the choice was left to it ("the engine is up to you"): then the default, with the reason written (`direction.py decide --topics platform.engine --why`). **Nucleon is the default and is proposed first** (owner decision 2026-11-30: the skill is built around it: game specialists, one editor per level, the engine inbox, profiler gates); Unity and Web follow. **Unreal and Godot are experimental**: their rows are the engines' documented commands, not a road walked many times; they are offered only when the owner names them, with that sentence said once. All of them get the same tasks, gates, panel and specialists. The folders are shown in the same turn (D3, [project-attach.md](project-attach.md)).

| engine | use it for (the skill's notes, not a rule) | bridge | deterministic layer | loop |
|---|---|---|---|---|---|
| `nucleon` (default) | 3D PC games, Lua gameplay, modern lighting (Lumen/Nanite-like), HTML/CSS UI, text assets git can diff, procedural worlds, terrain caves, sublevels built in parallel, a profiler the gates read; 2D templates (young) | `scripts/ncli.py` → editor MCP (HTTP or stdio); any tool: `ncli tool NAME --args JSON`; the tool list of the build: [nucleon/tools.generated.md](nucleon/tools.generated.md) (`ncli sync` regenerates it) | `ncli build` specs + `templates/nucleon` (test harness) | [nucleon-loop.md](nucleon-loop.md) |
| `unity` | everything; strongest kit/CC0 pipeline, 2D, voxel, WebGL/mobile | Unity CLI `unity command gds_*` (+ CoplayDev MCP fallback) | `templates/Editor/GDS` + `Runtime/GDS` | [unity-loop.md](unity-loop.md), [unity-cli.md](unity-cli.md) |
| `unreal` (experimental) | photoreal, Megascans/Fab, big landscapes | Unreal 5.8 MCP (first-party) + `gds_ue.py` | `templates/unreal/gds_ue.py` | [unreal-loop.md](unreal-loop.md) |
| `web` | a 3D game in the browser, desktop and phone: Babylon.js (WebGPU / WebGL2), the rules in Rust compiled to WebAssembly (testable without a browser), quality levels the page measures on the device, Playwright pictures and frame times | `bun` + `cargo` + `wasm-bindgen` + Playwright Chromium; `scripts/web_gate.py` | `templates/web/` (a floor and a block that turns), Python design tests | [web-loop.md](web-loop.md) |
| `godot` (experimental) | small 2D/3D, web export, open source | a Godot MCP addon if the project has one, else files + `godot --headless` | none yet (specs written as `.tscn` by script) | [godot-loop.md](godot-loop.md) (minimal) |

## The adapter contract (what every engine must give a worker)

Every phase ([workers.md](workers.md) "Le fasi") talks to the engine only through these eight verbs. A worker reads the row of its `ENGINE=` and never mixes rows.

| verb | nucleon | unity | unreal | godot | web |
|---|---|---|---|---|---|
| **ping** | `ncli ping` (`state`: the raw editor state) | `unity command gds_ping` | MCP `list_toolsets` + `gds_ue` import | `godot --headless --version` | `bun -v` + `cargo -V` + `wasm-bindgen --version` + `bunx playwright --version` (all answer) |
| **build** (spec → scene) | `ncli build spec.json` / `cycle` (+ `worldgen`, `landscape`, `exe run-lua` world scripts; `entity add` for one-offs; cameras, `instances`, render flags in the spec) | `gds_build` / `gds_world` / `gds_village` | `gds_ue` + PCG | script writes `.tscn` | rules + page: `cd page && bun run build` (cargo release → wasm-bindgen → vite → `dist/`); models: `models/*.py` → `page/public/*.glb`; level = scene data JSON the page reads (see phases) |
| **lint** → `{"issues":0}` | `ncli lint --write .gds/lint/scene-lint-<level>.json` | `gds_lint` | `gds_ue.lint` | `godot --headless --check-only` + scene scan | `python scripts/web_gate.py PROJECT --out .gds/lint/scene-lint-web.json` (see Gate lines) |
| **shot** | `ncli shot` / `camera shot NAME out.png` | `gds_shot` / `screenshot` | `gds_ue.shot` | `--write-movie` frame / viewport capture | `cd tools && bun run measure.ts ../page/dist NAME --runs 1 --seconds 5 [--device phone] [--query "clock=script&seed=7"]` → `tools/results/NAME-1-desktop.png` and `-phone.png` |
| **test** | `NC_GDS_TEST=1` + `ncli play-test --expect "GDS-TEST DONE ... fail=0"`; on a package `ncli run-game <dir> --gds-test` | `run_tests` (EditMode/PlayMode) | automation tests toolset | GUT / `godot --headless -s` | design `python -m unittest discover -s design -t .`; rules `cargo test --manifest-path rules/Cargo.toml`; page `bunx tsc --noEmit` + `bun test`; the game's own playtest through `render_game_to_text` / `advanceTime` |
| **play** | `ncli play-test` (`play_world` edits the running game) | `editor_play` | PIE toolset | `godot --headless` run | `cd page && bun run dev` (http://localhost:5173), or the built page under `measure.ts`; scripted play with `?clock=script` + `advanceTime(ms)` |
| **lock** | per run, automatic; **one editor per level or sublevel** (`--lock-level`), up to `ncli lock max-parallel` editors, which scales with the machine ([nucleon/core.md](nucleon/core.md) §11) | `scripts/unity-lock.ps1` (one editor per project) | one MCP client (same rule) | one editor | one writer per project folder; two builds into one `dist/` or `page/src/wasm/` at once corrupt it, so one `bun run build` at a time (parallel workers take turns; the `lock` verb of the other engines has no web tool yet) |
| **package** (only if asked) | `ncli exe package --config Development\|Shipping` (or the `build` job) + `run-game` | Unity build | UAT | `godot --export-release` | `cd page && bun run build`; ship `dist/` (static host, itch.io zip, portal). `base: "./"` keeps paths relative |

## Optimization row (loop: [optimization.md](optimization.md))

Measure with vsync off in the real scene, moving, top preset, native resolution; same walk every time.

| step | nucleon | unity | unreal | godot | web |
|---|---|---|---|---|---|
| **vsync off** | `ncli perf-gate` / `bench` do it (`NC_D3D12_VSYNC=0`; native: `graphics.upscaling = native`) | `QualitySettings.vsyncCount = 0`, `Application.targetFrameRate = -1` | `t.MaxFPS 0`, `r.VSync 0` | `DisplayServer.window_set_vsync_mode(VSYNC_DISABLED)`, `Engine.max_fps = 0` | Chromium flags `--disable-gpu-vsync --disable-frame-rate-limit` (set by `measure.ts`); a p50 on 16.7/33.3 ms means vsync is still on |
| **measure** (FPS, frame ms mean/p95/p99, CPU/GPU) | `ncli perf-gate --out .gds/perf/<gate>.perf.json` (a `.ncprof` read with `profile_read`; [nucleon/perf.md](nucleon/perf.md)); fallback `ncli bench` (baseline in `.gds/bench/`) | `FrameTimingManager` (CPU/GPU frame time) in a PlayMode test over the fixed walk, Profiler capture saved as `.data` | `stat unit` + `stat gpu` over the walk, an Unreal Insights trace (`-trace=cpu,gpu,frame`) | monitors `TIME_PROCESS`, `RENDER_*`; `RenderingServer.viewport_get_measured_render_time_cpu/gpu` | `bun run measure.ts ../page/dist NAME --runs 3 --seconds 20 [--device phone --cpu-throttle 4] [--query quality=high]`: p50/p95/p99, spread over runs, `__quality` costs |
| **attribute** (which pass or system) | `perf_check` (Performance Advisor), `profile_read worst`, the GPU passes of the capture, `tools/nucleon-bench` | Profiler (CPU) + Frame Debugger / RenderDoc (GPU, draw calls) | `ProfileGPU`, Insights, `stat scenerendering` | Visual Profiler, `--print-fps`, monitors | `?quality=` / `?with=key:0` one setting at a time; Babylon Inspector, Chrome Performance panel, Spector.js (draw calls), `scene.getActiveMeshes()` |
| **scene counts** | `stats_get`, `object_stats level`, `memory_stats`, the `scene:` line of `lint` | Stats window / `UnityStats` | `stat rhi`, `stat memory` | monitors `RENDER_TOTAL_DRAW_CALLS_IN_FRAME` | `scene.getActiveMeshes().length`, draw calls through Babylon's `SceneInstrumentation` (`drawCallsCounter`), `scene.getTotalVertices()`, page weight raw/gzip (printed by measure) |

Only the Nucleon `bench` / `profile` routes have been run by the skill (the profiler tools are newer than any run, nucleon/perf.md); the Unity, Unreal and Godot rows are the engines' documented commands, **not run here** (the web column was run on Windows for what [web-loop.md](web-loop.md) `engine_gap` lists as run): the first worker that uses one fixes this table if it is wrong.

Gates are identical across engines: the same `.gds/gates/NN-*.md`, the same `lint:` line, the same evidence rules. "Engine X does not support Y" is written in the gate as `engine_gap:` with the workaround; it never silently lowers the bar.

## Style is independent of the engine

`style:` picks assets, look and art-review focus ([styles.md](styles.md)); the engine renders it. Known limits the skill tells the user once, at the engine question, without deciding for them:

- `realistic` on Unity URP = stylized-realistic; Nucleon modern lighting and Unreal go further.
- `2d-pixel`: Unity (2D URP) or Godot are proven; Nucleon has 2D templates (`platformer-2d`, `topdown-rpg-2d`) and a 2D toolkit that are young (written late November 2026): say so, the user decides; Unreal is 3D-first.
- `voxel`: Unity has `GDS.VoxelWorld`; elsewhere voxel meshes come from VoxelAI or NucleonModeller as models.
- WebGL / mobile target: Unity or Godot.

## What changes per engine in the pipeline

Nothing in the order of phases, the contract, the parallel scheduler or the gates. Per engine only: the bridge commands, the language of `systems` (C# / Lua natives / Blueprint-C++ / GDScript), the UI target (UI Toolkit UXML / web page on CEF (NUI; RmlUi legacy) / UMG / Control scenes) and the asset import step.
