# Nucleon core: requirements, coordinates, rules, parallel editors, engine inbox (every Nucleon worker)

Hub: [../nucleon-loop.md](../nucleon-loop.md). Tools of the editor: [tools.generated.md](tools.generated.md) (generated from the engine's MCP.md / CLI.md / sources by `nc_sync.py`; search it for one tool, never read it whole; `ncli tools NAME` gives the live schema).

## 1. Requirements (doctor checks them)

- `NucleonEditor` + `Nucleon` of the same build, and on Windows `nc_desktop_run.exe` next to them: `config.json` `paths.nucleon` (folder or exe) or env `NUCLEON_EDITOR`. CEF files (`libcef.dll`, `nc_cef_helper.exe`, `.pak`) next to the exe for the NUI page.
- Python 3.9+ (ncli is standard library only).
- Project: `ncli --exe <editor> exe new-project <folder> --template <id>` (ids: `empty`, `terrain`, `first-person`, `third-person`, `top-down`, `empty-2d`, `platformer-2d`, `topdown-rpg-2d`; the editor's own `NucleonEditor -new-project --list --json` is the truth for the build you have).

## 3. Coordinates (re-checked in the engine source on 2026-11-30, `adad1a6e3`)

- **Z up** for MCP tools, ncli, GDS specs, natives, `landscape` / `foliage` / `terraform` / `occlusion` tools: meters, X east, Y north, rotation `[pitch, roll, yaw]` degrees, yaw counter-clockwise from above, 0 faces +Y, 90 faces -X; scale `[right, forward, up]` (`editor/src/mcp/mcp.cpp:147-149`, `docs/engine/COORDINATES.md`).
- **Engine Y up** for `.nclevel` / `.ncactor` / `.ncseq` files, `run_lua`, the legacy Lua API, the `nc.*` modules, `NC_EDITOR_CAMERA`, benchmark route files (`<level>.benchmark.txt`) and the Lua `land:terraform{}` calls (landscape-local x, z, y up): `native (x, y, z) = (-engine.x, engine.z, engine.y)` (`resources/lua/nc/natives/coords.lua`: `C.vector(x, y, z) return -x, z, y`); scale native `(right, forward, up)` = engine `(x, z, y)`.
- Camera / light rotation for a camera at `pos` looking at `target`: pitch `atan2(dz, hypot(dx, dy))`, yaw `atan2(-dx, dy)` (`camera add --target` and spec `cameras[].target` compute it). Box shapes: centred, `width` = X, `depth` = Y, `height` = Z.
- The editor preference Appearance > Coordinates > Up axis (`upAxis`, `NC_EDITOR_UP_AXIS`) switches the tools to raw engine values. `editor_state` does NOT report it: ncli reads it from the `--pref-dir`; a scratch pref dir is Z. If `ping` says `upAxis: y`, stop and ask the owner.

## 10. Rules

- A test editor always runs with its own `--pref-dir <scratch>` (never the owner's `%APPDATA%/Nucleon`), on the hidden desktop (default) with `NC_UNATTENDED=1` and `NC_TEST_BACKGROUND=1` (no focus, no mouse capture), muted.
- The owner's editor (HTTP on) is his: never start a stdio editor on a level he has open; read his locks first (`ncli tool lock_list --args {}`).
- Every engine run is under the locks of §11, **per run, not per round**; your own script that starts the engine: `ncli locked --owner O -- ...`. Every ncli command has a watchdog (`--max-seconds`); a `serve` session is its starter's alone (`--as NAME`).
- Save only your own level (§11); never write `.nclevel` by hand while an editor has it open (the editor rewrites it).
- `run_lua` (engine coordinates, not undoable) only for what no tool covers.
- Engine bugs: §12 (inbox file + `engine_issues:` pointer). A game worker never patches the engine.

## 11. Parallel editors: one editor per level, locks per level

Several workers build different levels or sublevels of the same game at the same time (ncli: `scripts/nc_lock.py`; further requests in `docs/NOTES-for-ncli.md` of the skill repository). **It scales with the hardware**: N = `ncli lock max-parallel` editors may be open on the machine (CPU, RAM, VRAM at an estimated 6 GB RAM, 3 GB VRAM and 4 threads per editor; `python SKILL/scripts/hwdetect.py --editors` gives the same estimate on the RAM free right now: take the smaller). On the owner's PC today N = 1 (VRAM): level tasks then still run their file work in parallel and take turns in the editor. An ncli without `lock --level` (older install): one editor per project, skip this section.

| Lock | How | Taken by | Held for |
|---|---|---|---|
| level | `PROJECT/Saved/ncli-locks/<hash>-<name>.lock`, key = the project-relative `.nclevel` path, optionally one entity (`--entity ID`). Run commands: the global `--lock-level FILE` (or `NCLI_LOCK_LEVEL`); by hand: `ncli lock acquire --level FILE --owner O [--pid PID]`, `renew`, `release` | the worker whose task has `lvl:<path>` | one build / lint / play run of that level |
| persistent | the level lock of the persistent level | world-assembly, lookdev (world settings), the parent's integration play-test | one run |
| project files | the same, `--lock-level project.ncproject` (also `Settings/Input.lua`) | a run that writes input, weather `--scope project`, render-layer names, the render profile | one run |
| editor slot | `~/.game-developer/slots/editor-<i>.lock`, i = 1..N: the global `--max-parallel N\|auto` (or `lock acquire --max-parallel auto`); `ncli lock slots` shows them | every editor a worker keeps open, any project of the machine | the editor's life |
| GPU run lock | `~/.game-developer/gpu.lock` (machine wide), taken by every run command together with its level lock | each engine run: runs of different levels take turns on the GPU, their editors and file work do not | one run |

Each record: owner, since, renewed, pid, max hold, level, entity, cmd. Stale = the holder pid is dead, the hold expired or the record is corrupt: the next acquirer takes it over and says so. Lock order (no deadlock): slot, GPU, level. `ncli lock status [--level FILE]` says who holds what.

1. **The parent** never runs more editor tasks than N, never two tasks with the same `lvl:`, and schedules a **measurement** (profiler gate, bench) when no other editor task is running.
2. **Own editor, own preferences**: every command of a level worker carries `--as <PHASE:TASK> --pref-dir PROJECT/Saved/gds-prefs/<task> --lock-level <its level> --max-parallel auto`. A `serve` session is one per project and belongs to its starter: the first level worker of a project may `serve`, the others use `--stdio <editor>` (one editor per command, slower) until ncli has per-worker sessions.
3. **Own level**: in that editor open the persistent level, `levels load_mode none`, `levels load <yours>`, `levels make_current <yours>`, build, `levels save <yours>` (through `ncli tool levels --args '{"action":"save","level":"<name>"}'`). Never `save_scene` / `levels save_all` from a sublevel task (they also write the persistent level and other dirty sublevels). No `levels` tool in the build, or a standalone area: open the area's own `.nclevel` as the level and `save_scene` it.
4. **Merge through the level files**: every sublevel is its own `.nclevel` with its own entity ids (the game renumbers them at run time: n x 1e9 + id), so nothing is merged entity by entity; the persistent level lists the sublevels (`levels add` / `set`: streaming `always | blueprint | volume`, volumes) and holds the world settings (sun, sky, post, weather, game mode: those of a sublevel are ignored by the game). Only world-assembly edits that list.
5. **Engine locks** (builds from 21 Nov 2026, `docs/editor/LOCKS.md`): after opening, the worker's own editor takes its sublevel file with `ncli tool lock_acquire --args '{"path":"<level>","who":"gds:<task>","lease":900}'` so the owner's editor shows it read-only, and `lock_release` at the end. Through the worker's OWN editor only: a lock taken by a separate `NucleonEditor -lock` process is another holder and blocks that editor's own save. First use in a project: check that `levels save` still succeeds after `lock_acquire`; if it is refused, release it, file an inbox bug and continue with the skill's lock alone.
6. **Measurements are alone**: the parent runs a perf gate only when no other editor task is running; a number taken while another engine process was alive is marked untrusted in the gate.
7. **Lint and evidence per level**: `.gds/lint/scene-lint-<level-slug>.json`, `.gds/lint/build-<name>.json`, shots named with the task: two workers never write the same file.

Unity, Unreal and Godot keep one editor driver per project (Unity refuses a second editor on one project); `ncli lock` works on any folder, so their adapters can grow into this.

## 12. Engine inbox: engine bugs found by game workers

An engine bug (the engine, not the game, is wrong: a crash, a native or tool that lies, a feature drawn wrong, a doc that says something the code does not) goes to the **engine inbox**, one markdown file per bug, read and fixed by the Nucleon engine session. The gate keeps only a pointer: `engine_issues: [<inbox file path>, ...]` (or `none`).

Write it with `python SKILL/scripts/engine_inbox.py new --project PROJECT --game G --title T --severity S0..S3 --area A --build B --gate G --found-by "<agent> <TASK>" --what ... --expected ... --step ... --log F --shot PNG --repro-test P` (`--help` for the rest) or `ncli engine-issue` (same writer; also takes `crash`, `blocker`, `major`, `minor`, `cosmetic`).
- Folder: `D:\NucleonTests\engine-inbox\` (`config.json` `engines.nucleon.engineInbox`, env `NC_ENGINE_INBOX`); when it does not exist the file goes to `PROJECT/.gds/engine-inbox/` and the parent tells the owner.
- File `YYYYMMDD-HHMM-<game>-<title>.md` (+ `.png` screenshot and `.log` copied next to it). Header (`---` block, JSON-quoted values): `inbox: nucleon-engine-bug v1`, `id`, `title`, `status` (`open` from workers; the engine session moves it to `taken`, `fixed`, `wontfix`, `duplicate`), `severity` (S0 crash / hang / data loss, S1 blocks a game feature with no workaround, S2 wrong with a workaround, S3 cosmetic or docs), `area`, `game`, `game_path`, `date`, `build`, `engine_exe`, `found_by`, `gate`, `repro_test`, `workaround`, `signature`. Sections: What happens, Expected, Repro steps (numbered, minimal, from a fresh `exe new-project` when possible), Logs (error lines + tail, full log path), Screenshot, Notes for the engine session, Resolution (filled by the engine session), Also seen.
- Same `signature` as an open or taken file: no new file, an "Also seen" line is added (the script does it). `engine_inbox.py check FILE` validates; `list --game G --status fixed` shows what to re-test after an engine update.
- Before filing: a repro test that fails today (`test_bug_<key>.lua`), and the engine notes ([../../docs/NUCLEON-ENGINE-NOTES.md](../../docs/NUCLEON-ENGINE-NOTES.md)) read: a known bug gets "Also seen", not a new file.
