#!/usr/bin/env python3
"""Overall size of a GLB in metres, and optionally a check against a design's `plan.overall()` (structured assets, references/structured-assets.md).

  python glb_extents.py model.glb                              one JSON line: min, max, size (glTF axes: x right, y up, z toward the viewer)
  python glb_extents.py model.glb --size 0.97 2.12 0.2 --tol 0.005   exit 1 when a side differs by more than tol (metres)
  python glb_extents.py model.glb --design-dir design/<thing> [--variant NAME] [--design-frame zup|yup] --tol 0.005
                                                               the size is the one of the design's parts() boxes (design_draw.py); master-modeller's frame
                                                               is z up (x right, y front), turned to glTF's y up

Reads only the GLB's JSON chunk: the POSITION accessors' min/max of every mesh reachable from the scenes, each put through its node's
matrix (matrix or TRS). Skinned and instanced meshes are measured at their bind pose. Standard library only.
"""
import argparse
import json
import math
import os
import struct
import sys


def read_glb(path):
    with open(path, "rb") as f:
        head = f.read(12)
        if len(head) < 12 or head[:4] != b"glTF":
            raise ValueError("not a GLB file")
        length = struct.unpack("<I", head[8:12])[0]
        data = f.read(length - 12)
    off = 0
    while off + 8 <= len(data):
        size, kind = struct.unpack("<I4s", data[off:off + 8])
        if kind == b"JSON":
            return json.loads(data[off + 8:off + 8 + size].decode("utf-8"))
        off += 8 + size + (-size % 4)
    raise ValueError("no JSON chunk")


def mat_mul(a, b):
    """4x4 column-major matrices (glTF order)."""
    return [sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4)) for c in range(4) for r in range(4)]


def node_matrix(n):
    if "matrix" in n:
        return list(n["matrix"])
    tx, ty, tz = n.get("translation", (0, 0, 0))
    x, y, z, w = n.get("rotation", (0, 0, 0, 1))
    sx, sy, sz = n.get("scale", (1, 1, 1))
    r = [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 0,
         2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 0,
         2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y), 0, 0, 0, 0, 1]
    r[0:3] = [v * sx for v in r[0:3]]
    r[4:7] = [v * sy for v in r[4:7]]
    r[8:11] = [v * sz for v in r[8:11]]
    r[12:15] = [tx, ty, tz]
    return r


def extents(gltf):
    nodes, meshes, acc = gltf.get("nodes", []), gltf.get("meshes", []), gltf.get("accessors", [])
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    ident = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]

    def walk(i, parent, seen):
        if i in seen:
            return
        n = nodes[i]
        m = mat_mul(parent, node_matrix(n))
        if "mesh" in n:
            for prim in meshes[n["mesh"]].get("primitives", []):
                a = acc[prim["attributes"]["POSITION"]]
                amin, amax = a.get("min"), a.get("max")
                if not amin or not amax:
                    raise ValueError("POSITION accessor without min/max")
                t = {5120: 127.0, 5122: 32767.0}.get(a.get("componentType"), 1.0) if a.get("normalized") else 1.0   # small integers stand for -1..1
                amin, amax = [v / t for v in amin], [v / t for v in amax]
                for cx in (amin[0], amax[0]):
                    for cy in (amin[1], amax[1]):
                        for cz in (amin[2], amax[2]):
                            p = [m[0] * cx + m[4] * cy + m[8] * cz + m[12], m[1] * cx + m[5] * cy + m[9] * cz + m[13],
                                 m[2] * cx + m[6] * cy + m[10] * cz + m[14]]
                            for k in range(3):
                                lo[k], hi[k] = min(lo[k], p[k]), max(hi[k], p[k])
        for c in n.get("children", []):
            walk(c, m, seen | {i})

    scenes = gltf.get("scenes") or [{"nodes": list(range(len(nodes)))}]
    for root in scenes[gltf.get("scene", 0)].get("nodes", []):
        walk(root, ident, frozenset())
    if lo[0] == math.inf:
        raise ValueError("no mesh in the scene")
    return lo, hi


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("glb")
    ap.add_argument("--size", nargs=3, type=float, metavar=("W", "H", "D"))
    ap.add_argument("--design-dir", help="design/<thing> folder whose plan.py has parts()")
    ap.add_argument("--variant")
    ap.add_argument("--design-frame", choices=("zup", "yup"), default="zup")
    ap.add_argument("--tol", type=float, default=0.005)
    a = ap.parse_args(argv)
    lo, hi = extents(read_glb(a.glb))
    size = [hi[i] - lo[i] for i in range(3)]
    want = a.size
    if a.design_dir:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import design_draw
        want = list(design_draw.overall_glb_frame(design_draw.get_parts(design_draw.load_plan(a.design_dir), a.variant), a.design_frame))
    out = {"min": lo, "max": hi, "size": size}
    code = 0
    if want:
        diff = [size[i] - want[i] for i in range(3)]
        out.update(expected=want, diff=diff, tol=a.tol, ok=all(abs(d) <= a.tol for d in diff))
        code = 0 if out["ok"] else 1
    print(json.dumps(out))
    return code


if __name__ == "__main__":
    sys.exit(main())
