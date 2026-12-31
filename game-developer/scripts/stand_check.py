#!/usr/bin/env python3
"""stand_check.py - would it stay up? Put the thing on a floor: is its weight over what it stands on, or does it fall over?

    python stand_check.py chair.glb [more.glb ...]                  one free-standing thing per file (things that do not touch are judged apart)
    python stand_check.py room.glb --stand frame,photo,back         the parts of one thing inside a scene; repeat for more things
    python stand_check.py lamp.glb --fixed "hangs from the ceiling"  held, hung, planted or screwed on: say why, nothing is measured
    options: [--up y|z] [--max-tip DEG] [--json]

A silhouette from the front forgives a picture frame that leans towards the viewer with its strut upside down, a chair with one leg short,
a statue off its base. This check takes the centre of mass (solid parts by volume, sheets by area), the points that touch the floor, and
tips the thing where its own weight sends it:
    stands   the weight is over the support
    settles  it tips by less than --max-tip (default 1.5 degrees) before another point touches: a leg slightly short; say so, no failure
    FALLS    it tips further; the report names the side, how far the weight is out, and the part that would touch next
Exit 0 stands or settles, 1 falls, 2 the file cannot be read or has nothing to measure. A skinned character is not judged here (its pose is).
The weight is that of one material everywhere: a hollow or weighted base needs `--fixed "weighted base"`. Needs numpy and scipy."""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contact_check  # noqa: E402

SHEET = 0.002                                                            # metres of thickness given to a part that encloses no volume


def mass(v, f):
    """(mass, centre) of one part: volume when its faces enclose one, else its area as a thin sheet."""
    t = v[f]
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    if area.sum() <= 0:
        return 0.0, v.mean(0)
    sheet = area.sum() * SHEET
    o = v.mean(0)                                                       # near the part, or the volumes of far triangles cancel badly
    vol = np.einsum("ij,ij->i", a - o, np.cross(b - o, c - o)) / 6
    total = vol.sum()
    closed = np.linalg.norm(np.cross(b - a, c - a).sum(0)) < 0.01 * 2 * area.sum()    # the faces of a closed skin cancel out
    if closed and abs(total) > 1e-12:
        centre = o + ((a + b + c - 3 * o) / 4 * vol[:, None]).sum(0) / total
        if np.all(centre >= v.min(0)) and np.all(centre <= v.max(0)):
            return max(abs(total), 1e-12), centre
    return sheet, ((a + b + c) / 3 * area[:, None]).sum(0) / area.sum()


