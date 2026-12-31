#!/usr/bin/env python3
"""contact_check.py - no floating parts: every part of a GLB must touch the rest of the model (any backend).

    python contact_check.py model.glb [--tol M] [--allow name,name] [--json]

A silhouette cannot see a steering wheel 4 cm off its column, a wheel off its axle or a lamp in front of the grille: this
gate can. It builds a contact graph (two parts touch when their surfaces come within --tol, default 0.2 % of the model's
diagonal, at least 1 mm; a part with a vertex inside another closed part touches it), then reports every group that is not joined to
the main one, with the nearest part and the gap. Exit 1 when a part floats; --allow lists parts that may float on
purpose (a hovering pickup, a detached effect); exit 2 when the file cannot be read. World transforms of the whole node tree are applied.
When nothing floats it adds one line if the thing would fall over on a floor (stand_check.py): right for what is held, hung or planted, a
mistake for what stands. That line never changes the exit code.
Needs numpy and scipy."""
import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np
try:
    from scipy.spatial import cKDTree
except ImportError:
    raise SystemExit("contact_check.py needs scipy: python -m pip install numpy scipy Pillow") from None

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _read_glb(path):
    with open(path, "rb") as f:
        b = f.read()
    if len(b) < 20 or b[:4] != b"glTF":
        raise ValueError("not a GLB")
    if struct.unpack("<I", b[8:12])[0] != len(b):
        raise ValueError("truncated GLB: the header says %d bytes, the file has %d; export it again" % (struct.unpack("<I", b[8:12])[0], len(b)))
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    off = 20 + n
    binc = b""
    if off + 8 <= len(b):
        ln = struct.unpack("<I", b[off:off + 4])[0]
        binc = b[off + 8:off + 8 + ln]
    return j, binc


def _accessor(j, binc, i):
    a = j["accessors"][i]
    bv = j["bufferViews"][a["bufferView"]]
    dt = np.dtype(CT[a["componentType"]])
    nc = NC[a["type"]]
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride", 0) or dt.itemsize * nc
    raw = np.frombuffer(binc, np.uint8, count=stride * (a["count"] - 1) + dt.itemsize * nc, offset=start)
    rows = np.lib.stride_tricks.as_strided(raw, (a["count"], dt.itemsize * nc), (stride, 1))
    rows = np.ascontiguousarray(rows).view(dt).reshape(a["count"], nc)
    if a.get("normalized") and dt.kind in "iu":                          # KHR_mesh_quantization
        rows = np.maximum(rows / float(np.iinfo(dt).max), -1.0)
    return rows


def _local(nd):
    if "matrix" in nd:
        return np.array(nd["matrix"], float).reshape(4, 4).T
    t = nd.get("translation", [0, 0, 0])
    x, y, z, w = nd.get("rotation", [0, 0, 0, 1])
    s = nd.get("scale", [1, 1, 1])
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m = np.eye(4)
    m[:3, :3] = r * np.array(s, float)
    m[:3, 3] = t
    return m


def load_parts(path):
    """{name: (V world (n,3), F (m,3))}, one entry per mesh node (primitives merged)."""
    j, binc = _read_glb(path)
    parts = {}
    roots = j["scenes"][j.get("scene", 0)]["nodes"] if j.get("scenes") else range(len(j.get("nodes", [])))

    def walk(i, parent):
        nd = j["nodes"][i]
        m = parent @ _local(nd)
        if "mesh" in nd:
            vs, fs, base = [], [], 0
            for p in j["meshes"][nd["mesh"]]["primitives"]:
                if p.get("mode", 4) != 4 or "POSITION" not in p["attributes"]:
                    continue
                v = _accessor(j, binc, p["attributes"]["POSITION"]).astype(float)
                f = (_accessor(j, binc, p["indices"]).reshape(-1, 3).astype(np.int64) if "indices" in p
                     else np.arange(len(v)).reshape(-1, 3))
                vs.append(v @ m[:3, :3].T + m[:3, 3])
                fs.append(f + base)
                base += len(v)
            if vs:
                name = nd.get("name") or "node%d" % i
                while name in parts:
                    name += "_"
                parts[name] = (np.vstack(vs), np.vstack(fs))
        for c in nd.get("children", []):
            walk(c, m)

    for r in roots:
        walk(r, np.eye(4))
    return parts


