# Gate files

Path: `PROJECT/.gds/gates/<id>.md` (old projects: `docs/gates/`)

```
phase: level-build
status: PASS
blueprint: .gds/art/blueprints/house_a.json
build: {"status":"PASS","pieces":38,"props":6,"scattered":25,"missingRoles":[],"warnings":[]}
lint: {"issues":0,"buried":0,"floating":0,"noGround":0,"noCollider":0,"pinkMaterial":0,"nonUrpShader":0}
evidence:
  - .gds/screenshots/020-build-house_a.png
```

Hero asset:

```
phase: hero-prop_relic
status: PASS
source: polypizza|polyhaven|sketchfab-cc0|meshy|tripo|hyper3d|local-modly
credits_used: 0
evidence:
  - .gds/screenshots/blender-prop_relic.png
  - .gds/art/exports/prop_relic.glb
polycount: 1240
bytes: 48211
lint: {"issues":0}
```

NModeller variant of the hero gate (`backend: nmodeller`):

```
phase: hero-prop_relic
status: PASS
backend: nmodeller
source: procedural (Tools/prop_relic.forma)
fallbacks: []                 # lines of .nm/fallbacks.jsonl when a Blender bridge step was needed
evidence:
  - .gds/art/mm/prop_relic/renders/front.png   # + three-quarter + detail, read next to the reference
  - .gds/art/exports/prop_relic.glb
check_glb: {"profile":"nucleon","errors":0}
job_meter: .gds/art/mm/prop_relic/job-report.md   # time, compute, tokens per pass
mm_release: RELEASED|INCOMPLETE (no Blender)       # only when master-modeller was used
lint: {"issues":0}
```

Asset reference sheet (`.gds/gates/<NN>-asset-refs.md`, written by `asset_refs.py gate`, [asset-refs.md](asset-refs.md)):

```
phase: asset-refs
status: PASS
mode: director|autonomous
assets: 12
refs: found 7, partial 1, missing 0, freehand 4
pending: none
check: ok
evidence:
  - .gds/art/asset_refs.json
  - .gds/art/ASSET_REFS.html
  - .gds/art/ASSET_REFS.md
```

A model we build ourselves (either route) `missing` with decision `pending` in director mode (structured only in autonomous), or a reference file that is not on disk → FAIL.

Parent after each worker:

1. File exists?
2. `status: PASS`?
3. Every evidence path exists on disk?
4. **Any phase that touches the scene** (greybox, world-gen, level-build, hero-asset, import-art, lookdev, characters, juice, playtest): a `lint:` line with `"issues":0` from `gds_lint` (`GDS.SceneLint.RunJson()`) is mandatory. Missing or > 0 → FAIL retry (`gds_lint --autofix true` first). The PNG is read only for style coherence, never to judge placement.
5. For level-build: `build:` JSON with `missingRoles: []` + `.gds/art/blueprints/<name>.json` on disk + `.gds/lint/build-<name>.json`. Cubes visible in the PNG after a `mode: kit` build → FAIL.
6. For hero-asset: ledger `source:` one of the allowed tiers (gen3d only if GDD `gen3d`, D7 allows and `credits_used` ≤ budget). Require `blender-$ID.png` + GLB > 15 KB. Cube / empty / bpy-modelled mesh → FAIL retry. NModeller path (GDD `modelBackend` nmodeller, or `auto` with `backend: nmodeller|hybrid` in the ledger): instead of `blender-$ID.png` require renders, the rebuildable `Tools/<asset>.forma`, the GLB > 15 KB, the `check-glb --profile nucleon` output with `errors: 0`, `fallbacks:` and the job meter report; a hand-modelled mesh or a missing `.forma` → FAIL retry. Hero, vehicle, building, weapon or character: also `contact: ok`, `silhouette: iou ≥ 0.85` and the detail critic, [asset-contract.md](asset-contract.md) "Accettazione"; a floating part, a silhouette below 0.85 against a real reference, or stopping while fixable flaws are still nameable → FAIL.
7. For lookdev: `applied` must contain `volume` and `camera-post`; `<content>/Settings/LookDev_<preset>.asset` exists; PNG shows fog/bloom/shadows (not a flat grey scene).
8. For characters: `BuildController` JSON `status: PASS`, prefab path, `.gds/screenshots/050-characters.png` with the character in walk. A custom NModeller character adds the `.forma`, `check-glb --profile nucleon` `errors: 0`, the rig/pose frames read, height in metres and `fallbacks:` (hair strands and simulated cloth are Blender: declared, never dropped silently).
9. For world-gen: `.gds/lint/world-<name>.json` `status: PASS`, `warnings: []`, `.gds/art/world/<name>.json` on disk, review PNGs.
10. For art-review: 7 scores with evidence, average ≥ 4 and none < 3, or a fix list naming spec files. Scores without the PNG paths → FAIL.
11. For playtest: Read the Play Mode PNG. If no HUD text / no menu / unreadable goal → FAIL. Unity primitives visible or no Volume → FAIL.
12. **Feel regression** ([playtest.md](playtest.md) § Feel in scena reale): any gate touching physics, controller, tuning, colliders or the level scene must carry `feel: {"baseline":".gds/tests/feel-baseline.json","worse":[]}` from the suite run **in the real level**. `worse` not empty → FAIL unless `DECISIONI.md` has the owner's approval for that case. A feel sim in an empty test scene does not count.
13. **Captures**: every screenshot/clip used as evidence for playtest, focus group or store has a `produced:` label; a capture made by a helper that changed game state (timer held, score/tips added, events placed by hand) → FAIL, redo with a real seed or real systems.
14. **Evidence location**: any evidence path under `Temp/` or `Library/` → FAIL (Unity wipes them on close). Move it to `.gds/captures/`, `.gds/screenshots/` or `docs/`.
15. **Report vs brief** ([workers.md](workers.md) § Contratto): the gate ends with the fixed report; every DO item is in "Fatto" with a path or in "Aperto"; writes outside OWNS only under "Deviazioni"; a "stop sui file" is handled by the parent before the next worker. Mismatch → FAIL, re-run.
16. **DECISIONI**: a gate or report that lists as a problem, or changes, something settled in `DECISIONI.md` → that part is struck; repeated → FAIL.

