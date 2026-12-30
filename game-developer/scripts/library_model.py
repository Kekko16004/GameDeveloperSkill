#!/usr/bin/env python3
"""A downloaded GLB made ready for the game: right size, base on the ground at the origin, no lights or cameras, skeleton and clips kept.

  python library_model.py IN.glb --out OUT.glb --height 1.2 --source polypizza --url URL --licence CC0 [--tris 5000]
      --height H   real height in metres       --size S   or the largest side
      --tris N     reduce a static model with NucleonModeller (NMODELLER_BIN or `nmodeller` on PATH)

One JSON line: size, triangles, clips and the row for ASSET-LEDGER.md. The meshes are not touched: a new root node carries scale and
position, so textures, weights and animations stay exactly those of the author. Standard library only (except --tris).
"""
import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_extents import extents

REFUSED = ("KHR_draco_mesh_compression", "EXT_meshopt_compression", "KHR_texture_basisu", "EXT_texture_webp")
LICENCES = ("CC0", "CC-BY")


def chunks(path):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError("%s is not a GLB (a page saved instead of the file?)" % os.path.basename(path))
    out, off = {}, 12
    while off + 8 <= len(data):
        size, kind = struct.unpack("<I4s", data[off:off + 8])
        out.setdefault(kind, data[off + 8:off + 8 + size])
        off += 8 + size
    return json.loads(out[b"JSON"].decode("utf-8")), out.get(b"BIN\0", b"")


def write(path, gltf, blob):
    text = json.dumps(gltf, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    text += b" " * (-len(text) % 4)
    blob += b"\0" * (-len(blob) % 4)
    body = struct.pack("<I4s", len(text), b"JSON") + text + (struct.pack("<I4s", len(blob), b"BIN\0") + blob if blob else b"")
    with open(path, "wb") as f:
        f.write(b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body)


def triangles(gltf):
    total = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) == 4:
                total += gltf["accessors"][prim.get("indices", prim["attributes"]["POSITION"])]["count"] // 3
    return total


def clean(gltf, height=None, size=None):
    """Normalise in place; returns the real size [x, y, z] in metres."""
    refused = sorted(set(gltf.get("extensionsRequired", [])) & set(REFUSED))
    if refused:
        raise ValueError("compressed in a way engines refuse (%s): download the plain GLB" % ", ".join(refused))
    if any("uri" in x and not x["uri"].startswith("data:") for k in ("buffers", "images") for x in gltf.get(k, [])):
        raise ValueError("the file points to other files: take the self-contained GLB")
    for node in gltf.get("nodes", []):
        node.pop("camera", None)
        ext = node.get("extensions", {})
        ext.pop("KHR_lights_punctual", None)
        if not ext:
            node.pop("extensions", None)
    gltf.pop("cameras", None)
    gltf.get("extensions", {}).pop("KHR_lights_punctual", None)
    if not gltf.get("extensions"):
        gltf.pop("extensions", None)
    for key in ("extensionsUsed", "extensionsRequired"):
        left = [e for e in gltf.get(key, []) if e != "KHR_lights_punctual"]
        gltf.pop(key, None)
        if left:
            gltf[key] = left
    lo, hi = extents(gltf)
    now = [hi[i] - lo[i] for i in range(3)]
    want, have = (height, now[1]) if height else (size, max(now))
    if have <= 0:
        raise ValueError("flat model: give --size instead of --height")
    k = want / have
    scene = gltf["scenes"][gltf.get("scene", 0)]
    centre = ((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2)
    gltf["nodes"].append({"name": "Root", "children": list(scene["nodes"]), "scale": [k] * 3, "translation": [-c * k for c in centre]})
    scene["nodes"] = [len(gltf["nodes"]) - 1]
    return [v * k for v in now]


def reduce(src, dst, tris):
    exe = os.environ.get("NMODELLER_BIN") or shutil.which("nmodeller")
    if not exe:
        raise ValueError("--tris needs NucleonModeller (NMODELLER_BIN or nmodeller on PATH)")
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(src, os.path.join(tmp, "in.glb"))
        with open(os.path.join(tmp, "job.forma"), "w", encoding="utf-8") as f:
            f.write('mode(surface)\nmodel = load("in.glb") | decimate(tris=%d, keep_uv=true)\n' % tris)
        run = subprocess.run([exe, "eval", "--scene", "--allow-import-dir", tmp, "job.forma", "--out", "out.glb"], cwd=tmp,
                             capture_output=True, text=True, timeout=300)
        made = os.path.join(tmp, "out.glb")
        if run.returncode or not os.path.isfile(made):
            raise ValueError("reduction failed: %s" % ((run.stderr or run.stdout).strip().splitlines() or ["no message"])[-1][:300])
        shutil.copy(made, dst)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("glb")
    ap.add_argument("--out", required=True)
    ap.add_argument("--height", type=float)
    ap.add_argument("--size", type=float)
    ap.add_argument("--tris", type=int)
    ap.add_argument("--source", required=True)
    ap.add_argument("--url", required=True)
    ap.add_argument("--licence", required=True, choices=LICENCES)
    ap.add_argument("--author", default="")
    a = ap.parse_args(argv)
    try:
        if not (a.height or a.size) or (a.height or a.size) <= 0:
            raise ValueError("give the real size: --height or --size in metres")
        if a.licence == "CC-BY" and not a.author:
            raise ValueError("CC-BY needs --author for the credits")
        gltf, blob = chunks(a.glb)
        if not triangles(gltf):
            raise ValueError("no triangles in the file")
        source = a.glb
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        if a.tris and triangles(gltf) > a.tris:
            if gltf.get("skins") or gltf.get("animations"):
                raise ValueError("this model has a skeleton or clips: reducing it would lose them. Pick a lighter one")
            source = a.out
            reduce(a.glb, a.out, a.tris)
            gltf, blob = chunks(source)
        size = clean(gltf, a.height, a.size)
        write(a.out, gltf, blob)
        tris, name = triangles(gltf), os.path.splitext(os.path.basename(a.out))[0]
        note = "%d tris%s" % (tris, ", credit: %s" % a.author if a.author else "")
        row = "| %s | prop | %s %s | %s | %s | %.2f x %.2f x %.2f m | box | %s |" % (name, a.source, a.url, a.licence, a.out, *size, note)
        out = {"ok": True, "size_m": [round(v, 4) for v in size], "triangles": tris, "bytes": os.path.getsize(a.out),
               "clips": [c.get("name", "") for c in gltf.get("animations", [])], "skins": len(gltf.get("skins", [])), "ledger": row}
    except (OSError, ValueError, KeyError, IndexError, subprocess.TimeoutExpired) as exc:
        out = {"ok": False, "error": str(exc)}
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