def _point_tri(p, a, b, c):
    """Distance from each point p (k,3) to each triangle (t,3) -> (k,t). Ericson's closest point, vectorised."""
    p = p[:, None, :]
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
    bp = p - b
    d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1)
    cp = p - c
    d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
    v, w = vb / den, vc / den
    q = a + ab * v[..., None] + ac * w[..., None]                       # inside the face
    with np.errstate(divide="ignore", invalid="ignore"):
        tab = np.clip(np.nan_to_num(d1 / (d1 - d3)), 0, 1)
        tac = np.clip(np.nan_to_num(d2 / (d2 - d6)), 0, 1)
        tbc = np.clip(np.nan_to_num((d4 - d3) / ((d4 - d3) + (d5 - d6))), 0, 1)
    e_ab = a + ab * tab[..., None]
    e_ac = a + ac * tac[..., None]
    e_bc = b + (c - b) * tbc[..., None]
    q = np.where(((vc <= 0) & (d1 >= 0) & (d3 <= 0))[..., None], e_ab, q)
    q = np.where(((vb <= 0) & (d2 >= 0) & (d6 <= 0))[..., None], e_ac, q)
    q = np.where(((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0))[..., None], e_bc, q)
    q = np.where(((d1 <= 0) & (d2 <= 0))[..., None], a + 0 * q, q)
    q = np.where(((d3 >= 0) & (d4 <= d3))[..., None], b + 0 * q, q)
    q = np.where(((d6 >= 0) & (d5 <= d6))[..., None], c + 0 * q, q)
    return np.linalg.norm(p - q, axis=-1)


class Part:
    def __init__(self, name, v, f):
        self.name, self.v, self.f = name, v, f
        self.tri = v[f]                                                  # (m,3,3)
        self.lo, self.hi = v.min(0), v.max(0)
        self.tlo, self.thi = self.tri.min(1), self.tri.max(1)
        self.area = 0.5 * np.linalg.norm(np.cross(self.tri[:, 1] - self.tri[:, 0], self.tri[:, 2] - self.tri[:, 0]), axis=1)
        self.used, self._tree = np.unique(v[np.unique(f)], axis=0), None

    def tree(self):
        self._tree = self._tree or cKDTree(self.used)
        return self._tree

    def in_box(self, lo, hi):
        return np.all(self.thi >= lo, 1) & np.all(self.tlo <= hi, 1)

    def samples(self, sel, spacing, cap=20000, rng=np.random.default_rng(7)):
        tri, area = self.tri[sel], self.area[sel]
        if not len(tri):
            return np.zeros((0, 3))
        n = int(min(cap, max(len(tri), area.sum() / (spacing * spacing))))
        k = rng.choice(len(tri), n, p=area / area.sum()) if area.sum() > 0 else rng.integers(0, len(tri), n)
        r1, r2 = rng.random(n), rng.random(n)
        flip = r1 + r2 > 1
        r1[flip], r2[flip] = 1 - r1[flip], 1 - r2[flip]
        t = tri[k]
        pts = t[:, 0] + (t[:, 1] - t[:, 0]) * r1[:, None] + (t[:, 2] - t[:, 0]) * r2[:, None]
        return np.vstack([pts, tri.reshape(-1, 3)])


def _corners_meet(a, b, tol):
    """The quick yes: a corner of one part within tol of a corner of the other."""
    a, b = (a, b) if len(a.used) <= len(b.used) else (b, a)
    near = a.used[np.all((a.used >= b.lo - tol) & (a.used <= b.hi + tol), 1)]
    return len(near) > 0 and bool(np.isfinite(b.tree().query(near, k=1, distance_upper_bound=tol)[0]).any())


def _box_gap(a, b):
    return float(np.linalg.norm(np.maximum(0, np.maximum(a.lo - b.hi, b.lo - a.hi))))


def _inside(pts, tri):
    """Majority of three rays: is each point inside the closed mesh `tri`? (Moller-Trumbore, odd hit count.)"""
    if not len(pts) or not len(tri):
        return np.zeros(len(pts), bool)
    a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    votes = np.zeros(len(pts), int)
    for d in (np.array([1.0, 0.13, 0.07]), np.array([-0.11, 1.0, 0.05]), np.array([0.09, -0.06, 1.0])):
        d = d / np.linalg.norm(d)
        h = np.cross(d, e2)
        det = (e1 * h).sum(-1)
        ok = np.abs(det) > 1e-14
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        sv = pts[:, None, :] - a[None]
        u = (sv * h[None]).sum(-1) * inv
        q = np.cross(sv, e1[None])
        v = (q * d).sum(-1) * inv
        t = (q * e2[None]).sum(-1) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9)
        votes += hit.sum(1) % 2
    return votes >= 2


