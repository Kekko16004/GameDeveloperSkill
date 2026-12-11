# Web loop — `engine: web` (Babylon.js + Rust/WebAssembly)

A 3D game in the browser, desktop and phone. Same GDD, workers, contract and gates as the other engines; the bridge is files, `cargo`, `bun` and a Playwright-driven page. Adapted from the web guide of mango-gamedev (MIT). Base to copy: [`templates/web/`](../templates/web/README.md) (a floor and a block that turns, no game).

## Requirements (`scripts/doctor.ps1` does not check the web tools yet: the project worker runs the `ping` verb and reports what is missing)

- Node (for tooling), **bun** (`bun -v`), **Rust** with the `wasm32-unknown-unknown` target (`rustup target list --installed`), **`wasm-bindgen` CLI at the version `page/wasm/Cargo.toml` pins** (`wasm-bindgen --version` equals the crate's `=0.2.x`), **Python 3.10+** (design tests, gate), **Playwright Chromium** (full, not the headless shell: `bunx playwright install chromium`).
- Optional: Blender (`models/make_block.py`) or NModeller for models; `models/make_block_plain.py` needs neither. `wasm-opt` shrinks the wasm when present.
- A missing tool is reported by name; the worker installs it only if small (`rustup target add`, `cargo install wasm-bindgen-cli --version X --locked`), else asks. On a nearly full C: point `CARGO_HOME`, `RUSTUP_HOME`, `CARGO_TARGET_DIR`, `BUN_INSTALL_CACHE_DIR`, `PLAYWRIGHT_BROWSERS_PATH`, `TMP` at another drive.

## The stack and why

Babylon.js draws (WebGPU when the browser has it, WebGL2 otherwise, same scene). TypeScript + Vite + bun for the page. **The rules in Rust**, compiled with `wasm-bindgen --target web`, in a crate of their own with `cargo test`: pure, deterministic (a seed, a fixed 1/60 step), no drawing; a small game with light rules may keep them in tested TypeScript under the same conditions. Models from Blender/NModeller as glTF binary, compressed by script. Why: the rules are testable without a browser and one deterministic core makes `render_game_to_text` / `advanceTime` playtests exact.

## Adapter verbs (paste into [engines.md](engines.md))

| verb | web |
|---|---|
| **ping** | `bun -v`, `cargo -V`, `wasm-bindgen --version`, `bunx playwright --version` all answer |
| **build** (spec → scene) | `cd page && bun run build` (cargo release → wasm-bindgen → vite → `dist/`); models `models/*.py` → `page/public/*.glb`; level = scene data JSON the page reads |
| **lint** → `{"issues":0}` | `python scripts/web_gate.py PROJECT --out .gds/lint/scene-lint-web.json` (see Gate lines) |
| **shot** | `cd tools && bun run measure.ts ../page/dist NAME --runs 1 --seconds 5 [--device phone] [--query "clock=script&seed=7"]` → `tools/results/NAME-1-desktop.png` / `-phone.png` |
| **test** | design `python -m unittest discover -s design -t .`; rules `cargo test --manifest-path rules/Cargo.toml`; page `bunx tsc --noEmit` + `bun test`; the game's own playtest through `render_game_to_text` / `advanceTime` |
| **play** | `cd page && bun run dev` (http://localhost:5173), or the built page under `measure.ts`; scripted play with `?clock=script` + `advanceTime(ms)` |
| **lock** | one writer per project folder; two builds into one `dist/` or `page/src/wasm/` at once corrupt it, so one `bun run build` at a time (parallel workers take turns; the `lock` verb of the other engines has no web tool yet) |
| **package** (only if asked) | `cd page && bun run build`; ship `dist/` (static host, itch.io zip; paths are relative) |

## The bridge between Rust and the page

- **One call per frame**: `game.frame(elapsedMs, ...input)` steps the rules (fixed step, at most 5 per frame); never one call per object.
- The page reads positions or ready-made instance matrices through **`Float32Array` views on `wasm.memory.buffer`**, rebuilt when the buffer object changes (memory grew); then `thinInstanceBufferUpdated`.
- The page keeps **no copy of the rules' numbers**: a script writes them into a JSON the page loads; a test fails when they differ.
- **Versions**: crate `wasm-bindgen = "=0.2.x"` equals the CLI's; on mismatch `cargo update -p wasm-bindgen --precise <cli version>`. Release profile: `opt-level=3, lto="fat", codegen-units=1, panic="abort"`, then `wasm-opt -O3`.

## Babylon traps

- Import `@babylonjs/loaders/glTF/2.0/glTFLoader` as well as `glTFFileLoader`, or loading fails with "Unsupported version: 2.0".
- `Mesh.clone()` shares geometry and thin-instance buffers live on it: `makeGeometryUnique()` on the clone first. Nothing warns.
- A multi-material glTF loads as several meshes: `Mesh.MergeMeshes(..., true, ..., true)` before instancing. `scene.useRightHandedSystem = true` and single-sided materials, or merged meshes come out inside out (a double-sided material hides it as bad lighting).
- Thousands of copies: thin instances. Static scenery: merged and frozen. No SSAO on phones: bake occlusion.
- Cascaded shadows: set `shadowMaxZ` (the skeleton uses 60) or they are coarse near the camera.

## Quality levels

Levels `minimal|low|medium|high` (table in `page/src/quality.ts`: texture scale, shadows and cascades, bloom, max pixel ratio, far-draw of small things). `?quality=low` forces one, `?with=bloom:0` changes one setting, `?target=33.3` the frame target. **On the device itself** (phone included), with `?quality=auto` or nothing: the page loads the lightest level, measures ~3 s, predicts each next level from **ratios measured against the lightest** (`measure.ts --ratios` writes `quality-ratios.json`), tries the highest that should fit 16.6 ms at p95, measures it, and keeps the result in `localStorage` for a day (same device kind). When the lightest is near the target (the frame time may be the display's refresh, e.g. a 60 Hz phone) it climbs one level at a time and measures each instead. Choice and per-level cost: `window.__quality` and `render_game_to_text()`. `qualityPlan` is pure: `cd page && bun test`.

- **Real phone over the LAN**: `cd page && bun run dev:lan`, open `http://<PC address>:5173/?quality=auto` on the phone (same Wi-Fi, firewall port open); read `window.__quality` by remote debugging (chrome://inspect, Safari Web Inspector), or force levels and judge by eye.
- **WebGPU needs a secure context** (https or localhost): a phone on plain http gets WebGL2, which most phones run anyway. Test both; https on the LAN needs a tunnel or local certificate.
- **iPhone memory**: Safari reloads pages that take too much: keep the first load small, lower `textureScale` and `maxPixelRatio` first.

## Pictures and frame times without a window

`tools/measure.ts` serves `dist/`, waits for `__ready` then `__quality.done`, takes frames for N seconds, prints median/p95/p99 with the **spread over `--runs`** (regression threshold = that spread, never auto-judged), the quality decision, weight, adapter, and pictures at desktop and phone width. Windows: full Chromium (`channel: "chromium"`; the headless shell lacks `dxcompiler.dll`, WebGPU fails), flags `--enable-unsafe-webgpu --enable-features=WebGPU,Vulkan --use-angle=d3d11 --ignore-gpu-blocklist --disable-gpu-vsync --disable-frame-rate-limit`; several GPUs: `GPU_LUID=<low part of the LUID>` (under `HKLM\SOFTWARE\Microsoft\DirectX`, changes at reboot), check the printed adapter. `--device phone` = 390x844, scale 3, touch, mobile UA; `--cpu-throttle N` slows the main thread only, not the GPU.

## Phases mapping

| phase | web |
|---|---|
| project | copy `templates/web/` into the content folder; run the commands of its README once (design, cargo, bun, measure) before anything else |
| greybox / world-gen | boxes drawn from a scene JSON; seeded generation in the rules crate (`?seed=`), output as data; playtest by `advanceTime` + `render_game_to_text` |
| level-build | **scene data JSON** (`page/public/levels/*.json`: id, position, rotation, kind) written from the blueprint and read by the page; the same file the rules read for collisions; thin instances per kind |
| hero-asset | model script (Blender, NModeller, or `make_block_plain.py`-style) → `.glb` → `gltf-transform optimize` (meshopt geometry, KTX2 textures) into `page/public/`; one command redoes only what changed; single-sided materials |
| lookdev / characters | lights, fog, tonemapping in the page, quality levels decide shadows and bloom; characters as glTF with skeleton and `AnimationGroup`s; pictures at both widths |
| systems | in the rules crate, one verb = a function + a `cargo test`; the page only forwards input |
| ui | designer mock → plain HTML/CSS in the page over the canvas (touch targets 44 px+); the user still picks the variant |
| audio / juice | Babylon `Sound`, unlocked by the first touch, small clips; particles, shake, post effects gated by quality level |
| playtest | scripted runs through `?clock=script`, `advanceTime(ms)`, `render_game_to_text()`; then a real phone |

## Gate lines (identical to other engines)

The same `.gds/gates/NN-*.md`, same evidence rules, same `lint:` line. For web the line is the gate script's count:

```
python scripts/web_gate.py PROJECT [--root DIR] --out .gds/lint/scene-lint-web.json --lint-line   # prints: lint: {"issues":0}
```
`issues` = failed checks among design tests, `cargo test`, `bunx tsc --noEmit`, `bun test` (each only when present; a missing tool goes to `skipped`, `--strict` makes it an issue). Missing line or `issues > 0` = FAIL retry. Plus the pictures at both widths and the `measure.ts` summary when the phase touches rendering.

## Optimization row (paste into [engines.md](engines.md), loop: [optimization.md](optimization.md))

| step | web |
|---|---|
| **vsync off** | Chromium flags `--disable-gpu-vsync --disable-frame-rate-limit` (set by `measure.ts`); a p50 on 16.7/33.3 ms means vsync is still on |
| **measure** | `bun run measure.ts ../page/dist NAME --runs 3 --seconds 20 [--device phone --cpu-throttle 4] [--query quality=high]`: p50/p95/p99, spread over runs, `__quality` costs |
| **attribute** | `?quality=` / `?with=key:0` one setting at a time; Babylon Inspector, Chrome Performance panel, Spector.js (draw calls), `scene.getActiveMeshes()` |
| **scene counts** | `scene.getActiveMeshes().length`, draw calls through Babylon's `SceneInstrumentation` (`drawCallsCounter`), `scene.getTotalVertices()`, page weight raw/gzip (printed by measure) |

## engine_gap (honest list)

Run on Windows 10, NVIDIA GPU (WebGPU), on the skeleton: design tests, `cargo test`, wasm target + `wasm-bindgen-cli 0.2.130`, `bun install` / `bun test` / `bunx tsc --noEmit` / `bun run build`, `make_block_plain.py`, Playwright Chromium, `measure.ts` (desktop, `--device phone --cpu-throttle`, forced and auto quality in both climb and predict modes, `--ratios`), `web_gate.py` and its tests.

**Documented only, not run**: Blender `make_block.py`, `wasm-opt`, gltf-transform/KTX2, the WebGL2 fallback, a real phone (LAN, iPhone memory, touch), Safari, `GPU_LUID`, the Emscripten/C++ route, Linux/macOS. The throttle models CPU only; the skeleton's ratios are empty (too light to measure). The first worker that touches one of these records `engine_gap:` in its gate and fixes this page.
