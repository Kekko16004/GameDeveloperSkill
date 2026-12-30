# Attach or create the game project

An existing project is attached, never recreated. If there is none after the lock, create it with the engine's own tool (Nucleon `ncli exe new-project`, Unity CLI, the Web skeleton).

## Detect

Walk from cwd up looking for:

- Unity: `ProjectSettings/ProjectVersion.txt` and `Assets/`
- Nucleon: `project.ncproject`
- Unreal: `*.uproject`
- Godot: `project.godot`
- Web: `page/` + `rules/` of our skeleton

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

## Folders: `.gds/` for us, the project's own for the game

**Working files: one hidden folder, `.gds/`** (`python SKILL/scripts/gds_paths.py init PROJECT` makes it, adds the `.gitignore` rules and gives a new game its direction state, guided, with the brief open; a game already under way keeps its own). Everything the skill makes for itself lives there; the game's own content does not:

```
GDD.md  DECISIONI.md  launch/                 stay at the root (the owner's documents, the launch skill's folder)
.gds/project.json                             engine, contentMode, contentRoot, layout (below)
.gds/GAME_TASKS.md  GAME_CONTEXT.md  ASSET-LEDGER.md
.gds/gates/  lint/  progress/  tests/  perf/  bench/  design-review/  screens/  design/      (were docs/<name>)
.gds/screenshots/  captures/  art/ (blueprints, world, look, reference, kit-catalog.json, exports, cc0, materials)  ui/ (tokens.css, mocks)  voxel/  _backup/
.gds/panel-*  tasks-stamp.json  tasks-journal.jsonl                                           (panel and tasks.py bookkeeping)
```

Git: `.gds/` is KEPT (gates, specs, tasks, decisions, design review are the project's memory); ignored inside it: `captures/`, `cc0/`, `_backup/`, `panel-*`, `.ncprof` captures, big videos. **Old projects** (the folders at the root, `docs/gates`...): every script reads the old place when `.gds/` has no twin and writes new files only under `.gds/`; an old file that exists is updated where it is. `python SKILL/scripts/gds_paths.py migrate PROJECT` lists what would move, `--apply` moves it (never overwrites, never deletes a file; a conflict stays at its old place and is listed).

**The game's content goes in the project's own folders.** No `Game` folder is created, ever; an old project that has `Game` or `_Game` keeps it. How it works:

1. `python SKILL/scripts/gds_paths.py content PROJECT --engine E` prints the folder of every kind. A project that already has its own organisation (Levels or Maps, Materials, Scripts, Prefabs…) is **adopted**: its names win. An empty one gets the standard names directly in `Content` (Nucleon, Unreal), `Assets` (Unity), `res://` (Godot).
2. Show that tree to the owner: "like this, or tell me your folders". A folder the owner names wins over everything.
3. Record it: `python SKILL/scripts/gds_paths.py content PROJECT --set project --engine E [--folder levels=Content/Maps --folder scripts=…]` (`.gds/project.json`). Refused = the engine would never load it: say why, propose the nearest valid one.
4. Every worker receives it as `FOLDERS=`; every script reads it (`gds_paths.py`, `gds-folders.ps1`, `GDS.Common` in Unity, `gds_ue.content_root()` in Unreal).
5. `gds_paths.py snapshot PROJECT` before a wave, `gds_paths.py check PROJECT` after: it lists the new files in the wrong place and where they belong.

| Kind | Nucleon | Unity | Unreal | Godot | Web |
|---|---|---|---|---|---|
| levels | `Content/Levels` | `Assets/Scenes` | `Content/Maps` | `Scenes` | `page/public/levels` |
| meshes | `Content/Models` | `Assets/Meshes` | `Content/Meshes` | `Meshes` | `page/public/models` |
| prefabs | `Content/Actors` | `Assets/Prefabs` | `Content/Blueprints` | `Prefabs` | `page/public/Prefabs` |
| scripts | `Content/Scripts` **(fixed)** | `Assets/Scripts` | `Content/Blueprints` | `Scripts` | `page/src` **(fixed)** |
| ui | `UI` **(fixed)** | `Assets/UI` | `Content/UI` | `UI` | `page/src/ui` **(fixed)** |
| materials, textures, audio, animations, vfx, data | `Content/<Name>` | `Assets/<Name>` | `Content/<Name>` | `<Name>` | `page/public/<Name>` |

Fixed = the engine looks only there. Unity also uses `Assets/Editor/GDS` (our tools) and `Assets/Settings` (light and post presets). **Old projects** recorded as `game` or `legacy` keep their folder and its sub-folders (`Art/Materials`, `Animation`, …); nothing is renamed. Moving an old `_Game` out is the owner's call, done in the engine's editor so the references follow, then `--set project`.

Copy `GDD.md` here if it lived elsewhere. Set `projectPath` and `phase: greybox`.

Always `git init` (unless already a repo) with a Unity `.gitignore` — the 10-task checkpoints commit to it (`https://raw.githubusercontent.com/github/gitignore/main/Unity.gitignore`). Never commit `Library/`.
