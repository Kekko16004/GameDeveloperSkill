# Optimization loop (every engine, every genre)

One loop, used by the perf gate (`perf:` in [gates.md](gates.md) 25b), by any worker whose gate misses the budget and by the parent at every engine update. Commands per engine: [engines.md](engines.md) "Optimization row"; Nucleon step by step: [nucleon/perf.md](nucleon/perf.md). Owner of the numbers: `gd-qa-performance` ([specialists.md](specialists.md)).

**Budget: two limits, never one.** `targetFps` from the GDD gives the frame, `1000/targetFps` ms. Ask nothing.

| | Limit | At 60 fps | What a miss means |
|---|---|---|---|
| **Median** | 85 % of the frame | 14.2 ms | the usual frame costs too much: no room for the busy moment or a slower machine |
| **p95** | the frame | 16.7 ms | it stutters where the action is, even with a good median |

The peaks (p99, longest frame, frames over 33 and 50 ms) are read next to them, never judged alone: name what was happening (landing, door, first shot, level load). A mean FPS under the target fails too, a good mean proves nothing. **A number counts only with its conditions**: the same route with the heaviest event of the scene inside it, 3 s of warm-up and 30 s recorded, shaders and loading finished, vsync and frame cap off, top preset at native resolution, a real GPU, a build (or Play, said so), nothing else running. A software renderer proves pictures, never a cost: write `N/D`.

**The top quality preset at native resolution is the thing measured: never lower quality or resolution, never switch on an upscaler, frame generation or dynamic resolution to pass the gate** unless the owner chose it in `DECISIONI.md`.

**What every measurement reports** (any engine, the same record `.gds/perf/<gate>.perf.json` and the same `perf:` line): mean FPS; frame ms mean, median, p95, p99, longest (and 1 % low); GPU ms and CPU ms with the main and render threads when the engine gives them; bound (gpu / cpu / present); the top culprit (the heaviest GPU pass or CPU zone, or the advisor's first finding with its cost); the conditions (resolution, quality, upscaler off, vsync off, the engine switches that differ from default, build); the capture file. Before -> after for every fix.

**Loop**
1. **Measure** in the real scene, along the fixed route (same camera path or input walk every time), **vsync off**, native resolution, no other engine process and no other editor task running (Nucleon [nucleon/core.md](nucleon/core.md) §11). Capture a profile (Nucleon `.ncprof`, Unity Profiler `.data`, Unreal Insights `.utrace`, Godot profiler export), not only a frame counter. The first run of a scene is the stored baseline (`.gds/bench/<name>.baseline.json` / the first perf record).
2. **Attribute**: CPU bound, GPU bound or Present/vsync bound; then which pass or system (shadows, GI, post, scripts, culling, streaming, physics, UI, animation). Use the engine's advisor when it has one (Nucleon `perf_check`, then `stats_get` / `object_stats` for counts). A number with a warning (other engine run, refresh-locked, software renderer, too few frames, DRED or a debug switch on) is not a measurement: repeat it.
3. **Fix the largest waste first**, in this order: (a) content waste (instances or triangles where the player cannot see or reach, missing occluders in interiors, duplicate materials, huge textures, lights without range) ; (b) game code (per-frame allocations, scans, scripts on every entity, synchronous saves); (c) engine settings that lose no visible quality; (d) an engine problem: repro + engine inbox file ([nucleon/core.md](nucleon/core.md) §12) with the numbers, path in `engine_issues:`; do not work around it silently.
4. **Remeasure after each fix** against the stored baseline: keep a fix only if the number moved more than the run-to-run spread; a fix that changes the picture needs the shot compared (look check) in the same gate.
5. **Stop** at the budget, or report what remains: the largest remaining cost, what was tried and the numbers. Update the baseline only for a measured improvement.

**Regression threshold, from the noise (not guessed).** Idea from mango-gamedev's frame-time gate (MIT, [docs/PROVENANCE.md](../PROVENANCE.md)). To judge a change (a gate, a merge, an engine update) take at least two runs before and two after (three each when a run is short), same device and nothing else running, same route, same frame cap, vsync off:
- The **median** frame time is the fine measure; **p99** sits between; the **longest frame** varies a lot between equal runs and only catches a new stutter. If only the longest frame looks worse, run two more before looking for a cause.
- The threshold is the **spread of the runs before** the change: a place that got worse by more than the before-runs differ from each other is a regression (the 5 % of the checkpoint stays as the floor when the spread is smaller). Not "5 % because it sounds right".
- A place measured on one side only (a new room, a new level) is not judged by the tool: its numbers are read and reported with the conditions.
- The table (place, before median/p99, after median/p99, spread, verdict) goes in the gate next to `perf:`. The device is the kind the players have; a phone or handheld game is measured on one.

**Where it is wired.** Nucleon: the profiler gate ([nucleon/perf.md](nucleon/perf.md)), `ncli bench` as the fallback and the baseline compare; the parent reads the record and the `trusted` flag at every scene gate and every engine update; a worker's "faster" without numbers is not accepted. The panel shows the latest record (FPS, p95, p99, culprit). Gate fields: `perf:`, `scene: {instances, drawCalls, outOfReach}`. A missed budget is a FAIL with the attribution and the next fix, not an owner question.
