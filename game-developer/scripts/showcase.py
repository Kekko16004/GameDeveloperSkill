#!/usr/bin/env python3
"""What the owner sees first on the panel: the latest shot, the journey of the game and its models (references/panel.md "Showcase").

  python showcase.py shot  PROJECT --image .gds/screenshots/x.png --caption "..." [--before .gds/screenshots/old.png]
  python showcase.py stage PROJECT idea|prototype|slice|full|publish --status todo|active|done|skipped [--text "..."] [--image ...]
  python showcase.py asset PROJECT ID --name "Lantern" --status working|review|approved|redo [--image ...] [--note "..."]
  python showcase.py map   PROJECT island|night|desert|space|city
  python showcase.py show  PROJECT                 the record as JSON

One file, .gds/showcase.json, written atomically. Captions and texts are for the owner: their language, no technical words.
Images must be inside .gds/screenshots, .gds/captures or .gds/screens (the only folders the panel serves). Standard library only.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gds_paths as gp  # noqa: E402

FILE = os.path.join(".gds", "showcase.json")
STAGES = ("idea", "prototype", "slice", "full", "publish")
STAGE_STATUS = ("todo", "active", "done", "skipped")
ASSET_STATUS = ("working", "review", "approved", "redo")
MAPS = ("island", "night", "desert", "space", "city")
IMAGE_DIRS = (".gds/screenshots/", ".gds/captures/", ".gds/screens/")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")


def load(project):
    try:
        with open(os.path.join(project, FILE), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}
    for key in ("shot", "stages", "assets"):
        if not isinstance(data.get(key), dict):
            data[key] = {}
    return data


def save(project, data):
    path = os.path.join(project, FILE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(path + ".tmp", path)
    return data


def image(project, rel):
    """REL checked and written with forward slashes; ValueError when the panel could not show it."""
    r = rel.replace("\\", "/")
    if os.path.isabs(rel):
        r = os.path.relpath(rel, os.path.abspath(project)).replace(os.sep, "/")
    if ".." in r.split("/") or not r.startswith(IMAGE_DIRS) or not r.lower().endswith(IMAGE_EXT):
        raise ValueError("image: %s must be a picture inside %s" % (rel, ", ".join(IMAGE_DIRS)))
    if not os.path.isfile(os.path.join(project, *r.split("/"))):
        raise ValueError("image: %s does not exist" % r)
    return r


def now():
    return time.strftime("%Y-%m-%d %H:%M")


def merge(old, **new):
    """OLD with the values that were given; None keeps what is there."""
    return dict(old, at=now(), **{k: v for k, v in new.items() if v is not None})


def set_shot(project, path, caption=None, before=None):
    data = load(project)
    data["shot"] = {"image": image(project, path), "caption": (caption or "").strip(), "at": now()}
    if before:
        data["shot"]["before"] = image(project, before)
    return save(project, data)


def set_stage(project, stage, status, text=None, path=None):
    if stage not in STAGES or status not in STAGE_STATUS:
        raise ValueError("stage: one of %s, status: one of %s" % (", ".join(STAGES), ", ".join(STAGE_STATUS)))
    data = load(project)
    data["stages"][stage] = merge(data["stages"].get(stage) or {}, status=status, text=text, image=image(project, path) if path else None)
    return save(project, data)


def set_asset(project, asset, status, name=None, path=None, note=None):
    if status not in ASSET_STATUS:
        raise ValueError("status: one of %s" % ", ".join(ASSET_STATUS))
    data = load(project)
    old = data["assets"].get(asset) or {}
    if status == "review" and not (path or old.get("image")):
        raise ValueError("asset: %s needs an --image before the owner can judge it" % asset)
    data["assets"][asset] = dict({"name": asset}, **merge(old, status=status, name=name, note=note, image=image(project, path) if path else None))
    return save(project, data)


def set_map(project, name):
    if name not in MAPS:
        raise ValueError("map: one of %s" % ", ".join(MAPS))
    return save(project, dict(load(project), map=name))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("shot", "stage", "asset", "map", "show"):
        sub.add_parser(name).add_argument("project")
    p = sub.choices
    p["shot"].add_argument("--image", required=True)
    p["shot"].add_argument("--caption", default="")
    p["shot"].add_argument("--before")
    p["stage"].add_argument("stage", choices=STAGES)
    p["stage"].add_argument("--status", choices=STAGE_STATUS, required=True)
    p["stage"].add_argument("--text")
    p["stage"].add_argument("--image")
    p["asset"].add_argument("asset")
    p["asset"].add_argument("--status", choices=ASSET_STATUS, required=True)
    p["asset"].add_argument("--name")
    p["asset"].add_argument("--image")
    p["asset"].add_argument("--note")
    p["map"].add_argument("map", choices=MAPS)
    a = ap.parse_args(argv)
    try:
        out = (set_shot(a.project, a.image, a.caption, a.before) if a.cmd == "shot"
               else set_stage(a.project, a.stage, a.status, a.text, a.image) if a.cmd == "stage"
               else set_asset(a.project, a.asset, a.status, a.name, a.image, a.note) if a.cmd == "asset"
               else set_map(a.project, a.map) if a.cmd == "map" else load(a.project))
    except ValueError as e:
        ap.error(str(e))
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
