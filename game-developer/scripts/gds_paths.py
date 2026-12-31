#!/usr/bin/env python3
"""Where the skill keeps its files in a game project, and where the game's content goes (references/project-attach.md "Folders").

Working files: everything the skill makes for itself lives under ONE hidden folder of the project root, `.gds/`:
  .gds/gates  .gds/lint  .gds/progress  .gds/tests  .gds/perf  .gds/bench  .gds/design-review  .gds/screens  .gds/design  (were docs/<name>)
  .gds/screenshots  .gds/captures  .gds/art  .gds/ui  .gds/blender  .gds/voxel  .gds/cc0  .gds/exports  .gds/_backup  (were at the root)
  .gds/GAME_TASKS.md  .gds/GAME_CONTEXT.md  .gds/ASSET-LEDGER.md  .gds/project.json  .gds/panel-*  .gds/engine-inbox (local fallback)
Stay at the root (the owner's documents and the launch skill's folder): GDD.md, DECISIONI.md, launch/.
Old projects: a file or folder still at its old place is READ there (fallback); new files are written under .gds/ only; an old file that
exists is updated in place. `migrate` moves the old ones into .gds/ (dry run unless --apply; never overwrites, never deletes a file).

Content root: the game's own content goes in the PROJECT'S OWN folders, stored in .gds/project.json:
  {"contentMode": "project" | "game" | "legacy", "contentRoot": "<project relative folder>"}
  project = NO wrapper folder: the main content folder itself (Content for Nucleon and Unreal, Assets for Unity, res:// for Godot); when
            it already has its own organisation (Levels or Maps, Materials, Scripts, Prefabs...) the skill ADAPTS to it, when it is empty
            or nearly empty it lays out the standard folders there;
  game    = OLD PROJECTS ONLY: a `Game` folder with the standard layout inside. Still read when recorded, never proposed to a new project;
  legacy  = an old `_Game` folder kept as it is (its own layout detected).
  The resolved "layout" (kind -> folder) is stored next to "contentRoot"; every worker and script uses it.
  "folders" holds the folders the owner named for a kind ("levels go in Content/Maps/Act1"): they win over everything detected.

  python gds_paths.py resolve PROJECT              what this folder is, reading only: ours | other | empty | missing, its engine, what to do next
  python gds_paths.py where PROJECT REL            the path to read REL from (and where a new one would be written)
  python gds_paths.py init PROJECT                 make .gds/, its .gitignore rules and, in a new game, the direction state (idempotent)
  python gds_paths.py content PROJECT [--engine E] the recorded content root, or the question to ask (JSON)
  python gds_paths.py content PROJECT --set project|game|legacy --engine E [--root FOLDER]   record the owner's answer + the layout
  python gds_paths.py content PROJECT --set project --folder levels=Content/Maps/Act1 [--folder ...]   the owner's own folders
  python gds_paths.py snapshot PROJECT             remember the files of the project (before a wave of work)
  python gds_paths.py check PROJECT                the files made since the snapshot that are in the wrong folder (exit 1 when there are)
  python gds_paths.py dir PROJECT KIND             the folder of one kind of content (levels, materials, textures, meshes, scripts, ui,
                                                   audio, prefabs, animations, vfx, data) from the recorded layout
  python gds_paths.py migrate PROJECT [--apply]    move the old root folders into .gds/ (dry run by default)
Standard library only.
"""
import argparse
import json
import os
import shutil
import sys

import direction as dr      # who decides what: a new game is born guided

WORK = ".gds"
# folders that used to live under docs/ and now sit directly under .gds/
DOCS_DIRS = ("gates", "lint", "progress", "tests", "perf", "bench", "design-review", "screens", "design", "engine-issues", "engine-inbox",
             "store", "telemetry")
