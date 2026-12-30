# Unreal loop — `style: realistic`

Used only when the GDD locks `style: realistic` and `engine: unreal` (see [styles.md](styles.md)). Everything else in the pipeline (GDD, gates, workers, art review, UI choice by the user) stays the same; the tools change.

## Requirements (doctor checks them)

- **Unreal Engine 5.8+** (Epic Launcher). The official MCP server does not exist before 5.8. Installed here today: UE 5.4 only → the worker stops and asks the user to install 5.8 (≈ 60 GB), or proposes `style: stylized` in Unity.
- GPU: detected by `scripts/hwdetect.py`, never asked; see the hardware table in styles.md. A `mid` 6 GB card (e.g. GTX 1660 Super) = software Lumen, scalability High, small levels.
- Claude Code: `/plugin install unreal-engine-skills-for-claude-code@claude-plugins-official` (Epic's `unreal-mcp` skill). Other hosts: point them at the same MCP URL.

## Editor MCP (first-party, free)

1. Project: `Edit > Plugins` → enable **Unreal MCP** (`ModelContextProtocol`) and **All Toolsets** (`AllToolsets`) + **Python Editor Script Plugin**. Restart.
2. `Edit > Editor Preferences > General > Model Context Protocol` → **Auto Start Server**. Default `http://127.0.0.1:8000/mcp` (HTTP only, loopback, no auth — never port-forward).
3. Output Log: `ModelContextProtocol.GenerateClientConfig ClaudeCode` (or `Codex`, `Gemini`, `Cursor`, `All`). Launch the agent from the folder with the `.uproject`. Boot order: **Editor first, agent second.**
4. Tools are in tool-search mode: `list_toolsets` → `describe_toolset <name>` → `call_tool`. Load only the toolset you need (actors, materials, Niagara, Sequencer, widgets, screenshots, PIE control, logs, automation tests, Python). `ModelContextProtocol.RefreshTools` after adding tools.
5. Smoke test before any work: list actors (read-only), spawn one named actor, Ctrl+Z works. If undo fails, stop.

## Deterministic layer: `templates/unreal/gds_ue.py`

Copy it to `<Project>/Content/Python/gds_ue.py` (worker `project` does it). Then through the Python tool:

| Call | Does | Gate |
|---|---|---|
| `gds_ue.lookdev("realistic-overcast")` | directional sun (atmosphere sun), SkyAtmosphere, real-time SkyLight, VolumetricCloud, ExponentialHeightFog (volumetric), unbound PostProcessVolume | `applied` JSON |
| `gds_ue.lint(autofix=True, write_to=".gds/lint/ue-lint.json")` | buried/floating static meshes by line trace (cm) | `issues: 0` |
| `gds_ue.shot("gds/035-lookdev.png")` | high-res viewport screenshot | PNG |
| `gds_ue.import_folder(fab_dir, gds_ue.content_root() + "/Megascans/<name>")` | batch-import a FabCLI download, no dialogs | count |
| `python gds_ue.py heightmap .gds/art/world/height.png 1009 42` | 16-bit heightmap (runs outside UE) → Landscape > Import from File | PNG |

Presets: `realistic-overcast`, `realistic-golden`, `realistic-noon`, `realistic-night`. The script is written against the documented API and not yet run on 5.8 here: the first worker records any mismatch in its gate and fixes the script, not the scene.

## Assets (realistic)

1. **Megascans / Fab**: free for Unreal projects. In-editor: Fab window (drag into level). Headless: FabCLI (`fab.enabled: true`, `fabcli download <uid> -o <fab.library_path>`) + `gds_ue.import_folder`.
2. **Poly Haven** (CC0) models, HDRIs, textures: `scripts/polyhaven.mjs`.
3. Characters: MetaHuman (free, in-editor) or Quaternius UBC retargeted; animations from the UE sample packs.
4. One family: Megascans + Poly Haven mix well (both photogrammetry); do not add low-poly kits.

## World (realistic)

- Landscape from `gds_ue.py heightmap` (or Landscape sculpt tools), material with layer auto-blend by slope/height (Megascans surfaces).
- Scatter with **PCG** (built-in): a PCG Volume + graph `Surface Sampler → Density Filter (slope/height) → Static Mesh Spawner` with Megascans foliage. One graph per biome; seed exposed. Generate, then `gds_ue.lint`.
- Buildings: modular Megascans/Fab kits or our buildings ([native-buildings.md](native-buildings.md); realistic materials swapped in UE).

## Traps from a real Unreal project (adapted from mango-gamedev, MIT: [PROVENANCE.md](../PROVENANCE.md))

Not run on this machine by the skill; each is a trap someone paid for. The first worker that hits one fixes this list if it is wrong.

**Project and content**
- A mesh's properties are set in one go: each change rebuilds it (one project: 19 changes to one model took three minutes).
- One library of models: each imported once for every level and again only when it changed; a level gives its materials to the actor, not to the mesh. One command brings models and levels up to date, knows the order and can print what it would redo and why.
- A mesh imported again keeps the texture already at its path: import the texture by itself with replace.
- A file restored by copying an old one over it keeps the old date and the build does not recompile it: touch it.
- The editor writes configuration files by itself: check them after starting it and before committing.
- Nanite does not draw transparent materials: glass is a mesh of its own; materials are told apart by slot. A level for the owner is looked at in the editor first (a fully transparent glass looks like a hole; what only stops the player has no visible mesh).

**Driving the engine without a window**
- `-game -RenderOffscreen` with a fixed frame rate and duration (`-benchmark -fps=<n> -benchmarkseconds=<s>`); `-dumpmovie` for pictures (it continues the numbering: remove old pictures first). `-stdout` shows only from `Display` up; the rest is in the project log.
- Keys held from the first frame: `-ExecCmds="Input.+key W"`. A switch read in `BeginPlay` goes on the command line (`FParse::Param`): a command given with `-ExecCmds` arrives after the character is born.
- Schedule a script that drives the player with `unreal.register_slate_post_tick_callback` (works in `-game`) by the **game time** summed from each tick, never by frames: without a window frames run many times faster.
- In `-game` there are no editor subsystems: the world for a console command from Python is `unreal.find_object(None, "/Game/<Path>.<Name>")`; a key given with world `None` crashes the engine; Python cannot spawn actors there.
- Close view in game: `slomo 0.0001`, the follow camera taken off its arm and put back after; under `pause` the camera does not move to a new target.
- `/Game/...` paths: pass them from PowerShell or with `MSYS_NO_PATHCONV=1` (Git Bash turns them into disk paths). Pictures in another language need the game's own language switch; `-language=` alone is not enough.

**Python in the editor**
- Try an engine Python name never used before in a script of seconds (`UnrealEditor-Cmd -run=pythonscript` on a fresh actor), not at the end of a ten-minute write.
- An editor opened with `-ExecutePythonScript` closes at the end of the script unless it calls `unreal.EditorPythonScripting.set_keep_python_script_alive(True)`.
- In the Python commandlet `StaticMeshEditorSubsystem` does not exist: Nanite is set through the mesh's `nanite_settings`. Exporting a skeletal mesh from a commandlet with `-nullrhi` crashes: it needs `-AllowCommandletRendering -RenderOffscreen`.
- A bone the mesh lacks is not evaluated and `GetSocketTransform` on it returns the component transform without an error: read it from the clip and put it on a bone the mesh has. A material on a skeletal mesh or an outfit needs its parent marked for that use or the game draws the default grey grid while the editor preview looks right.

**The machine**
- **Locks**: a tool using the graphics card takes a card lock (a file held open with the holder's process id), builds take a build lock. In one folder the engine runs one instance at a time and nothing is built there while it runs: a build with the engine on does not link and leaves tests on old code without saying so. No `git stash`, `merge` or `checkout` while the engine runs in that folder.
- With several cards the editor can pick one whose driver it refuses: pass `-ini:Engine:[SystemSettings]:r.GraphicsAdapter=<n>` and check the `Found D3D12 adapter` log lines after any change of cards.
- An editor opened for the owner is launched detached from the session, stopped by its process id, opened on the scene and on their audio device; one stopped by force can stay half-closed (end it through `Win32_Process` `Terminate`). The editor window is pictured by `PrintWindow` on its window, not the screen.
- A work copy of a project is about 1 GB before building and 5 GB after: count the disk before launching several.

**Frame time**: uncapped and without a window the engine stalls 100-300 ms every half second, and runs with and without a cap do not compare: same card, nothing else running, same route, **same frame cap**; threshold from the spread of the runs ([optimization.md](optimization.md)).

**Characters (Unreal)**: bodies and faces are MetaHumans (their optional content is installed with the engine; without a window the body does not change and the geometry export needs the whole editor). Animation from Epic's sets retargeted, never a pose built by turning bones in code. Outfits are Chaos Outfit Assets (a cloth asset from the draped mesh with your own skin weights, resized by Epic's graph); rebuilding an outfit that exists crashes the editor: delete and make anew; check the hidden-face map of an imported `.mhpkg`.

## Phases mapping

| Unity phase | Unreal equivalent |
|---|---|
| project | new project from **Third Person / First Person** template (C++ not required), plugins above, `Content/Python/gds_ue.py` |
| greybox | template map trimmed + BSP/cube blockout, PIE test via MCP PIE toolset |
| world-gen | heightmap → Landscape + PCG scatter |
| level-build | modular kit placement by Python from the same blueprint JSON idea (grid, snapped); Fab kits |
| lookdev | `gds_ue.lookdev(preset)` + Lumen/VSM check in Project Settings |
| characters | template character / MetaHuman + State Tree for enemies |
| systems | Blueprints (MCP Blueprint toolset) or C++; automation tests via the tests toolset |
| ui | designer (user picks a variant) → UMG widget built with the widget toolset |
| juice | Niagara toolset, MetaSounds |
| playtest / art review | PIE + screenshots toolset + `gds_ue.lint` + [art-direction.md](art-direction.md) |

Third-party alternatives (only if 5.8 is impossible): chongdashu/unreal-mcp, flopperam/unreal-engine-mcp — experimental, extra C++ plugin build, weaker coverage.
