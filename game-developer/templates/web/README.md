# Web game skeleton

The technical base of a browser game, with no game in it: a floor and a block that turns. Copy this folder into the game's
and build on it. Adapted from the skeleton of mango-gamedev (MIT); the quality levels, the phone measure and the gate are
additions. The engine guide is [`references/web-loop.md`](../../references/web-loop.md).

| Folder | What it holds |
|---|---|
| `design/block/` | the block as data (`block.json`), what follows from it (`plan.py`) and the tests that it holds together |
| `models/make_block.py` | builds the block in Blender from its design (beveled) |
| `models/make_block_plain.py` | the same file name with the standard library only (a plain box): for a machine without Blender |
| `rules/` | the rules, a plain Rust crate with tests: deterministic, a fixed step, no drawing |
| `page/` | Babylon.js, TypeScript and Vite; `page/wasm/` hands the rules to the browser, one call per frame |
| `page/src/quality.ts` | the quality levels and the choice, pure, tested by `bun test` (`quality.test.ts`) |
| `page/src/quality-apply.ts` | puts a level's settings on the Babylon scene (pixel ratio, shadows, bloom, far-draw of small things) |
| `page/src/quality-ratios.json` | what each level costs next to the lightest; empty until measured (`--ratios`) |
| `tools/measure.ts` | loads the built page without a window, measures frame times, takes pictures at desktop and phone width |

## Needs

Python 3.10 or later, bun, Rust with the `wasm32-unknown-unknown` target (`rustup target add wasm32-unknown-unknown`),
`wasm-bindgen-cli` in the version `page/wasm/Cargo.toml` pins (`cargo install wasm-bindgen-cli --version 0.2.130 --locked`),
Playwright's Chromium (`bunx playwright install chromium`). Blender is optional (`make_block_plain.py` needs none);
`wasm-opt` is used when it is on the path.

## Commands

