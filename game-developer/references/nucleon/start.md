# Nucleon: what every worker needs to start

One page. Anything else is one command away: `ncli CMD --help`, `ncli tools NAME` (live schema of an editor tool), or the section named at the end.

**Two frames, the classic trap.** Tools, `ncli` and GDS specs: metres, **Z up**, X east, Y north, rotation `[pitch, roll, yaw]` degrees, yaw 0 faces +Y, 90 faces -X, scale `[right, forward, up]`. Files (`.nclevel`, `.ncactor`, `.ncseq`), `run_lua`, `nc.*` and Lua terraform: **Y up**, `tool (x, y, z) = (-file.x, file.z, file.y)`. If `ping` says `upAxis: y`, stop and tell the parent.

**Your editor.** Never the owner's. Every command of a level task carries
`--as <PHASE:TASK> --pref-dir PROJECT/Saved/gds-prefs/<task> --lock-level <your level> --max-parallel auto`.
It runs on a hidden desktop. Run commands take and free their locks alone; your own script that starts the engine goes through `ncli locked --owner O -- CMD`. Edit only your own level, save only that one, never write a `.nclevel` by hand while it is open.

**Commands.** `python SKILL/scripts/ncli.py …`, one JSON line each, pictures on disk. Never register the MCP server in your own context.

| Need | Command |
|---|---|
| Is it alive, which project and level | `ping` (first line of every gate) |
| One editor kept open for many commands | `--as NAME serve` … `session-stop` |
| Build a level from its spec, check it, photograph it | `cycle spec.json --owner PHASE:TASK --save <level>`; single steps: `build`, `lint [--play] --write F`, `shot out.png --pos x,y,z --target x,y,z` |
| Lua before any Play | `lua-check` |
| Tests in Play | `play-test --seconds 60 --expect "GDS-TEST DONE pass=N fail=0" --shot p.png --fresh` · what changed: `affected` |
| Real input from start to end | `playthrough --plan steps.json` |
| Frame time | `perf-gate --seconds N --target-fps F --out .gds/perf/<gate>.perf.json`, alone on the machine |
| Read or change one entity, list them, import files | `entity get\|set\|add\|rm`, `entities --type T`, `import FILES --folder F` |
| Any other editor tool | `tool NAME --example`, then `tool NAME --args JSON --dry-run`, then without `--dry-run` |
| Log, input map | `log --since N`, `input get\|set` (`Settings/Input.lua`; an old project may still have `Config/Input.lua`) |
| Headless jobs, packaged game | `exe package\|build-gi\|hlod …`, `run-game DIR --gds-test` |

`--save current` is refused with `--stdio` and `serve`: give the level path. Full logs stay in `Saved/ncli-logs/`.

**Something the engine does not do or does wrong.** `engine_gap:` in the gate with the smallest reproduction. A bug of the engine: a test that fails today, then `engine_inbox.py new` ([core.md](core.md) §12) and its path in `engine_issues:`. Never patch the engine, never hide it.

**More, only if your task needs it:** several editors at once, sublevels and locks → [core.md](core.md) §11 · all commands and evidence → [bridge.md](bridge.md) · camera, weather, destruction → [bridge-extra.md](bridge-extra.md) · one tool → search [tools.generated.md](tools.generated.md), never read it whole.