### Iteration gates (after the slice: waves, owner notes) — [launch-link.md](launch-link.md) §7, [templates/gate.md](../templates/gate.md)

17. **Header**: `python SKILL/scripts/gate_link.py --project PROJECT check .gds/gates/NN-*.md` ✅. Missing header, empty `risks`/`owner_try`, screenshot not on disk, a decision key in `closes` → FAIL.
18. **Real mechanic, normal play**: every fix is verified in the real scene in ordinary play, from every side/situation the player meets it (front / side / rear, standing / running, with and without the related perk/option), numbers before → after. Verified only in the reported case → FAIL.
19. **Screenshots and frames looked at**: each one cited with one line on what it shows; a screenshot that contradicts the text (or shows an old version) → FAIL or say so in the gate. An animation counts the same: the worker Reads its frames (first, middle, extreme, last) and writes what it sees; a clip that looks wrong is not done because the numeric checks pass ([art-direction.md](art-direction.md) §5).
20. **Saves**: any Play/exe session that can write saves or prefs has `saves: backup + restore identical` (hash check). Missing → FAIL.
21. **No unrequested builds**; **no test suites** when `DECISIONI.md` says the owner tests himself (compile 0, lint, deterministic checks and the real-scene feel sim stay).
22. **Design changes and attribution**: every difference from the brief is in `design_changes` with `decided_by`; "the owner asked" without a source → FAIL.
23. **Regression loop**: `risks` lists the gameplay risks the gate introduces (harder, slower, more UI, new interactions); the next wave or real test re-checks them.
24. **Orphans**: a gate that redesigns screens, menus, shops, flow or progression has the `design_review.py screens --before` result in the gate: nothing lost its entry point, or it was retired on purpose (`hidden-ok` + source).
25a. **Repro first**: every bug fix has `repro: {before: "FAIL <reason>", after: PASS}` from a test that reproduces it (workers.md iterate-gate 1b); a fix without a failing-then-passing test → FAIL.
25b. **Performance, from the first playable on** (every gate, not only iteration gates, never left to the end; the benchmark also runs at every engine update and the parent reads the number, loop in [optimization.md](optimization.md)): every gate with a playable scene has a `perf:` line measured on the real scene, the same route, native resolution, upscaler and frame generation off, vsync off, no other engine run: FPS mean, frame ms mean / p95 / p99, GPU and CPU ms (main / render when the engine gives them), bound, the top culprit, the budget verdict (p95 vs `1000/targetFps`), plus `.gds/perf/<gate>.perf.json` (schema in [nucleon/perf.md](nucleon/perf.md), the same for every engine). Nucleon: the profiler gate (a `.ncprof` read with `profile_read`, `perf_check` for the why; fallback `ncli bench` + `perf_tools: unavailable (<reason>)`). Or `perf: skipped: software renderer` with the reason. "Playable" with no frame time, a number without its conditions, or a capture with vsync / an upscaler on → FAIL.
25c. **Engine bugs to the engine inbox**: a defect of the engine (not the game) found during the gate has a repro (`test_bug_*` that fails today) and an inbox file written with `engine_inbox.py new` ([nucleon/core.md](nucleon/core.md) §12); the gate's `engine_issues:` lists the inbox paths (or `none`). An `engine_issues:` with prose and no file, or an engine bug worked around silently → FAIL. Other engines: the same field with a minimal repro in `.gds/engine-issues/` and the vendor's tracker link if filed.
25. **Hand-off** (when `launch/` exists): after PASS the parent runs `gate_link.py apply-status --write` and `gate_link.py todo --run`; before a wave `gate_link.py since --out .gds/design-review/changes-since-wNN.md`.