def pair_gap(a, b, tol, spacing):
    """Smallest surface distance between parts a and b when it can be below tol (else a value above tol); a part with a
    vertex inside the other closed part touches it (gap 0)."""
    if _box_gap(a, b) > tol:
        return _box_gap(a, b)
    lo, hi = np.maximum(a.lo, b.lo) - tol, np.minimum(a.hi, b.hi) + tol
    sa, sb = a.in_box(lo, hi), b.in_box(lo, hi)
    best = np.inf
    if sa.any() and sb.any():
        for x, y, sx, sy in ((a, b, sa, sb), (b, a, sb, sa)):
            px = x.samples(sx, spacing)
            py = y.samples(sy, spacing)
            d, _ = cKDTree(py).query(px, k=1)
            near = px[np.argsort(d)[:48]]
            ty = y.tri[sy]
            if len(ty) > 6000:                                            # keep only triangles near the candidates
                c = ty.mean(1)
                _, idx = cKDTree(c).query(near, k=min(64, len(c)))
                ty = ty[np.unique(idx)]
            best = min(best, float(_point_tri(near, ty[:, 0], ty[:, 1], ty[:, 2]).min()))
            if best <= tol:
                return best
    for x, y in ((a, b), (b, a)):                                         # embedded: a vertex inside the other part
        inbox = np.all((x.v >= y.lo) & (x.v <= y.hi), 1)
        cand = x.v[inbox][:: max(1, int(inbox.sum()) // 12)][:12]
        if len(cand) and len(y.tri) <= 20000 and _inside(cand, y.tri).any():
            return 0.0
    return best if np.isfinite(best) else 2 * tol


def check(parts, tol=None, allow=()):
    ps = [Part(n, v, f) for n, (v, f) in parts.items() if len(f)]
    lo = np.min([p.lo for p in ps], 0)
    hi = np.max([p.hi for p in ps], 0)
    diag = float(np.linalg.norm(hi - lo))
    tol = tol if tol is not None else max(0.001, 0.002 * diag)
    spacing = tol * 0.7
    n = len(ps)
    # Only the groups matter, so a pair that is already joined through others is never measured: on a house of a hundred parts that is almost
    # every pair. Corners that meet are looked for first, surfaces only where that does not settle it.
    root = list(range(n))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i

    pairs = [(i, k) for i in range(n) for k in range(i + 1, n) if _box_gap(ps[i], ps[k]) <= tol]
    for touch in (lambda x, y: _corners_meet(x, y, tol), lambda x, y: pair_gap(x, y, tol, spacing) <= tol):
        for i, k in pairs:
            if find(i) != find(k) and touch(ps[i], ps[k]):
                root[find(k)] = find(i)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    groups = list(groups.values())
    main = max(range(len(groups)), key=lambda g: sum(ps[i].area.sum() for i in groups[g]))
    floating = []
    for gi, g in enumerate(groups):
        if gi == main:
            continue
        names = [ps[i].name for i in g]
        if all(nm in allow for nm in names):
            continue
        best = (np.inf, None, None)
        for bg, i, k in sorted((_box_gap(ps[i], ps[k]), i, k) for i in g for k in groups[main]):
            if bg >= best[0]:
                break
            gp = pair_gap(ps[i], ps[k], max(bg, tol) * 4 + tol, max(spacing, bg * 0.5))
            if gp < best[0]:
                best = (gp, ps[i].name, ps[k].name)
        floating.append({"parts": sorted(names), "nearest": best[2], "from": best[1], "gap_m": round(float(best[0]), 4)})
    floating.sort(key=lambda f: -f["gap_m"])
    return {"parts": n, "groups": len(groups), "tol_m": round(tol, 4), "main_group": len(groups[main]),
            "floating": floating}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("glb")
    ap.add_argument("--tol", type=float)
    ap.add_argument("--allow", default="")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        parts = load_parts(a.glb)
        if not parts:
            raise ValueError("no part with triangles in the file")
    except (OSError, ValueError, KeyError, IndexError, struct.error) as e:
        said = "%s: cannot be checked: %s" % (a.glb, e)
        print(json.dumps({"ok": False, "error": said}) if a.json else said)
        return 2
    r = check(parts, a.tol, tuple(x for x in a.allow.split(",") if x))
    if not r["floating"] and not _read_glb(a.glb)[0].get("skins"):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import stand_check
        s = stand_check.judge({n: p for n, p in parts.items() if len(p[1])})
        if s["state"] == "falls":
            r["stand"] = stand_check.line(Path(a.glb).name, s)
    if a.json:
        print(json.dumps(r))
    else:
        print("contacts: %d parts, %d groups, tol %.1f mm, main group %d parts"
              % (r["parts"], r["groups"], r["tol_m"] * 1000, r["main_group"]))
        for f in r["floating"]:
            print("FLOATING %s: nearest %s (from %s), gap %.1f mm"
                  % ("+".join(f["parts"]), f["nearest"], f["from"], f["gap_m"] * 1000))
        if "stand" in r:
            print("note, unless it is held, hung or planted: " + " ".join(r["stand"].split()))
        print("ok" if not r["floating"] else "FAIL: %d floating group(s)" % len(r["floating"]))
    return 1 if r["floating"] else 0


if __name__ == "__main__":
    sys.exit(main())