DOCS_FILES = ("scene-map.md", "playtest.md")
# folders and files that used to live at the project root
ROOT_DIRS = ("screenshots", "captures", "art", "ui", "blender", "voxel", "cc0", "exports", "_backup")
ROOT_FILES = ("GAME_TASKS.md", "GAME_CONTEXT.md", "ASSET-LEDGER.md")
KEEP_AT_ROOT = ("GDD.md", "DECISIONI.md", "launch")
PROJECT_JSON = "project.json"
ENGINE_BASE = {"nucleon": "Content", "unity": "Assets", "unreal": "Content", "godot": "", "web": "page/public"}
CONTENT_MODES = ("project", "game", "legacy")
GITIGNORE = ["# game-developer skill (.gds/): heavy and machine-local files stay out of git; gates, specs, tasks, decisions stay in",
             ".gds/captures/", ".gds/screenshots/**/*.mp4", ".gds/cc0/", ".gds/blender/**/*.blend1", ".gds/_backup/", ".gds/panel-*",
             ".gds/perf/*.ncprof", ".gds/captures/perf/", ".gds/tests/tmp/"]


def new_rel(rel):
    """The place of REL under .gds/: `docs/gates/x` -> `gates/x`, `screenshots/a.png` -> `screenshots/a.png`, `.gds/x` -> `x`."""
    r = (rel or "").replace("\\", "/")
    while r.startswith("./"):
        r = r[2:]
    if r.startswith(WORK + "/"):
        r = r[len(WORK) + 1:]
    if r.startswith("docs/"):
        r = r[5:]
    return r.strip("/")


def legacy_rel(rel):
    """The old place of a .gds-relative path: `gates/x` -> `docs/gates/x`, `art/x` -> `art/x`."""
    r = new_rel(rel)
    first = r.split("/", 1)[0]
    if first in DOCS_DIRS or r in DOCS_FILES:
        return "docs/" + r
    return r


def work_dir(project):
    return os.path.join(os.path.abspath(project), WORK)


def write_path(project, rel, make_dirs=True):
    """Where a NEW file goes: always under .gds/ (its folder is made). An old file that exists is updated where it is: use read_path."""
    p = os.path.join(work_dir(project), *new_rel(rel).split("/"))
    if make_dirs:
        os.makedirs(os.path.dirname(p) if os.path.splitext(p)[1] else p, exist_ok=True)
    return p


def read_path(project, rel):
    """Where REL is now: .gds/ first, then its old place; the .gds/ path when neither exists (so a caller can create it)."""
    r = new_rel(rel)
    if r.split("/", 1)[0] in KEEP_AT_ROOT:
        return os.path.join(os.path.abspath(project), *r.split("/"))
    new = os.path.join(work_dir(project), *r.split("/"))
    if os.path.exists(new):
        return new
    old = os.path.join(os.path.abspath(project), *legacy_rel(r).split("/"))
    return old if os.path.exists(old) else new


def dirs(project, rel):
    """The existing folders that hold REL: [.gds/<rel>, <old place>] (a listing merges both, .gds/ first)."""
    out = []
    for p in (os.path.join(work_dir(project), *new_rel(rel).split("/")),
              os.path.join(os.path.abspath(project), *legacy_rel(rel).split("/"))):
        if os.path.isdir(p) and p not in out:
            out.append(p)
    return out


def listing(project, rel):
    """(name, path) of the files in REL across .gds/ and the old place, sorted by name; a name in .gds/ hides the old one."""
    seen = {}
    for d in dirs(project, rel):
        try:
            for n in os.listdir(d):
                p = os.path.join(d, n)
                if os.path.isfile(p) and n not in seen:
                    seen[n] = p
        except OSError:
            pass
    return sorted(seen.items())


def display(project, path):
    """A path as the project-relative text the docs and the panel show (`.gds/gates/12.md`, or `docs/gates/12.md` for an old one)."""
    return os.path.relpath(path, os.path.abspath(project)).replace(os.sep, "/")


# ---------------------------------------------------------------- project.json and the content root

class Damaged(SystemExit):
    """.gds/project.json is there and cannot be read: the program that needs it stops with this sentence. A guess would send files to the
    wrong folders, change who decides, and the next write would erase the owner's answers."""


