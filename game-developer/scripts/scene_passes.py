#!/usr/bin/env python3
"""Climb a scene from draft to finished, one proven pass at a time (references/scene-passes.md).

    scene_passes.py init   --scene ID --sentence TEXT [--cameras wide,play,close] [--skip story="background only"]
    scene_passes.py shot   --scene ID --pass forms --camera play --image FILE [--stage before|after]
    scene_passes.py close  --scene ID --pass forms --verdict better|same|worse --weakest TEXT --by NAME --judge NAME [--change TEXT]
    ... close --pass materials also takes --surfaces MODELS [--allow NAME=why] (references/surfaces.md)
    ... close --pass contact also takes --things MODELS [--allow NAME=why]: what stands free has its weight over its feet (stand_check.py)
    scene_passes.py reopen --scene ID --pass light --why TEXT
    scene_passes.py score  --scene ID --judge NAME --values 4,3,3,4,3,4,3,3,4,3
    scene_passes.py status | check | board --scene ID

State: <gds>/scenes/ID/passes.json with a copy of every picture. The "after" of a pass is the "before" of the next one. `check` exits 1 until
every pass is closed as better with new pictures from every camera and the score reaches the bar. Pictures need Pillow only for `board`
and for the comparison of pixels; without it the bytes are compared.
"""
import argparse
import datetime
import fnmatch
import hashlib
import json
import shutil
import sys
from pathlib import Path

