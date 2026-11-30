# Attach or create the game project

User preference: they create Unity (or Godot) and you attach. If there is no project after GDD lock, **you create it with Unity CLI**.

## Detect

Walk from cwd up looking for:

- Unity: `ProjectSettings/ProjectVersion.txt` and `Assets/`
- Godot: `project.godot`

If found: set `projectPath`, `phase: scaffold`, create folders below. Do not create a second project.

## Ask once if nothing found

Options: existing path | create with Unity CLI (recommended when engine=unity) | abort.

Godot v1: user must create the Godot project. You do not scaffold Godot from CLI.

## Create (Unity)

Read [unity-cli.md](unity-cli.md). Sequence:

```
unity --version
unity auth status --format json
unity license status --format json
unity editors --installed --format json
unity templates list --editor lts --format json
```

If signed out → tell the user to finish `unity auth login` in the browser, then retry. If no license → `unity license activate`. If no Editor → print `unity install lts --yes --accept-eula` (large download; only run if they asked).

Pick template: first id matching URP 3D from the list; else `com.unity.template.3d`.

```
unity projects create "<Name>" --path "<parent>" --editor-version lts --template <id> --yes --non-interactive --format json
unity open "<project>"
```

Wait until the Editor is up. Prefer CoplayDev MCP `editor/state` `ready_for_tools`. Fallback `unity status --format json`.

Then add CoplayDev package (Package Manager git URL from config `unity.coplayGitUrl`). Optional: `unity pipeline install` for CLI live commands.

## Scaffold inside the project: `.gds/` and the content root

**Working files: one hidden folder, `.gds/`** (`python SKILL/scripts/gds_paths.py init PROJECT` makes it and adds the `.gitignore` rules). Everything the skill makes for itself lives there; the game's own content does not:

```
GDD.md  DECISIONI.md  launch/                 stay at the root (the owner's documents, the launch skill's folder)
.gds/project.json                             engine, contentMode, contentRoot, layout (below)
.gds/GAME_TASKS.md  GAME_CONTEXT.md  ASSET-LEDGER.md
.gds/gates/  lint/  progress/  tests/  perf/  bench/  design-review/  screens/  design/      (were docs/<name>)
.gds/screenshots/  captures/  art/ (blueprints, world, look, reference, kit-catalog.json, exports, cc0, materials)  ui/ (tokens.css, mocks)  blender/  voxel/  _backup/
.gds/panel-*  tasks-stamp.json  tasks-journal.jsonl                                           (panel and tasks.py bookkeeping)
```

Git: `.gds/` is KEPT (gates, specs, tasks, decisions, design review are the project's memory); ignored inside it: `captures/`, `cc0/`, `_backup/`, `panel-*`, `.ncprof` captures, big videos. **Old projects** (the folders at the root, `docs/gates`...): every script reads the old place when `.gds/` has no twin and writes new files only under `.gds/`; an old file that exists is updated where it is. `python SKILL/scripts/gds_paths.py migrate PROJECT` lists what would move, `--apply` moves it (never overwrites, never deletes a file; a conflict stays at its old place and is listed).

**Content root (asked at Q0, every engine, mandatory)**: where the skill puts the game's content. Recorded in `.gds/project.json` with the resolved layout; every worker and script reads it (`gds_paths.py content PROJECT`, `gds_paths.py dir PROJECT levels`):

| Answer | contentRoot | Layout |
|---|---|---|
| (a) "work directly in your project's folders" | the main content folder: Nucleon `Content`, Unity `Assets`, Unreal `Content`, Godot `res://` | an organised folder (Levels or Maps, Materials, Textures, Scripts, Prefabs or Actors or Blueprints...) is ADOPTED: its folders are used for their kinds, the standard name for the rest; an empty or nearly empty one gets the standard layout directly there |
| (b) "make my own `Game` folder" | `Content/Game`, `Assets/Game`, Unreal `Content/Game`, Godot `res://Game` | the standard layout inside it |
| (c) "keep `_Game`" (only offered when an old `_Game` exists) | `Assets/_Game` / `Content/_Game` | its own layout, detected |

Standard layout: Levels (Unity Scenes, Unreal Maps), Materials, Textures, Meshes (Nucleon Models), Scripts, UI, Audio, Prefabs (Nucleon Actors, Unreal Blueprints), Animations, VFX, Data. Fixed by the engine whatever the answer: Nucleon game scripts in `Content/Scripts` (the engine runs every `.lua` there) and the NUI page in `UI/`. Record it: `python SKILL/scripts/gds_paths.py content PROJECT --set project|game|legacy --engine <Q0>`. Nothing is renamed in an existing project; moving an old `_Game` to `Game` is the owner's call (Unity: rename the folder with its `.meta` in the editor; Nucleon: move it in the Content Browser, which fixes references), then `--set` again.

Unity with (b): `Assets/Game/Art`, `Prefabs`, `Scenes`, `Scripts`, `Scripts/Tests`, `UI`, `Audio`, `Editor/GDS` (`install-gds-editor.ps1` reads the content root; the GDS C# reads it too: `GDS.Common.GameRoot`).

Copy `GDD.md` here if it lived elsewhere. Set `projectPath` and `phase: greybox`.

Always `git init` (unless already a repo) with a Unity `.gitignore` — the 10-task checkpoints commit to it (`https://raw.githubusercontent.com/github/gitignore/main/Unity.gitignore`). Never commit `Library/`.