def load_project(project):
    """{} when nothing is recorded yet. A file that is there and cannot be read raises Damaged, for readers and writers alike."""
    p = os.path.join(work_dir(project), PROJECT_JSON)
    if not os.path.lexists(p):
        return {}
    try:
        with open(p, encoding="utf-8-sig") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
        why = "non è un oggetto JSON"
    except (OSError, ValueError) as e:
        why = e
    rel = WORK + "/" + PROJECT_JSON
    back = (f"rimetti {rel}.bak (l'ultima versione buona) o quella di git" if os.path.exists(p + ".bak") else
            "rimetti la versione di git; se non c'è, spostalo da parte e riscrivi le risposte del proprietario con `content --set` e `workflow` (sono in GDD.md e DECISIONI.md)")
    raise Damaged(f"{rel} è rovinato ({why}). Non l'ho toccato. Cartelle e modo di lavorare non si indovinano: {back}")


def save_project(project, data):
    p = write_path(project, PROJECT_JSON)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.write("\n")
    if os.path.exists(p):                                  # the answers just read were valid: keep them one step back
        shutil.copyfile(p, p + ".bak")
    os.replace(tmp, p)
    return p


def detect_engine(project):
    p = os.path.abspath(project)
    if any(n.endswith(".ncproject") for n in safe_list(p)):
        return "nucleon"
    if os.path.isdir(os.path.join(p, "Assets")) and os.path.isdir(os.path.join(p, "ProjectSettings")):
        return "unity"
    if any(n.endswith(".uproject") for n in safe_list(p)):
        return "unreal"
    if os.path.isfile(os.path.join(p, "project.godot")):
        return "godot"
    if os.path.isfile(os.path.join(p, "rules", "Cargo.toml")) and os.path.isfile(os.path.join(p, "page", "package.json")):
        return "web"
    return load_project(project).get("engine")


def safe_list(p):
    try:
        return os.listdir(p)
    except OSError:
        return []


def legacy_content(project, engine):
    base = ENGINE_BASE.get(engine or "", "")
    rel = (base + "/_Game") if base else "_Game"
    return rel if os.path.isdir(os.path.join(os.path.abspath(project), *rel.split("/"))) else None


def game_content(engine):
    base = ENGINE_BASE.get(engine or "", "")
    return (base + "/Game") if base else "Game"


# The kinds of content and their standard folder names (option b inside `Game`, option a when the main folder is empty),
# then the names an existing project may already use for the same kind (option a adapts to them).
STANDARD = {"levels": "Levels", "materials": "Materials", "textures": "Textures", "meshes": "Meshes", "scripts": "Scripts", "ui": "UI",
            "audio": "Audio", "prefabs": "Prefabs", "animations": "Animations", "vfx": "VFX", "data": "Data"}
ENGINE_STANDARD = {"nucleon": {"meshes": "Models", "prefabs": "Actors"}, "unity": {"levels": "Scenes"},
                   "unreal": {"levels": "Maps", "prefabs": "Blueprints", "scripts": "Blueprints"}, "godot": {"levels": "Scenes"},
                   "web": {"levels": "levels", "meshes": "models"}}
ALIASES = {"levels": ("Levels", "Level", "Maps", "Map", "Scenes", "Scene", "Worlds"), "materials": ("Materials", "Material", "Mats"),
           "textures": ("Textures", "Texture", "Tex"), "meshes": ("Meshes", "Mesh", "Models", "Model", "Geometry", "Art/Models"),
           "scripts": ("Scripts", "Script", "Code", "Lua", "Source"), "ui": ("UI", "Ui", "Interface", "Widgets", "HUD"),
           "audio": ("Audio", "Sounds", "Sound", "SFX", "Music"), "prefabs": ("Prefabs", "Prefab", "Actors", "Blueprints"),
           "animations": ("Animations", "Animation", "Anims", "Anim"), "vfx": ("VFX", "FX", "Effects", "Particles"), "data": ("Data", "Config")}
# folders an engine looks in by itself, whatever the content root: Nucleon runs every .lua of Content/Scripts before the level loads
# (resources/lua/nc/game.lua) and its templates open the NUI page UI/index.html; they never move into Game/.
ENGINE_FIXED = {"nucleon": {"scripts": "Content/Scripts", "ui": "UI"}, "web": {"scripts": "page/src", "ui": "page/src/ui"}}
ADAPT_MIN_FOLDERS = 2        # at least this many recognised folders = "the project already has its own organisation"
ADAPT_MIN_FILES = 20         # ... or at least this many files in the content folder