PASSES = ["forms", "secondary", "contact", "materials", "story", "accident", "light", "air", "life", "response", "picture", "cost"]
OPTIONAL = {"story", "accident", "response"}
MARKS = ["composition", "shape language", "materials", "scale", "contact", "light", "depth", "life", "story", "finish"]
CURE = {"composition": "forms", "shape language": "secondary", "materials": "materials", "scale": "secondary", "contact": "contact", "light": "light", "depth": "air", "life": "life", "story": "story", "finish": "picture"}
LOWEST, AVERAGE, SAME = 3, 3.4, 0.004


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def difference(a, b):
    """0 = the same picture, 1 = black against white; None when Pillow is missing and the bytes differ."""
    a, b = Path(a), Path(b)
    if hashlib.sha256(a.read_bytes()).digest() == hashlib.sha256(b.read_bytes()).digest():
        return 0.0
    try:
        from PIL import Image, ImageChops, ImageStat
    except ImportError:
        return None
    x, y = (Image.open(p).convert("RGB") for p in (a, b))
    if x.size != y.size:
        return -1.0
    size = (min(320, x.width), max(1, min(320, x.width) * x.height // x.width))      # small: grain and one moving leaf are not a change
    return sum(ImageStat.Stat(ImageChops.difference(x.resize(size), y.resize(size))).mean) / 3 / 255


class Scene:
    def __init__(self, root, name):
        if not name or not all(c.isalnum() or c in "-_" for c in name):
            raise ValueError("the scene id takes letters, digits, - and _")
        self.dir = Path(root) / "scenes" / name
        self.file = self.dir / "passes.json"
        self.name = name

    def load(self):
        if not self.file.is_file():
            raise ValueError(f"no scene {self.name}: run init first")
        self.d = json.loads(self.file.read_text(encoding="utf-8"))
        return self

    def save(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(self.file)

    def todo(self):
        return [p for p in PASSES if p not in self.d["skipped"]]

    def current(self):
        return next((p for p in self.todo() if self.d["passes"].get(p, {}).get("state") != "closed"), None)

    def before(self, name):
        """Pictures the pass started from: its own, or the last ones of the passes below it."""
        got = dict(self.d["passes"].get(name, {}).get("before", {}))
        for p in reversed(self.todo()[:self.todo().index(name)]):
            for cam, image in self.d["passes"].get(p, {}).get("after", {}).items():
                got.setdefault(cam, image)
        return got

    def problems(self, name):
        e = self.d["passes"].get(name, {})
        old, new, out = self.before(name), e.get("after", {}), []
        for cam in self.d["cameras"]:
            if cam not in new:
                out.append(f"{name}: no picture after the work from camera {cam}")
                continue
            if not (self.dir / new[cam]).is_file():
                out.append(f"{name}: the picture of camera {cam} is gone")
                continue
            if cam not in old:
                out.append(f"{name}: no picture before the work from camera {cam}")
        pairs = [(c, difference(self.dir / old[c], self.dir / new[c])) for c in self.d["cameras"] if c in old and c in new and (self.dir / old[c]).is_file() and (self.dir / new[c]).is_file()]
        out += [f"{name}: camera {c} changed size between before and after" for c, v in pairs if v == -1.0]
        moved = [v for _, v in pairs if v is None or v > SAME]
        if pairs and name != "cost" and not moved:
            out.append(f"{name}: before and after are the same picture from every camera")
        if name == "cost" and any(v is not None and v > 0.05 for _, v in pairs):
            out.append("cost: the optimisation changed the picture")
        return out


def surfaces(places, allow):
    """Read the materials of the scene: .glb files, folders of them, a Unity Assets folder, or 'flat: why' when the look asked for is flat."""
    if not places:
        raise ValueError("--surfaces MODELS: the .glb files, their folder or Assets of Unity, for plastic_check.py; or \"flat: why\" when the look is flat by choice")
    if places[0].startswith("flat:"):
        if len(places[0].split()) < 3:
            raise ValueError("--surfaces \"flat: why\", in words")
        return places[0]
    try:
        import paint_or_mesh
        import plastic_check
    except ImportError as why:
        raise ValueError(f"{why}: python -m pip install numpy pillow in the environment of this project, the relief of the materials is measured") from why
    reasons = [row.partition("=") for row in allow]
    if any(len(w.split()) < 2 for _, _, w in reasons):
        raise ValueError("--allow NAME=why, in words")
    rows, paint = {}, []
    for place in map(Path, places):
        if place.is_dir() and next(place.rglob("*.mat"), None):
            rows.update(plastic_check.judge_unity(place))
            paint += paint_or_mesh.judge_unity(place)
        files = sorted(place.rglob("*.glb")) if place.is_dir() else [place]
        if not files and not rows or not place.exists():
            raise ValueError(f"no .glb and no .mat in {place}")
        for f in files:
            rows.update({f"{f.stem}/{k}": v for k, v in plastic_check.judge(f).items()})
            paint += [(f"{f.stem}/{r[0]}", *r[1:]) for r in paint_or_mesh.judge(f)]
    bad = [f"{k}: {v[2][0]}" for k, v in rows.items() if v[1] and not any(fnmatch.fnmatchcase(n, p.strip()) for n in (k, k.rpartition("/")[2], *v[0]) for p, _, _ in reasons)]
    solid = [r[0] for r in paint if r[1] == "paint" and not any(fnmatch.fnmatchcase(n, p.strip()) for n in (r[0], r[0].rpartition("/")[2]) for p, _, _ in reasons)]
    if solid:
        raise ValueError(f"{len(solid)} parts are paint made of mesh (references/surfaces.md): {', '.join(solid[:8])}")
    if bad:
        raise ValueError(f"{len(bad)} of {len(rows)} materials look like plastic (references/surfaces.md): " + "; ".join(bad[:8]))
    return f"{len(rows)} materials measured"


def things(places, allow):
    """Would the free-standing things of the scene stay up? .glb files or folders of them, or 'none: why'."""
    if not places:
        raise ValueError("--things MODELS: the .glb files of what stands free, or their folder, for stand_check.py; or \"none: why\" when nothing does")
    if places[0].startswith("none:"):
        if len(places[0].split()) < 3:
            raise ValueError("--things \"none: why\", in words")
        return places[0]
    try:
        import stand_check
    except ImportError as why:
        raise ValueError(f"{why}: python -m pip install numpy scipy in the environment of this project, the balance of the things is measured") from why
    reasons = [row.partition("=") for row in allow]
    if any(len(w.split()) < 2 for _, _, w in reasons):
        raise ValueError("--allow NAME=why, in words")
    files = [f for place in map(Path, places) for f in (sorted(place.rglob("*.glb")) if place.is_dir() else [place])]
    if not files or not all(f.is_file() for f in files):
        raise ValueError(f"no .glb in {', '.join(places)}")
    rows = [(f.stem, r) for f in files for r in stand_check.judge_file(f)]
    down = [stand_check.line(r["name"], r).split(". ")[0].replace("FALLS    ", "") for stem, r in rows if r["state"] == "falls"
            and not any(fnmatch.fnmatchcase(n, p.strip()) for n in (stem, r["name"]) for p, _, _ in reasons)]
    if down:
        raise ValueError(f"{len(down)} of {len(rows)} things would fall over; turn them, or --allow NAME=\"hangs from the beam\": " + "; ".join(down[:6]))
    return f"{len(rows)} things stand"


def check(s):
    out = []
    for p in s.todo():
        e = s.d["passes"].get(p, {})
        if e.get("state") != "closed":
            out.append(f"{p}: open")
            continue
        out += s.problems(p)
    score = s.d.get("score")
    if not score:
        out.append("no score from a reviewer")
    else:
        low = min(score["values"].items(), key=lambda kv: kv[1])
        mean = sum(score["values"].values()) / len(MARKS)
        if low[1] < LOWEST or mean < AVERAGE:
            out.append(f"score {mean:.1f}, lowest {low[0]} {low[1]}: reopen {CURE[low[0]]}")
        last = max((e.get("closed", "") for e in s.d["passes"].values()), default="")
        if score["at"] < last:
            out.append("the score is older than the last pass: score again")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["init", "shot", "close", "reopen", "score", "status", "check", "board"])
    ap.add_argument("--scene", required=True)
    ap.add_argument("--gds", default=".gds", help="the project's GDS folder")
    ap.add_argument("--sentence")
    ap.add_argument("--cameras", default="wide,play,close")
    ap.add_argument("--skip", action="append", default=[], metavar='PASS="reason"')
    ap.add_argument("--pass", dest="step", choices=PASSES)
    ap.add_argument("--camera")
    ap.add_argument("--image")
    ap.add_argument("--stage", choices=["before", "after"], default="after")
    ap.add_argument("--verdict", choices=["better", "same", "worse"])
    ap.add_argument("--weakest")
    ap.add_argument("--change")
    ap.add_argument("--by", help="who did the work of the pass")
    ap.add_argument("--judge", help="who compared the pictures; never the one who did the work")
    ap.add_argument("--surfaces", action="append", default=[], metavar="MODELS", help="to close `materials`: .glb files, a folder of them or Assets of Unity; or \"flat: why\"")
    ap.add_argument("--things", action="append", default=[], metavar="MODELS", help="to close `contact`: .glb files of what stands free, or their folder; or \"none: why\"")
    ap.add_argument("--allow", action="append", default=[], metavar="NAME=why", help="a material that is smooth on purpose, a thing that is held, hung or planted")
    ap.add_argument("--why")
    ap.add_argument("--values")
    a = ap.parse_args(argv)
    try:
        s = Scene(a.gds, a.scene)
        if a.command == "init":
            if s.file.is_file():
                raise ValueError(f"scene {a.scene} exists: use status")
            if not (a.sentence or "").strip():
                raise ValueError("--sentence: where are we, who lives here, what just happened")
            cams = [c.strip() for c in a.cameras.split(",") if c.strip()]
            if len(set(cams)) < 3 or not all(c.isalnum() for c in cams):
                raise ValueError("three different cameras: the place, the player's view, one metre from a surface")
            skipped = {}
            for x in a.skip:
                k, _, why = x.partition("=")
                if k not in OPTIONAL or not why.strip():
                    raise ValueError(f"--skip takes {', '.join(sorted(OPTIONAL))} with a reason")
                skipped[k] = why.strip().strip('"')
            s.d = {"schema": "gds.scene-passes/1", "scene": a.scene, "sentence": a.sentence.strip(), "cameras": cams, "skipped": skipped, "passes": {}, "score": None, "history": [{"at": now(), "event": "init"}]}
            s.save()
            print(json.dumps({"ok": True, "next": s.current()}))
            return 0
        s.load()
        if a.command in ("shot", "close", "reopen") and not a.step:
            raise ValueError("--pass is missing")
        if a.command in ("shot", "close") and a.step in s.d["skipped"]:
            raise ValueError(f"{a.step} was skipped: {s.d['skipped'][a.step]}")
        if a.command == "shot":
            if a.camera not in s.d["cameras"]:
                raise ValueError(f"--camera is one of {', '.join(s.d['cameras'])}")
            src = Path(a.image or "")
            if not src.is_file():
                raise ValueError(f"no picture {a.image}")
            if a.step != s.current():
                raise ValueError(f"the open pass is {s.current()}: close it, or reopen {a.step}")
            e = s.d["passes"].setdefault(a.step, {"state": "open", "tries": 0})
            rel = f"{PASSES.index(a.step) + 1:02d}-{a.step}-{a.stage}-{a.camera}{src.suffix.lower()}"
            s.dir.mkdir(parents=True, exist_ok=True)
            if src.resolve() != (s.dir / rel).resolve():
                shutil.copyfile(src, s.dir / rel)
            e.setdefault(a.stage, {})[a.camera] = rel
            s.save()
            print(json.dumps({"ok": True, "stored": rel}))
            return 0
        if a.command == "close":
            if a.step != s.current():
                raise ValueError(f"the open pass is {s.current()}")
            if not a.verdict or not all((x or "").strip() for x in (a.weakest, a.by, a.judge)):
                raise ValueError("--verdict, --weakest, --by and --judge are needed")
            if a.by.strip() == a.judge.strip():
                raise ValueError("who did the work does not judge it")
            e = s.d["passes"].setdefault(a.step, {"state": "open", "tries": 0})
            bad = s.problems(a.step)
            if bad:
                raise ValueError("; ".join(bad))
            if a.step == "materials" and a.verdict == "better":
                e["surfaces"] = surfaces(a.surfaces, a.allow)
            if a.step == "contact" and a.verdict == "better":
                e["things"] = things(a.things, a.allow)
            e["tries"] = e.get("tries", 0) + 1
            s.d["history"].append({"at": now(), "event": a.verdict, "pass": a.step, "weakest": a.weakest, "by": a.by.strip(), "judge": a.judge.strip(), "change": a.change or ""})
            if a.verdict == "better":
                e.update(state="closed", closed=now(), weakest=a.weakest, judge=a.judge, misses=0)
                s.save()
                print(json.dumps({"ok": True, "closed": a.step, "next": s.current() or "score"}))
                return 0
            e["misses"] = e.get("misses", 0) + 1
            s.save()
            say = "twice without a gain: the cause is in an earlier pass, usually forms or light; reopen it" if e["misses"] >= 2 else "go back to the picture before and try another idea"
            print(json.dumps({"ok": False, "pass": a.step, "verdict": a.verdict, "do": say}))
            return 1
        if a.command == "reopen":
            if not (a.why or "").strip():
                raise ValueError("--why is missing")
            if a.step in s.d["skipped"]:
                s.d["skipped"].pop(a.step)
            e = s.d["passes"].setdefault(a.step, {"tries": 0})
            latest = {}
            for p in s.todo():
                latest.update(s.d["passes"].get(p, {}).get("after", {}))
            e.update(state="open", before=latest or e.get("before", {}), misses=0)             # compare with the scene of today
            e.pop("after", None)
            s.d["history"].append({"at": now(), "event": "reopen", "pass": a.step, "why": a.why})
            s.save()
            print(json.dumps({"ok": True, "open": a.step}))
            return 0
        if a.command == "score":
            v = [float(x) for x in (a.values or "").split(",") if x.strip()]
            if len(v) != len(MARKS) or not all(0 <= x <= 4 for x in v) or not (a.judge or "").strip():
                raise ValueError(f"--judge and ten --values from 0 to 4: {', '.join(MARKS)}")
            if a.judge.strip() in {h.get("by") for h in s.d["history"]}:
                raise ValueError(f"{a.judge} worked on the scene: the score comes from someone else")
            s.d["score"] = {"at": now(), "judge": a.judge, "values": dict(zip(MARKS, v))}
            s.save()
            low = min(s.d["score"]["values"].items(), key=lambda kv: kv[1])
            mean = sum(v) / len(v)
            ok = low[1] >= LOWEST and mean >= AVERAGE
            print(json.dumps({"ok": ok, "average": round(mean, 2), "lowest": low[0], "reopen": None if ok else CURE[low[0]]}))
            return 0 if ok else 1
        if a.command == "status":
            rows = [{"pass": p, "state": s.d["passes"].get(p, {}).get("state", "to do"), "tries": s.d["passes"].get(p, {}).get("tries", 0), "weakest": s.d["passes"].get(p, {}).get("weakest", "")} for p in s.todo()]
            print(json.dumps({"scene": a.scene, "sentence": s.d["sentence"], "next": s.current() or ("score" if not s.d.get("score") else "check"), "passes": rows, "skipped": s.d["skipped"], "score": s.d.get("score")}, indent=1, ensure_ascii=False))
            return 0
        if a.command == "check":
            bad = check(s)
            print(json.dumps({"ok": not bad, "problems": bad}, indent=1, ensure_ascii=False))
            return 1 if bad else 0
        from PIL import Image, ImageDraw
        steps = [p for p in s.todo() if s.d["passes"].get(p, {}).get("after")]
        if not steps:
            raise ValueError("no pictures yet")
        rows = [("start", s.before(steps[0]))] + [(p, s.d["passes"][p]["after"]) for p in steps]
        w, h, pad = 480, 270, 26
        board = Image.new("RGB", (w * len(s.d["cameras"]), (h + pad) * len(rows)), (16, 16, 18))
        draw = ImageDraw.Draw(board)
        for y, (name, images) in enumerate(rows):
            for x, cam in enumerate(s.d["cameras"]):
                draw.text((x * w + 8, y * (h + pad) + 7), f"{name} / {cam}", fill=(235, 235, 235))
                if cam in images and (s.dir / images[cam]).is_file():
                    im = Image.open(s.dir / images[cam]).convert("RGB")
                    im.thumbnail((w, h))
                    board.paste(im, (x * w + (w - im.width) // 2, y * (h + pad) + pad))
        out = s.dir / "board.jpg"
        board.save(out, quality=88)
        print(json.dumps({"ok": True, "board": str(out)}))
        return 0
    except (ValueError, OSError, ImportError) as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