### Playability (every gate that touches the scene or the controls; found by a real first-person playthrough)

26. **Frames only where the player can go**: a scene gate carries `scene: {"instances":N,"drawCalls":N,"outOfReach":"<what is drawn there and why it is cheap or needed>"}` (Nucleon: `stats_get` / `object_stats level` give the counts). Foliage, grass or detail in an unreachable area → FAIL ([level-builder.md](level-builder.md) Rules). Reason: that cost bought nothing the player sees.
27. **Every input really works**: each input of the controls table (GDD verbs, `verbs`) is tested through the real input path, not by calling the function: the mouse wheel and the number keys must both change the weapon (the active weapon changes, not just an animation), pause opens and closes, and so on. An input the harness cannot produce is an `engine_gap:` in the gate, never silently untested ([playtest.md](playtest.md) Verbi).
28. **First-person view models** (FPS genres): weapon and arms judged in the engine from the game camera, every clip checked at its closest frame for near-plane clipping, the ADS sight picture checked, one- or two-handed chosen per weapon type, visible delayed sway, impacts following the surface ([genres.md](genres.md) FPS hard rules). Blender previews do not count.
29. **Owner hand-off**: before the owner is told a build can be opened, the parent has run the playthrough checklist itself ([playtest.md](playtest.md) "Passeggiata del parent") and `.gds/gates/playthrough-NN.md` exists. Workers' passing tests do not stand in for it → no hand-off.
30. **Folders** (every gate that writes game files): `folders: ok` from `gds_paths.py check PROJECT`, run after the last file was written. A file outside the owner's folders → FAIL: move it with its references, then close.
31. **Never stuck** (greybox, level-build, playtest, any change to controller or colliders): a bot walks and runs against every kind of obstacle, into corners and between two close objects, and always gets out by pressing another direction. `stuck: 0` with the list of what was tried. Reason: in the skill's own test game one tree held the hero for good and every other check was green.
32. **Always visible** (third person, top-down, any camera that is not first person): in tight places, under roofs, balconies and doors, behind tall objects, the player and what threatens the player can be seen. `hidden: 0`, one picture per such place, looked at.
33. **Bots finish**: careful, normal and clumsy play all reach the end of the stretch on their own, with the times written. A bot that cannot finish is a defect until proven otherwise.
34. **Slop** (visual-identity, ui, slice, full-game, any store picture): `slop: 0` from `python SKILL/scripts/slop_check.py PROJECT`, or one written reason per finding kept; and one line, by someone who did not make it, on what in the picture could belong to no other game.
35. **Kit** (`kit-build`): `check_glb: errors 0` per piece, the script that rebuilds it, joints closed at every grid step, the family photo with its five answers. No piece after the golden pair before the golden pair is approved.
36. **Polish**: each pass has its line in `.gds/polish/journal.md` with prediction and result, and the same moments before and after. A pass without a prediction, or a kept change that is not clearly better → FAIL.

Checkpoint (ogni 10 task, [task-decomposition.md](task-decomposition.md)):

```
phase: checkpoint-3
status: PASS
range: TASK-021..TASK-030
console: 0
tests: {"passed":14,"failed":0}
lint: {"issues":0}
feel: {"baseline":".gds/tests/feel-baseline.json","worse":[]}
scripts: {"todo":0,"notImplemented":0,"missingFromRegistry":0}
scene_map: .gds/scene-map.md
commit: 3f2a91c
```

Gate with feel and report (any phase touching the core verb):

```
phase: systems
status: PASS
lint: {"issues":0}
tests: {"passed":22,"failed":0}
feel: {"baseline":".gds/tests/feel-baseline.json","cases":6,"worse":[]}
perf: FPS 72.4 · frame ms mean 13.8 / p95 16.1 / p99 19.0 · GPU 12.9 ms / CPU 6.2 ms (main 6.2, render 4.1) · bound gpu · culprit "Shadow cascades 4.2 ms" · 2560x1440 native, upscaler off, vsync off · budget p95 16.6 PASS · capture .gds/captures/perf/12.ncprof
engine_issues: [D:\NucleonTests\engine-inbox\20261130-1542-mygame-raycast-instances.md]
captures: .gds/captures/2026-10-17/manifest.json   # produced: seed:42, hud:none
report: (fixed block of templates/worker-report.md)
```

Template empty: `status: FAIL` + `missing:`.