def standard_layout(engine, root):
    names = dict(STANDARD, **ENGINE_STANDARD.get(engine or "", {}))
    out = {k: "/".join(x for x in (root, v) if x) for k, v in names.items()}
    out.update(ENGINE_FIXED.get(engine or "", {}))
    return out


def count_files(path, limit=200):
    n = 0
    for _, _, names in os.walk(path):
        n += len(names)
        if n >= limit:
            break
    return n


def resolve_layout(project, engine, root):
    """(layout map kind -> project relative folder, "detected" | "standard"). An organised folder: its own folders are kept for the kinds
    they hold and the standard name is used for the others; an empty or nearly empty one gets the standard layout."""
    base = os.path.join(os.path.abspath(project), *[x for x in (root or "").split("/") if x])
    std = standard_layout(engine, root)
    if not os.path.isdir(base):
        return std, "standard"
    have = {n.lower(): n for n in safe_list(base) if os.path.isdir(os.path.join(base, n))}
    found = {}
    for kind, names in ALIASES.items():
        for n in names:
            first = n.split("/")[0].lower()
            if first in have and os.path.isdir(os.path.join(base, have[first], *n.split("/")[1:])):
                found[kind] = "/".join(x for x in (root, have[first], *n.split("/")[1:]) if x)
                break
    if len(found) >= ADAPT_MIN_FOLDERS or count_files(base) >= ADAPT_MIN_FILES:
        return {**std, **found, **ENGINE_FIXED.get(engine or "", {})}, "detected"
    return std, "standard"


def content_root(project, engine=None):
    """{"root", "mode", "layout", "recorded", "ask", "options"}: the recorded answer, else what to propose (asked in the interview, topic resources.folders)."""
    engine = engine or detect_engine(project)
    data = load_project(project)
    if data.get("contentRoot") is not None and data.get("contentMode") in CONTENT_MODES:
        layout = data.get("layout") or resolve_layout(project, engine, data["contentRoot"])[0]
        return {"root": data["contentRoot"], "mode": data["contentMode"], "layout": layout, "layoutSource": data.get("layoutSource", "detected"),
                "recorded": True, "ask": False, "engine": engine}
    legacy = legacy_content(project, engine)
    base = ENGINE_BASE.get(engine or "", "")
    options = [{"mode": "project", "root": base, "label": "I work directly in your project's own folders (%s)" % (base or "res://")}]
    if legacy:
        options.append({"mode": "legacy", "root": legacy, "label": "keep the existing `%s` folder" % legacy})
    guess = legacy or base
    layout, source = resolve_layout(project, engine, guess)
    # one possible answer = nothing to ask: show the folders, then record it with --set project
    return {"root": guess, "mode": "legacy" if legacy else "project", "layout": layout, "layoutSource": source, "recorded": False,
            "ask": len(options) > 1, "engine": engine, "options": options}


def clean_folder(engine, kind, folder):
    """A folder named by the owner, project relative; ValueError when it leaves the project or the engine would never load it."""
    if kind not in STANDARD:
        raise ValueError("folder: unknown kind %s (one of %s)" % (kind, ", ".join(sorted(STANDARD))))
    f = folder.replace("\\", "/").strip().rstrip("/")
    parts = [x for x in f.split("/") if x not in ("", ".")]
    if not parts or f.startswith("/") or ":" in f or ".." in parts:
        raise ValueError("folder: %s must be a folder inside the project" % folder)
    f = "/".join(parts)
    fixed = ENGINE_FIXED.get(engine or "", {}).get(kind)
    if fixed and f != fixed and not f.startswith(fixed + "/"):
        raise ValueError("folder: %s only loads %s from %s, so %s would be ignored" % (engine, kind, fixed, f))
    return f


def set_content(project, mode, engine=None, root=None, folders=None):
    """Record the owner's answer, the folders they named (kind -> folder) and the resolved layout in .gds/project.json."""
    engine = engine or detect_engine(project)
    if mode not in CONTENT_MODES:
        raise ValueError("mode: one of %s" % ", ".join(CONTENT_MODES))
    if root is None:
        root = {"project": ENGINE_BASE.get(engine or "", ""), "game": game_content(engine),
                "legacy": legacy_content(project, engine) or game_content(engine)}[mode]
    root = root.replace("\\", "/").strip("/")
    layout, source = (standard_layout(engine, root), "standard") if mode == "game" else resolve_layout(project, engine, root)
    data = load_project(project)
    named = dict(data.get("folders") or {}, **{k: clean_folder(engine, k, v) for k, v in (folders or {}).items()})
    if named:
        layout = {**layout, **named}
        data["folders"] = named
    data.update(version=1, engine=engine or data.get("engine"), contentMode=mode, contentRoot=root, layout=layout, layoutSource=source,
                workDir=WORK)
    save_project(project, data)
    return data


