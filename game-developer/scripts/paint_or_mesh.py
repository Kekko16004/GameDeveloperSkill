"""Find paint that was modelled: a zebra crossing of white boxes, a crack, a stain, a number in 3D. It belongs in a decal or in the material.

    python -IB scripts/paint_or_mesh.py scene.glb [more.glb | FOLDER] [--allow "Kerb_line=a raised kerb, 4 cm"]
    python -IB scripts/paint_or_mesh.py --unity PROJECT/Assets
    python -IB scripts/paint_or_mesh.py --depth 0.003 --distance 2          what a relief of 3 mm is worth, seen from 2 m

PAINT = its name says that it has no thickness in life, and it has one here. LOOK = a sheet that lies on something: an object, or paint?
Exit 0 = nothing painted in mesh, 1 = named. Standard library only. The same file is shipped in game-developer and in master-modeller."""
import argparse
import fnmatch
import json
import math
from pathlib import Path
import re
import struct
import sys

B = "(?<![a-z])"
# no thickness in life, whatever the size
PAINT = re.compile(rf"crosswalk|zebra|pedestrian_?cross|(?:road|lane|park\w*|floor|street|traffic|court)_?(?:line|mark|stripe|arrow)|{B}stripe|marking|graffiti|{B}stain(?!l)|{B}crack(?!er)"
                   rf"|puddle|footprint|{B}drips?(?![a-z])|scorch|bullet_?hole|blood|splat|{B}moss_?patch|strisc|segnaletica|{B}macchi(?:a|e)(?![a-z])|{B}crep[ae]|{B}scritt[ae]|pozza|impront"
                   rf"|{B}colatur|{B}muffa|decal", re.I)
# paint when it is thin, an object of its own when it is raised
PRINT = re.compile(rf"{B}logo|{B}text(?!ur)|{B}letter|{B}number|{B}numero|poster|sticker|{B}label|{B}arrow|adesiv|manifest|{B}freccia|{B}scratch|graffi(?!t)|{B}dirt|sporco|{B}rust_", re.I)

THING = re.compile(r"glass|vetr[oi]|pane(?![a-z])|nail|chiod|rivet|paper|carta|card|book|page|libro|pagin|rug|carpet|tappet|leaf|leaves|fogli|coin|plate|tile|blade|lama", re.I)


def pixels(depth, distance, height=1080, fov=60):
    """How many pixels a step of this depth covers when it is seen from the side at this distance."""
    return depth / distance * height / (2 * math.tan(math.radians(fov) / 2))


def verdict(name, size):
    """'paint', 'look' or None for a part of this name and these three sizes in metres."""
    thin, middle, long = sorted(size)
    if thin <= 1e-5 or middle < 0.03 or thin > 0.2 * middle:
        return None                                                               # a plane already, too small to matter, or a body
    if PAINT.search(name) and thin <= 0.06 or PRINT.search(name) and thin <= 0.002:
        return "paint"
    return "look" if thin <= 0.012 and not THING.search(name) else None


def times(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def matrix(node):
    if "matrix" in node:
        return [[node["matrix"][c * 4 + r] for c in range(4)] for r in range(4)]
    (x, y, z, w), s, t = node.get("rotation", (0, 0, 0, 1)), node.get("scale", (1, 1, 1)), node.get("translation", (0, 0, 0))
    turn = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[turn[r][c] * s[c] for c in range(3)] + [t[r]] for r in range(3)] + [[0, 0, 0, 1]]


def parts(path):
    """[(name, own sizes, low corner, high corner, triangles)] in metres, from the bounds the file states."""
    data = Path(path).read_bytes()
    if data[:4] != b"glTF":
        raise SystemExit(f"{path}: not a .glb file")
    doc = json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]])
    nodes, acc, out = doc.get("nodes", []), doc.get("accessors", []), []
    children = {c for n in nodes for c in n.get("children", [])}
    todo = [(i, [[float(r == c) for c in range(4)] for r in range(4)]) for i in range(len(nodes)) if i not in children]
    while todo:
        i, above = todo.pop()
        here = times(above, matrix(nodes[i]))
        todo += [(c, here) for c in nodes[i].get("children", [])]
        if "mesh" not in nodes[i] or "skin" in nodes[i]:
            continue
        prims = doc["meshes"][nodes[i]["mesh"]]["primitives"]
        box = [acc[p["attributes"]["POSITION"]] for p in prims if p["attributes"]["POSITION"] < len(acc)]
        if not box or not all("min" in b and "max" in b for b in box):
            continue
        top = [{5120: 127.0, 5122: 32767.0}.get(b.get("componentType"), 1.0) if b.get("normalized") else 1.0 for b in box]   # small integers stand for -1..1
        lo, hi = [min(b["min"][k] / t for b, t in zip(box, top)) for k in range(3)], [max(b["max"][k] / t for b, t in zip(box, top)) for k in range(3)]
        size = [(hi[k] - lo[k]) * math.sqrt(sum(here[r][k] ** 2 for r in range(3))) for k in range(3)]
        corners = [[sum(here[r][k] * c[k] for k in range(3)) + here[r][3] for r in range(3)] for c in ([(hi if q >> k & 1 else lo)[k] for k in range(3)] for q in range(8))]
        faces = sum(acc[p["indices"]]["count"] if "indices" in p else acc[p["attributes"]["POSITION"]]["count"] for p in prims) // 3
        out.append((nodes[i].get("name", f"node{i}"), size, [min(c[k] for c in corners) for k in range(3)], [max(c[k] for c in corners) for k in range(3)], faces))
    return out