def outline(p):
    """Corners of the convex outline of 2D points, counter-clockwise; two points for a line, one for a point."""
    p = np.unique(np.round(p, 7), axis=0)
    if len(p) < 3:
        return p

    def half(q):
        h = []
        for x in q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (x[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (x[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(x)
        return h[:-1]
    h = np.array(half(list(p)) + half(list(p[::-1])))
    return h if len(h) else p[:1]


def nearest(h, q):
    """(signed distance, closest point of the outline): below zero when q is inside."""
    if len(h) == 1:
        return float(np.linalg.norm(q - h[0])), h[0]
    a, b = h, np.roll(h, -1, 0)
    e = b - a
    t = np.clip(((q - a) * e).sum(1) / np.maximum((e * e).sum(1), 1e-30), 0, 1)
    c = a + e * t[:, None]
    d = np.linalg.norm(q - c, axis=1)
    k = int(d.argmin())
    inside = len(h) > 2 and bool(np.all(e[:, 0] * (q - a)[:, 1] - e[:, 1] * (q - a)[:, 0] >= 0))
    return (-1 if inside else 1) * float(d[k]), c[k]


def apart(parts):
    """Things that are clearly separate in the file: groups of parts whose boxes do not meet."""
    names = list(parts)
    lo, hi = (np.array([getattr(parts[n][0], k)(0) for n in names]) for k in ("min", "max"))
    tol = max(0.001, 0.002 * float(np.linalg.norm(hi.max(0) - lo.min(0))))
    group = list(range(len(names)))
    for i in range(len(names)):
        meets = np.all((lo[i] <= hi + tol) & (hi[i] + tol >= lo), 1)
        for g in {group[k] for k in np.flatnonzero(meets)}:
            group = [group[i] if x == g else x for x in group]
    return [[n for n, x in zip(names, group) if x == g] for g in dict.fromkeys(group)]


def side(d, up):
    names = (("+X", "-X"), ("+Z", "-Z")) if up == 1 else (("+X", "-X"), ("+Y", "-Y"))
    k = int(abs(d[1]) > abs(d[0]))
    return names[k][int(d[k] < 0)]


def stand(parts, up=1, max_tip=1.5):
    """parts {name: (V, F)} in metres -> what happens when they are put on a floor as one rigid thing."""
    flat = [k for k in range(3) if k != up]
    m, c = zip(*(mass(v, f) for v, f in parts.values()))
    m = np.array(m)
    if m.sum() <= 0:
        raise ValueError("no part with a surface")
    centre = (np.array(c) * m[:, None]).sum(0) / m.sum()
    v = np.vstack([v[np.unique(f)] for v, f in parts.values()])
    owner = np.repeat(np.arange(len(parts)), [len(np.unique(f)) for _, f in parts.values()])
    floor = v[:, up].min()
    size = float(np.linalg.norm(v.max(0) - v.min(0)))
    tol = min(0.0015, 0.004 * size)
    low = v[:, up] <= floor + tol
    h = outline(v[low][:, flat])
    q = centre[flat]
    out, edge = nearest(h, q)
    height = float(centre[up] - floor)
    names = list(parts)
    r = {"parts": len(parts), "height_m": round(float(v[:, up].max() - floor), 4), "touches": sorted({names[k] for k in owner[low]}),
         "support_m": [round(float(x), 4) for x in (h.max(0) - h.min(0))], "weight_height_m": round(height, 4)}
    if out <= max(1e-4, 0.002 * size):
        r.update(state="stands", tips_after_deg=round(math.degrees(math.atan2(max(-out, 0), max(height, 1e-6))), 1))
        return r
    d = (q - edge) / np.linalg.norm(q - edge)
    beyond = (v[:, flat] - edge) @ d
    ahead = beyond > max(tol, 0.004 * size)
    angle = np.degrees(np.arctan2(v[ahead][:, up] - floor, beyond[ahead])) if ahead.any() else np.array([90.0])
    k = int(angle.argmin())
    tip = float(angle[k])
    nxt = names[owner[np.flatnonzero(ahead)[k]]] if ahead.any() else None
    r.update(state="settles" if tip <= max_tip else "falls", towards=side(d, up), weight_out_m=round(out, 4), tips_deg=round(tip, 1), next_to_touch=nxt)
    return r


def judge(parts, up=1, max_tip=1.5):
    r = stand(parts, up, max_tip)
    if r["state"] == "falls" and up == 1 and stand(parts, 2, max_tip)["state"] != "falls":
        r["lying"] = True
    return r


def line(name, r):
    if r["state"] == "stands":
        return "stands   %s: on %s, tips only if pushed past %.0f degrees" % (name, "+".join(r["touches"][:4]), r["tips_after_deg"])
    said = "%s: the weight is %.1f cm out of the support towards %s" % (name, r["weight_out_m"] * 100, r["towards"])
    if r["state"] == "settles":
        return "settles  %s; it tips %.1f degrees and rests on %s: bring that part down" % (said, r["tips_deg"], r["next_to_touch"])
    if r.get("lying"):
        return "FALLS    %s, but it stands with Z up: the file was exported lying on its side. Export it with Y up." % said
    return ("FALLS    %s; it tips %.0f degrees before %s touches. Lean it the other way, or put the foot under that side: a strut is hinged at the "
            "top and opens at the bottom, behind what leans on it." % (said, r["tips_deg"], r["next_to_touch"]))


def judge_file(path, groups=(), up=1, max_tip=1.5):
    """One row per free-standing thing of a .glb; a skinned character is left to the pose checks."""
    parts = contact_check.load_parts(path)
    if contact_check._read_glb(path)[0].get("skins") and not groups:
        return [{"name": Path(path).name, "state": "skipped", "why": "skinned: judge its pose instead"}]
    parts = {n: p for n, p in parts.items() if len(p[1])}
    if not parts:
        raise ValueError("no part with triangles")
    things, rows = groups or apart(parts), []
    for g in things:
        lost = [n for n in g if n not in parts]
        if lost:
            raise ValueError("no part called %s; the file has %s" % (", ".join(lost), ", ".join(sorted(parts)[:40])))
        name = "+".join(g[:4]) + ("+%d more" % (len(g) - 4) if len(g) > 4 else "") if groups or len(things) > 1 else Path(path).name
        rows.append({"name": name, **judge({n: parts[n] for n in g}, up, max_tip)})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("glb", nargs="+")
    ap.add_argument("--stand", action="append", default=[], metavar="PART,PART")
    ap.add_argument("--fixed", metavar="WHY")
    ap.add_argument("--up", choices=("y", "z"), default="y")
    ap.add_argument("--max-tip", type=float, default=1.5)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.fixed is not None:
        if len(a.fixed.split()) < 2:
            print("--fixed needs the reason in words, for example --fixed \"hangs from the ceiling\"")
            return 2
        print(json.dumps({"ok": True, "fixed": a.fixed}) if a.json else "fixed: %s; not measured" % a.fixed)
        return 0
    rows, bad = [], 0
    for path in a.glb:
        try:
            rows += judge_file(path, [x.split(",") for x in a.stand], 2 if a.up == "z" else 1, a.max_tip)
        except (OSError, ValueError, KeyError, IndexError, contact_check.struct.error) as e:
            rows.append({"name": path, "state": "unread", "why": str(e)})
            bad = 2
    falls = sum(r["state"] == "falls" for r in rows)
    code = bad or int(falls > 0)
    if a.json:
        print(json.dumps({"ok": code == 0, "things": rows}))
        return code
    for r in rows:
        print("%s %s: %s" % (r["state"], r["name"], r["why"]) if "why" in r else line(r["name"], r))
    print("ok" if code == 0 else "FAIL: %d of %d would fall%s" % (falls, len(rows), "; some could not be read" if bad else ""))
    return code


if __name__ == "__main__":
    sys.exit(main())