MODEL_BACKENDS = ("nmodeller",)
OLD_MODEL_BACKENDS = ("blender", "auto")   # read in projects that recorded them, only for the assets born there (references/blender-old.md)


def model_backend(project):
    """Who models the 3D assets. Always NucleonModeller, never asked; a project that recorded an older answer reports it as `old`."""
    b = load_project(project).get("modelBackend")
    return {"backend": "nmodeller", "ask": False, **({"old": b} if b in OLD_MODEL_BACKENDS else {})}


def set_model_backend(project, backend):
    """Record the modeller in .gds/project.json (`modelBackend`): moves an old project to the native one."""
    if backend not in MODEL_BACKENDS:
        raise ValueError("backend: one of %s" % ", ".join(MODEL_BACKENDS))
    data = load_project(project)
    data.update(version=data.get("version", 1), modelBackend=backend, workDir=data.get("workDir", WORK))
    save_project(project, data)
    return data


WORKFLOW_CHOICES = {"mode": ("autonomous", "director"), "gameplayFirst": ("yes", "no"), "modelling": ("structured", "classic"),
                    "variantPick": ("reviewer", "owner")}
# what an old project (no answer recorded) has always done: the continuous flow, rough shapes only in the greybox, classic modelling
WORKFLOW_OLD = {"mode": "autonomous", "gameplayFirst": "no", "modelling": "classic", "variantPick": "reviewer"}


def workflow(project):
    """The four workflow answers of the start interview (references/workflow-modes.md): mode, gameplayFirst, modelling, variantPick.
    Not recorded -> ask: true (an old project keeps `WORKFLOW_OLD`). Director mode always has the owner pick the 2D variants."""
    data = load_project(project)
    rec = data.get("workflow") if isinstance(data.get("workflow"), dict) else {}
    ok = all(rec.get(k) in v for k, v in WORKFLOW_CHOICES.items())
    out = {k: (rec.get(k) if rec.get(k) in v else WORKFLOW_OLD[k]) for k, v in WORKFLOW_CHOICES.items()}
    if out["mode"] == "director":
        out["variantPick"] = "owner"
    return dict(out, ask=not ok)


def set_workflow(project, **answers):
    """Record some or all of the workflow answers in .gds/project.json (`workflow`). Unknown value -> ValueError."""
    data = load_project(project)
    rec = dict(data.get("workflow") or {})
    for k, v in answers.items():
        if v is None:
            continue
        if k not in WORKFLOW_CHOICES or v not in WORKFLOW_CHOICES[k]:
            raise ValueError("%s: one of %s" % (k, ", ".join(WORKFLOW_CHOICES.get(k, ()))))
        rec[k] = v
    if rec.get("mode") == "director":
        rec["variantPick"] = "owner"
    data.update(version=data.get("version", 1), workflow=rec, workDir=data.get("workDir", WORK))
    save_project(project, data)
    return workflow(project)


def fun_gate(project, stretch, passed_by=None):
    """The fun gates of the gameplay-first flow: the first playable stretch (and every later one) is fun before any advanced model enters it.
    With passed_by (owner | skill) the gate is recorded as passed; without, the state is read: {passed, by, at}."""
    import datetime
    data = load_project(project)
    gates = dict(data.get("funGates") or {})
    if passed_by:
        if passed_by not in ("owner", "skill"):
            raise ValueError("passed-by: owner or skill")
        gates[stretch] = {"passed": True, "by": passed_by, "at": datetime.datetime.now().replace(microsecond=0).isoformat()}
        data.update(version=data.get("version", 1), funGates=gates, workDir=data.get("workDir", WORK))
        save_project(project, data)
    g = gates.get(stretch)
    return {"stretch": stretch, "passed": bool(g), "by": (g or {}).get("by"), "at": (g or {}).get("at")}