def lies(part, others):
    """The larger part whose surface this sheet lies on or is sunk in, or None."""
    _, _, lo, hi, _ = part
    axis = min(range(3), key=lambda k: hi[k] - lo[k])
    flat = [k for k in range(3) if k != axis]
    for name, _, low, high, _ in others:
        shared = [min(hi[k], high[k]) - max(lo[k], low[k]) for k in flat]
        if part[0] == name or min(shared) <= 0 or any((high[k] - low[k]) < (hi[k] - lo[k]) * 0.99 for k in flat):
            continue
        over = shared[0] * shared[1] / max((hi[flat[0]] - lo[flat[0]]) * (hi[flat[1]] - lo[flat[1]]), 1e-9)
        touch = min(abs(lo[axis] - high[axis]), abs(hi[axis] - low[axis])) < 0.006 or low[axis] < hi[axis] and lo[axis] < high[axis]
        if over > 0.6 and touch and high[axis] - low[axis] > hi[axis] - lo[axis]:
            return name
    return None


def judge(path):
    rows, all_parts = [], parts(path)
    for part in all_parts:
        say = verdict(part[0], part[1])
        on = lies(part, all_parts) if say == "look" else None
        if say == "paint" or on:
            rows.append((part[0], say, min(part[1]), part[4], on))
    return rows


def judge_unity(root):
    """The cubes of the scenes and prefabs that were squashed into a stripe. Unity itself is not needed."""
    rows = []
    for file in sorted(p for p in Path(root).rglob("*") if p.suffix in (".unity", ".prefab")):
        names, owner, scale, father, cubes = {}, {}, {}, {}, set()
        for kind, key, body in re.findall(r"^--- !u!(\d+) &(-?\d+)[^\n]*\n(.*?)(?=^--- !u!|\Z)", file.read_text("utf-8", "replace"), re.M | re.S):
            of = re.search(r"m_GameObject: \{fileID: (-?\d+)", body)
            if kind == "1" and (n := re.search(r"^  m_Name: (.*)$", body, re.M)):
                names[key] = n.group(1).strip()
            elif kind == "4" and of and (s := re.search(r"m_LocalScale: \{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}", body)):
                owner[of.group(1)], scale[key] = key, [abs(float(v)) for v in s.groups()]
                father[key] = (re.search(r"m_Father: \{fileID: (-?\d+)", body) or [None, "0"])[1]
            elif kind == "33" and of and re.search(r"m_Mesh: \{fileID: 10202, guid: 0000000000000000e0", body):
                cubes.add(of.group(1))
        for thing in sorted(cubes & set(names) & set(owner)):
            size, at = [1.0, 1.0, 1.0], owner[thing]
            while at in scale:
                size, at = [a * b for a, b in zip(size, scale[at])], father[at]
            say = verdict(names[thing], size)
            if say:
                rows.append((f"{file.name}/{names[thing]}", say, min(size), 12, None))
    return rows


FIX = "Paint has no thickness: a decal (colour, roughness, a faint normal) or a layer of the material under it; joints and cobbles are parallax; a mesh is for what changes the outline."


def main(argv=None):
    opt = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opt.add_argument("files", nargs="*", help=".glb files or folders of them")
    opt.add_argument("--unity", metavar="ASSETS")
    opt.add_argument("--allow", action="append", default=[], metavar="NAME=why", help="a raised thing after all, in words")
    opt.add_argument("--depth", type=float, help="metres of relief")
    opt.add_argument("--distance", type=float, help="metres from the nearest camera of the player")
    arg = opt.parse_args(argv)
    if arg.depth is not None and arg.distance:
        n = pixels(arg.depth, arg.distance)
        how = "colour and roughness: decal or material" if n < 0.5 else "normal map" if n < 3 else "parallax on a wide flat surface, geometry where it makes the outline"
        print(f"{n:.1f} pixels at 1080p: {how}")
        return 0
    allowed = [row.partition("=") for row in arg.allow]
    if any(len(why.split()) < 2 for _, _, why in allowed):
        opt.error("--allow NAME=why, in words")
    if not arg.files and not arg.unity:
        opt.error("give .glb files, a folder, --unity ASSETS, or --depth and --distance")
    rows = judge_unity(arg.unity) if arg.unity else []
    for file in arg.files + ([arg.unity] if arg.unity else []):
        for glb in sorted(Path(file).rglob("*.glb")) if Path(file).is_dir() else [Path(file)]:
            rows += judge(glb)
    rows = [r for r in rows if not any(fnmatch.fnmatchcase(n, p.strip()) for n in (r[0], r[0].rpartition("/")[2]) for p, _, _ in allowed)]
    for name, say, thin, faces, on in rows:
        print(f"PAINT {name}: {thin * 1000:.0f} mm thick, {faces} triangles" if say == "paint"
              else f"LOOK {name}: a sheet of {thin * 1000:.1f} mm{f' on {on}' if on else ''}: an object that can be lifted, or paint?")
    bad = sum(r[1] == "paint" for r in rows)
    print(f"REFUSED: {bad} parts are paint made of mesh. {FIX}" if bad else "OK: no paint made of mesh")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