From this folder (Git Bash on Windows; `python` is the Windows launcher's, `cygpath -w` turns a path into a Windows one):

```
python -m unittest discover -s design -t .
cargo test --manifest-path rules/Cargo.toml
python models/make_block_plain.py page/public
#   or, with Blender:  PYTHONPATH=. blender -b --factory-startup --python-use-system-env -P models/make_block.py -- "$(cygpath -w "$PWD/page/public")"
cd page && bun install && bun test && bunx tsc --noEmit && bun run build && cd ..
cd tools && bun install && bunx playwright install chromium && bun run measure.ts ../page/dist check --runs 1 --seconds 5
python <skill>/scripts/web_gate.py . --out .gds/lint/scene-lint-web.json      # the four checks above in one call
```

To open it: `cd page && bun run dev`, then http://localhost:5173 (`?quality=low`, see below).

Windows and Git Bash notes: on a nearly full C: drive put the caches elsewhere (`CARGO_HOME`, `RUSTUP_HOME`,
`CARGO_TARGET_DIR`, `BUN_INSTALL_CACHE_DIR`, `PLAYWRIGHT_BROWSERS_PATH`, `TMP`/`TEMP`). `wasm-bindgen` (CLI) and the crate must be
the same version. If `cargo` is not found in Git Bash, add `~/.cargo/bin` to `PATH`.

## Measuring

```
cd tools
bun run measure.ts ../page/dist run1 --runs 3 --seconds 20                       # desktop, the page chooses its quality level
bun run measure.ts ../page/dist low --query "quality=low"                        # a level forced through the address
bun run measure.ts ../page/dist low --query "quality=high&with=bloom:0"          # a level with one setting changed
bun run measure.ts ../page/dist phone --device phone --cpu-throttle 4            # a phone-sized, touch, mobile-UA page; CPU 4x slower
bun run measure.ts ../page/dist ratios --runs 3 --seconds 10 --ratios            # all four levels; writes results/ratios-ratios.json
```

- `--device phone`: 390x844 at device scale 3, touch, a mobile user agent. `--cpu-throttle N` slows the page's main thread N
  times (CDP `Emulation.setCPUThrottlingRate`); it does not slow the GPU, so it models a weak phone CPU, not a weak phone GPU.
  A picture is taken at both widths for every run (`results/<label>-<run>-desktop.png` and `-phone.png`): look at both.
- `--query` takes any query string the page reads: `quality=low|minimal|medium|high|auto`, `with=bloom:0,maxPixelRatio:1`,
  `target=33.3`, `seed=`, `clock=script`.
- The tool waits for `__ready` and then for `__quality.done`, so frames are taken after the page has chosen its level.
  It prints the quality decision and the cost per level (measured or predicted).
- Frame times: median (p50), p95 and p99 per run; the summary shows the median over the runs and the spread (largest minus
  smallest). **Regression threshold = the spread of the runs**: a later change counts only when p50 or p99 moves by more than
  that, same device, same flags, same throttle, same query. The tool does not judge; with fewer than 3 runs the spread says little.
- Flags and the GPU: `--disable-gpu-vsync --disable-frame-rate-limit` so frame times are the work's; `GPU_LUID=<low part of a
  card's LUID>` picks one of several cards. A p50 on a display interval (16.7 / 33.3 ms) means vsync is still on.
- `--ratios` measures each level and writes the ratios to put in `page/src/quality-ratios.json` (`"measured": true`); with them
  the page predicts a level's cost from the lightest and measures only the one it will keep (see below).

## What the page exposes

- `window.__ready` and `window.__readyAt` after the first drawn frame, `window.__backend` (`webgpu` or `webgl2`).
- `window.__quality`: `{mode, source, done, level, settings, targetMs, rejected, costs, measured, reason}`. `source` is
  `forced` (address), `stored` (a decision under a day old on this device), `measuring`, or `measured`; `costs` is p95 per level,
  measured or predicted; `measured` is median/p95/p99 of the frames taken at each level tried; `done` turns true when the level
  will no longer change by itself.
- `window.render_game_to_text()`: the state as JSON (`t`, `angle`, `backend`, `quality.{level,source,done,targetMs}`).
- `window.advanceTime(ms)`: runs the whole steps `ms` holds; from then on real time no longer moves the game.
- `?clock=script` starts with the clock already stopped. `?seed=` is for the game's own random numbers (the skeleton has none;
  pass it to the rules crate's constructor when it has).
- `?quality=minimal|low|medium|high` forces a level; `?quality=auto` or nothing chooses; `?with=key:value,...` changes
  settings (`textureScale`, `shadows`, `cascades`, `shadowMap`, `bloom`, `maxPixelRatio`, `farDraw`; booleans as 0/1);
  `?target=33.3` changes the frame target (default 16.6 ms at p95).

## Quality levels

`page/src/quality.ts` holds the table `LEVELS` (what each level takes away), `parseQuality` (the address), `qualityPlan` (the
choice, a pure function of what was measured) and `readStored` (the one-day memory in `localStorage`, valid for the same device
kind and target only). Without a forced level the page loads the lightest level, measures ~3 s of frames, and asks `qualityPlan`
what to try next:

- With measured ratios (`quality-ratios.json`) and a lightest level well under the target, the cost of a level is the lightest's
  times its ratio, corrected by how far the last level measured here came out from its prediction; the highest level predicted to
  fit is tried and measured.
- Otherwise (no ratios, or the lightest is near the target, where the frame time may just be the display's refresh) it climbs one
  level at a time, measuring each, and stops at the first one over target (p95 > target x 1.1).
- At most one measure per level; the result is kept for a day.

`textureScale` is read through `scaledSize(px, settings)`: whatever makes or loads a texture asks it (the skeleton has none).
`markSmall(mesh)` tags a mesh that may vanish beyond `farDraw`. Tune the table for the game; keep the structure.
Tests: `cd page && bun test` (no browser needed).