def content_dir(project, kind, engine=None):
    """The folder of one kind of content (levels, materials, textures, meshes, scripts, ui, audio, prefabs, animations, vfx, data)."""
    info = content_root(project, engine)
    rel = info["layout"].get(kind) or "/".join(x for x in (info["root"], STANDARD.get(kind, kind)) if x)
    return os.path.join(os.path.abspath(project), *rel.split("/"))


def content_rel(project, kind, engine=None):
    """The same folder as a project path with forward slashes ("Content/Models"), the form the engines and their files use."""
    return os.path.relpath(content_dir(project, kind, engine), os.path.abspath(project)).replace(os.sep, "/")


def content_path(project, *parts, engine=None):
    """A path inside the game's content root (recorded, else the proposal)."""
    root = content_root(project, engine)["root"]
    return os.path.join(os.path.abspath(project), *[x for x in root.split("/") if x], *parts)


# ---------------------------------------------------------------- did the files land where they should?

SNAPSHOT = "progress/folder-snapshot.json"
# built or downloaded by the engine and the tools: never the skill's own content
SKIP_DIRS = {".git", WORK, "launch", "node_modules", "target", "dist", "build", "Library", "Temp", "Logs", "obj", "Saved", "Intermediate",
             "DerivedDataCache", "Binaries", ".godot", ".vs", ".vscode", ".idea", "__pycache__"}
# extension -> the kinds of folder it may live in; the first one is where it is sent
FILE_KINDS = {}
for _kinds, _exts in ((("levels",), ".unity .umap .nclevel"), (("materials", "meshes", "vfx", "ui"), ".mat .ncmat"),
                      (("scripts", "ui"), ".lua .cs .gd"), (("audio",), ".wav .ogg .mp3 .flac"),
                      (("meshes", "prefabs", "animations"), ".fbx .glb .gltf .obj"), (("prefabs", "vfx", "ui"), ".prefab"),
                      (("animations", "ui"), ".anim .controller"),
                      (("textures", "materials", "meshes", "ui", "vfx", "levels"), ".png .jpg .jpeg .tga .exr .hdr .webp .ktx2 .dds")):
    for _e in _exts.split():
        FILE_KINDS[_e] = _kinds
# folders an engine gives a meaning to: content is allowed there whatever the layout says
ENGINE_SPECIAL = {"unity": ("Assets/Editor", "Assets/Plugins", "Assets/Resources", "Assets/StreamingAssets", "Assets/Settings", "Assets/Tests")}


def project_files(project):
    base = os.path.abspath(project)
    out = []
    for root, folders, names in os.walk(base):
        folders[:] = [f for f in folders if f not in SKIP_DIRS]
        out += [os.path.relpath(os.path.join(root, n), base).replace(os.sep, "/") for n in names]
    return sorted(out)


def snapshot(project):
    """Remember the project's files, so `check` judges only what is made from here on (never the owner's own files)."""
    files = project_files(project)
    with open(write_path(project, SNAPSHOT), "w", encoding="utf-8", newline="\n") as f:
        json.dump(files, f)
    return {"ok": True, "files": len(files)}


def misplaced(rel, layout, engine):
    """None when REL is in a right place, else the folder it belongs to. Unknown file types are judged only inside the content folder."""
    inside = lambda folder: folder and rel.startswith(folder.rstrip("/") + "/")
    if any(inside(f) for f in ENGINE_SPECIAL.get(engine or "", ())):
        return None
    name = rel[:-5] if rel.endswith(".meta") else rel
    kinds = FILE_KINDS.get(os.path.splitext(name)[1].lower())
    if kinds:
        return None if any(inside(layout.get(k)) for k in kinds) else layout.get(kinds[0])
    # a type we do not know: right in any folder of the layout, wrong in a folder invented next to them
    base = ENGINE_BASE.get(engine or "", "")
    if not base or not inside(base) or rel.count("/") <= base.count("/") + 1 or any(inside(f) for f in layout.values()):
        return None
    return base


