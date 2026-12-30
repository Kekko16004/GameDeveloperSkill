# Nucleon loop — `engine: nucleon` (the default engine)

Nucleon is the engine proposed first (owner decision 2026-11-30, [engines.md](engines.md)). The pipeline does not change; the tools do. Nucleon is a C++17 engine with a UE5-like editor, Lua games (the **natives**, PascalCase, FiveM-style), a web game UI (HTML/CSS/JS on CEF), Jolt physics, landscape / foliage / water / terraform caves, a Lumen/Nanite-like renderer on D3D12 and an MCP server plus an agent command line built into the editor. Engine docs live in the engine repo (and in the editor as `nucleon://docs/<path>.md`): `docs/editor/MCP.md`, `docs/editor/CLI.md`, `docs/api/NATIVES.md`, `docs/engine/*.md`, `docs/editor/PLAYTEST.md`, `docs/manual/README.md`.

**This file is only the index.** A worker reads the files its phase needs (`config/phases.json` lists them per phase; `python scripts/context_budget.py --reads <phase> --engine nucleon`); the specialist that runs the phase is in [specialists.md](specialists.md):

| File | What is in it | Read it when |
|---|---|---|
| [nucleon/start.md](nucleon/start.md) | the one page every Nucleon worker reads: the two frames, your editor, the commands, engine gaps | every Nucleon worker |
| [nucleon/core.md](nucleon/core.md) | requirements, coordinates (Z up trap), rules, **parallel editors and level locks (§11)**, **engine inbox (§12)** | every Nucleon worker |
| [nucleon/bridge.md](nucleon/bridge.md) | `ncli.py`: transport, hidden desktop, locks, build / lint / shot / play-test / bench / playthrough / entity / run-game | the worker runs the engine |
| [nucleon/tools.generated.md](nucleon/tools.generated.md) | every MCP tool and CLI command of the build, generated from the engine (`nc_sync.py`) | search it for one tool; never read it whole |
| [nucleon/bridge-extra.md](nucleon/bridge-extra.md) | camera, post volumes, weather, destruction, memory, the tool families, snapshot gotcha | you need one of those |
| [nucleon/spec.md](nucleon/spec.md) | spec format, kit catalog, worlds (`nc_world.py`), look file | level-build, world-gen, greybox, village, lookdev |
| [nucleon/gameplay.md](nucleon/gameplay.md) | natives, gameplay framework, player start, Blueprint, input, saves (async), editing the running game | systems, characters |
| [nucleon/first-person.md](nucleon/first-person.md) | the engine first-person kit (view model, look, Source-like movement, hit zones) | **only a first-person game** |
| [nucleon/gameplay-extra.md](nucleon/gameplay-extra.md) | sublevels and streaming, level preload, weather, destruction and cloth, animation extras | only if the GDD asks |
| [nucleon/tests.md](nucleon/tests.md) | the GDS harness, `play-test`, `run-game`, perf and feel | every worker that tests |
| [nucleon/ui.md](nucleon/ui.md) | NUI web page UI | ui-* phases |
| [nucleon/look.md](nucleon/look.md) | render profile, lighting, post, materials (`nc_mat.py`), render layers | lookdev, art review |
| [nucleon/perf.md](nucleon/perf.md) | **the profiler gate** (capture, read, advisor, record), `tools/nucleon-bench` | every gate with a playable scene, optimization ([optimization.md](optimization.md)) |
| [nucleon/status.md](nucleon/status.md) | which engine build, what was verified, what never ran | project phase, doctor |

**Old section numbers** (other files and code comments cite them): §1 §3 §10 §11 §12 = nucleon/core.md; §2 = nucleon/bridge.md (+ bridge-extra.md); §4 §4b = nucleon/spec.md; §5 = nucleon/gameplay.md (first-person kit: nucleon/first-person.md; streaming, weather, destruction: nucleon/gameplay-extra.md); §6 (6b, 6c) = nucleon/tests.md; §7 = nucleon/ui.md; §8 §8a = nucleon/look.md; §8b = nucleon/perf.md; §9 = below.

## 9. Phase mapping

| Phase | Nucleon |
|---|---|
| project | `exe new-project` (template from the genre: `first-person`, `third-person`, `top-down`, `terrain` for open nature, `platformer-2d` / `topdown-rpg-2d` for 2D; render profile `stylized`/`balanced`/`realistic`/`realisticUltra` from the GDD style) or attach; `ncli setup PROJECT`; `install_agents.py --project PROJECT` (the game specialists); HTTP server on (owner, once) or stdio; `ping` + `lint` JSON + `play-test` with `test_move.lua`; `hwdetect.py --editors` (how many level workers at once); `git init` |
| greybox | spec with rooms / shapes -> `build` -> `lint` -> `play-test` with `test_move.lua` green; the level split into the persistent level + one sublevel per area when the GDD has more than one area ([world-gen.md](world-gen.md) "Nucleon") |
| world-gen | Procedural World component (`worldgen`: preset, seed, generate) when the GDD world is open nature / island / highlands; caves and tunnels with `landscape` `terraform*`; dungeon / cave grid / village with `nc_world.py` + `build`; then `lint --play` ([world-gen.md](world-gen.md) "Nucleon") |
| level-build | blueprint JSON (kit roles / kit rooms / `scatter`) -> `cycle` in the worker's own editor on its own sublevel (one worker per blueprint or area, up to N editors at once, core.md §11); interiors with `room_create` / `room_cut_opening` and occlusion portals ([level-builder.md](level-builder.md) "Nucleon") |
| world-assembly | the persistent level: `levels add` / `set` for every sublevel (streaming mode, volumes), world settings, one integration play-test across sublevels |
| hero-asset | [nmodeller.md](nmodeller.md): `Tools/<asset>.forma` -> GLB `--profile nucleon` -> `call asset_import '{"sources":[...],"folder":"<meshes>/Hero"}'` -> `pieces` row -> `build --save <level>` -> `shot` |
| lookdev | render profile -> `nc_mat.py auto` + `assign` (§8a) + `check` -> `.gds/art/look/<name>.json` from the board -> `nc_world.py look` or `lighting_set` on the persistent level -> shots in Game View (`NC_EDITOR_GAME_VIEW=1`) -> art review |
| characters | template pawn (`Content/Actors/Player.ncactor`, Character Movement, `.ncanim` through `anim_graph`); materials skin / eye / hair checked on shots; FPS: first-person kit (§5); enemies: navigation volume + navmesh job, `nc.ai` ([characters.md](characters.md) "Nucleon") |
| systems | `Content/Scripts/<system>.lua` + actor scripts + `test_<verb>.lua`; tuning live with `play_world`; autosaves with `save.saveAsync`; Blueprint only if the GDD says so; weapons = rules in Lua over `Raycast*` hit zones (§5) |
| ui-* | §7 (web page: restyle `UI/index.html`, `nc-menu.css` variables, HUD in `#hud`) |
| juice | effects `.ncfx` / particles entities (`fx_asset`), `PlaySound*` natives, emitters, `ShakeCamera` / `camera shake` |
| playtest | `lua-check` + `play-test` (all tests) + `playthrough` + `lint --play` + shots + **the profiler gate** ([nucleon/perf.md](nucleon/perf.md)); packaged run with `run-game --gds-test`; `capture` for the store; engine bugs to the inbox (core.md §12) |
| build (only if asked) | `exe package <project> --config Development --platform win64 --out Packaged/win64 --report size.json` (or the `build` job `package`) + `run-game Packaged/win64 --gds-test`, then `--config Shipping`; `project_validate` and `NucleonEditor -validate` before; no 32-bit player |