def check(project):
    """The files made since the snapshot that are not where the recorded layout wants them: [{file, shouldBeIn}]."""
    info = content_root(project)
    if not info["recorded"]:
        return {"ok": False, "error": "the folders are not recorded yet: content PROJECT --set project", "wrong": []}
    p = read_path(project, SNAPSHOT)
    if not os.path.isfile(p):
        return {"ok": False, "error": "no snapshot: run `snapshot` before the work starts", "wrong": []}
    with open(p, encoding="utf-8") as f:
        before = set(json.load(f))
    new = [f for f in project_files(project) if f not in before and "/" in f]
    # a .meta or a folder marker follows its own file or folder
    names = {f.rsplit(".meta", 1)[0] for f in new if f.endswith(".meta")}
    dirs_ = {f.rsplit("/", n)[0] for f in new for n in range(1, f.count("/") + 1)}
    new = [f for f in new if not (f.endswith(".meta") and f[:-5] in names & dirs_)]
    wrong = [{"file": f, "shouldBeIn": w} for f in new for w in [misplaced(f, info["layout"], info["engine"])] if w]
    return {"ok": not wrong, "checked": len(new), "wrong": wrong}


# ---------------------------------------------------------------- init and migration

def init_direction(project):
    """A new game starts guided, with its direction state already there (direction.py). A project that already has work of the skill keeps
    the choices it was born with: writing a guided state there would stop tasks that are running. An existing state is never touched."""
    if dr.found(project):
        return "kept"
    if any(os.path.exists(read_path(project, n)) for n in ("GAME_TASKS.md", "GAME_CONTEXT.md")) or dr.gdd_status(project) not in (None, "draft"):
        return "legacy"
    dr.save(project, dr.new_state("game"))
    return "created"


def resolve(project):
    """What the folder is, without writing anything."""
    load_project(project)                                  # damaged answers are said here, at the first command, not at the first wrong folder
    ours = [n for n in (os.path.join(WORK, PROJECT_JSON), "GDD.md", "GAME_TASKS.md", os.path.join(WORK, "GAME_TASKS.md")) if os.path.exists(os.path.join(project, n))]
    if ours or dr.found(project):
        kind, step = "ours", "/resumegame"
    elif not os.path.isdir(project):
        kind, step = "missing", "ask where the game will live, then interview"
    elif [n for n in safe_list(project) if not n.startswith(".")]:
        kind, step = "other", "project-attach.md: adopt its folders, never recreate"
    else:
        kind, step = "empty", "interview"
    return {"kind": kind, "engine": detect_engine(project), "next": step}


def init(project):
    os.makedirs(work_dir(project), exist_ok=True)
    gi = os.path.join(os.path.abspath(project), ".gitignore")
    have = open(gi, encoding="utf-8").read().splitlines() if os.path.isfile(gi) else []
    add = [l for l in GITIGNORE if l not in have]
    if add:
        with open(gi, "a", encoding="utf-8", newline="\n") as f:
            f.write(("\n" if have and have[-1].strip() else "") + "\n".join(add) + "\n")
    return {"ok": True, "work": work_dir(project), "gitignoreAdded": add, "direction": init_direction(project)}


def migration_plan(project):
    """[(old abs path, new abs path, kind)] for every old folder / file that has no twin under .gds/ yet; conflicts listed apart."""
    p = os.path.abspath(project)
    plan, conflicts = [], []
    items = [("docs/" + d, d) for d in DOCS_DIRS] + [("docs/" + f, f) for f in DOCS_FILES] + [(d, d) for d in ROOT_DIRS] + [(f, f) for f in ROOT_FILES]
    for old_rel, rel in items:
        old = os.path.join(p, *old_rel.split("/"))
        if not os.path.exists(old):
            continue
        new = os.path.join(work_dir(project), *rel.split("/"))
        if os.path.isdir(old):
            for root, _, names in os.walk(old):
                for n in names:
                    src = os.path.join(root, n)
                    dst = os.path.join(new, os.path.relpath(src, old))
                    (conflicts if os.path.exists(dst) else plan).append((src, dst, "file"))
        else:
            (conflicts if os.path.exists(new) else plan).append((old, new, "file"))
    return plan, conflicts


def migrate(project, apply=False):
    plan, conflicts = migration_plan(project)
    moved = []
    if apply:
        for src, dst, _ in plan:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
            moved.append(dst)
        # empty old folders only (a folder that still holds a conflicting file stays)
        for old_rel in ["docs/" + d for d in DOCS_DIRS] + list(ROOT_DIRS):
            old = os.path.join(os.path.abspath(project), *old_rel.split("/"))
            for root, _, _ in (os.walk(old, topdown=False) if os.path.isdir(old) else []):
                try:
                    if not os.listdir(root):
                        os.rmdir(root)
                except OSError:
                    pass
    rel = lambda x: display(project, x)
    return {"ok": True, "apply": apply, "toMove": [[rel(s), rel(d)] for s, d, _ in plan], "moved": len(moved),
            "conflicts": [[rel(s), rel(d)] for s, d, _ in conflicts],
            "note": "dry run: nothing moved; run again with --apply to move (nothing is overwritten or deleted)" if not apply else
                    "moved; conflicting files were left at their old place: compare them by hand"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("where")
    w.add_argument("project")
    w.add_argument("rel")
    sub.add_parser("resolve").add_argument("project")
    i = sub.add_parser("init")
    i.add_argument("project")
    c = sub.add_parser("content")
    c.add_argument("project")
    c.add_argument("--engine", choices=sorted(ENGINE_BASE))
    c.add_argument("--set", choices=CONTENT_MODES)
    c.add_argument("--root")
    c.add_argument("--folder", action="append", default=[], metavar="KIND=FOLDER", help="a folder the owner named for one kind of content")
    for name in ("snapshot", "check"):
        sub.add_parser(name).add_argument("project")
    b = sub.add_parser("backend")
    b.add_argument("project")
    b.add_argument("--set", choices=MODEL_BACKENDS)
    wf = sub.add_parser("workflow")
    wf.add_argument("project")
    for key, flag in (("mode", "--mode"), ("gameplayFirst", "--gameplay-first"), ("modelling", "--modelling"), ("variantPick", "--variant-pick")):
        wf.add_argument(flag, dest=key, choices=WORKFLOW_CHOICES[key])
    fg = sub.add_parser("fun-gate")
    fg.add_argument("project")
    fg.add_argument("stretch")
    fg.add_argument("--passed-by", choices=("owner", "skill"))
    d = sub.add_parser("dir")
    d.add_argument("project")
    d.add_argument("kind", choices=sorted(STANDARD))
    d.add_argument("--engine", choices=sorted(ENGINE_BASE))
    m = sub.add_parser("migrate")
    m.add_argument("project")
    m.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    try:
        return run(ap, a)
    except Damaged as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return 2


def run(ap, a):
    if a.cmd == "where":
        out = {"read": read_path(a.project, a.rel), "write": write_path(a.project, a.rel, make_dirs=False)}
    elif a.cmd == "resolve":
        out = resolve(a.project)
    elif a.cmd == "init":
        out = init(a.project)
    elif a.cmd == "dir":
        out = {"kind": a.kind, "path": content_dir(a.project, a.kind, a.engine)}
    elif a.cmd == "backend":
        out = set_model_backend(a.project, a.set) if a.set else model_backend(a.project)
    elif a.cmd == "workflow":
        given = {k: getattr(a, k) for k in WORKFLOW_CHOICES}
        out = set_workflow(a.project, **given) if any(given.values()) else workflow(a.project)
    elif a.cmd == "fun-gate":
        out = fun_gate(a.project, a.stretch, a.passed_by)
    elif a.cmd == "content":
        if a.folder and not a.set:
            ap.error("--folder needs --set")
        if any("=" not in f for f in a.folder):
            ap.error("--folder: KIND=FOLDER")
        try:
            out = (set_content(a.project, a.set, a.engine, a.root, dict(f.split("=", 1) for f in a.folder)) if a.set
                   else content_root(a.project, a.engine))
        except ValueError as e:
            ap.error(str(e))
    elif a.cmd == "snapshot":
        out = snapshot(a.project)
    elif a.cmd == "check":
        out = check(a.project)
    else:
        out = migrate(a.project, a.apply)
    print(json.dumps(out, ensure_ascii=False))
    return 1 if a.cmd == "check" and not out["ok"] else 0


if __name__ == "__main__":
    sys.exit(main())
