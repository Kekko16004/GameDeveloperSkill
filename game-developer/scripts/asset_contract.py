#!/usr/bin/env python3
"""One asset, three small files, one owner each: what the game asks, what the modeller delivers, what the engine shows.

  .gds/contract/ASSET.request.json    game-developer  what is wanted: approved decisions, use, cameras, sizes, budget, defects to fix
  .mm/contract/ASSET.delivery.json    master-modeller what was made: source, export, parts, skeleton, clips, materials, costs, evidence
  .gds/contract/ASSET.receipt.json    game-developer  what the engine really imported and drew, bound to the delivered bytes

  asset_contract.py --project DIR request ASSET --from FILE.json      validate and write a request (its revision grows by itself)
  asset_contract.py --project DIR deliver ASSET --source S --glb G [--from FILE.json]    measure the export and write the delivery
  asset_contract.py --project DIR receipt ASSET --from FILE.json      validate and write the receipt
  asset_contract.py --project DIR next [ASSET]                        whose turn it is and the next step (the card to resume from)
  asset_contract.py --project DIR check [ASSET]                       every file, hash and reference of the contract
  asset_contract.py impact OLD.glb NEW.glb                            what a change invalidates and what stays valid

Paths inside the files are relative to the project. A skill writes only its own files; the other one reads them. The last line of
the output is one JSON object. Standard library only. The same file is shipped in game-developer and in master-modeller."""
import argparse
from array import array
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import tempfile

SCHEMA = "gds-mm.asset/1"
FOLDER = {"request": ".gds/contract", "delivery": ".mm/contract", "receipt": ".gds/contract"}
KINDS = ("character", "creature", "prop", "environment", "kit", "vehicle", "weapon-prop", "animation", "look", "groom")
QUALITY = ("draft", "standard", "maximum")
SETTLED = ("confirmed", "delegated", "excluded", "trial")
ROUNDS = 3  # the same defect handed back this many times without a change stops the ping-pong
# aspect that changed -> what was derived from it and must be made or proved again
DEPENDS = {
    "topology": ("weights", "morph targets", "groom binding", "UV layout", "bakes", "LODs", "collision", "geometry audits", "motion evidence", "views"),
    "shape": ("groom binding", "bakes", "LODs", "collision", "geometry audits", "motion evidence", "views"),
    "uv": ("tangents", "textures and bakes", "groom atlas", "views"),
    "weights": ("motion evidence", "views in motion"),
    "morphs": ("expression clips", "motion evidence", "views in motion"),
    "skeleton": ("weights", "clips", "attachments", "engine animation graph", "motion evidence", "views in motion"),
    "clip": ("events", "motion evidence", "engine animation graph"),
    "material": ("engine material", "views"),
    "paint": ("vertex colours in the engine material", "views"),
    "normals": ("bakes", "views"),
    "placement": ("contacts", "attachments", "views"),
    "lods": ("LODs", "far views"),
}
PER_VERTEX = ("topology", "shape", "uv", "weights", "morphs")
STATIC = ("material", "uv", "paint", "normals")  # changes that never touch the shape or the motion


class Refused(ValueError):
    """The file breaks the contract; the message says which field and what to do."""


def need(condition, message):
    if not condition:
        raise Refused(message)


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else Path(data).read_bytes()).hexdigest()


def short(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]


def write(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".contract-", dir=path.parent)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
        json.dump(doc, stream, ensure_ascii=False, indent=1, allow_nan=False)
        stream.write("\n")
    os.replace(temp, path)


def read(path):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise Refused(f"{Path(path).name}: not readable ({exc})") from exc
    need(isinstance(doc, dict), f"{Path(path).name}: expected a JSON object")
    return doc


def where(project, asset, role):
    need(re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,63}", asset or ""), f"asset id {asset!r}: use lower-case letters, digits, - _ .")
    return Path(project) / FOLDER[role] / f"{asset}.{role}.json"


def load(project, asset, role):
    path = where(project, asset, role)
    if not path.is_file():
        return None
    doc = read(path)
    need(doc.get("schema") == SCHEMA and doc.get("role") == role and doc.get("asset") == asset,
         f"{path.name}: expected schema {SCHEMA}, role {role}, asset {asset}; found {doc.get('schema')}, {doc.get('role')}, {doc.get('asset')}")
    return doc


def inside(project, name, what):
    need(isinstance(name, str) and name.strip(), f"{what}: a project-relative path is missing")
    raw = Path(name)
    path = (Path(project) / raw).resolve()
    need(not raw.is_absolute() and ".." not in raw.parts and path.is_relative_to(Path(project).resolve()), f"{what}: {name} is not inside the project")
    need(path.is_file() and path.stat().st_size > 0, f"{what}: {name} is missing or empty")
    return path


def bind(project, name, what):
    return {"path": Path(name).as_posix(), "sha256": sha(inside(project, name, what))}


def rows(doc, key, fields, what):
    found = doc.get(key) or []
    need(isinstance(found, list) and all(isinstance(r, dict) for r in found), f"{what}.{key} must be a list of objects")
    for i, row in enumerate(found):
        lacking = [f for f in fields if row.get(f) in (None, "", [])]
        need(not lacking, f"{what}.{key}[{i}]: missing {', '.join(lacking)}")
    return found


# ------------------------------------------------------------------------------------------------ what the export contains
def glb_parts(path):
    """(json, binary) of a .glb, or a Refused naming the damage."""
    data = Path(path).read_bytes()
    need(len(data) > 28 and data[:4] == b"glTF" and struct.unpack_from("<I", data, 4)[0] == 2, f"{Path(path).name}: not a glTF 2.0 binary")
    need(struct.unpack_from("<I", data, 8)[0] == len(data), f"{Path(path).name}: truncated")
    at, doc, blob = 12, None, b""
    while at + 8 <= len(data):
        size, kind = struct.unpack_from("<II", data, at)
        body = data[at + 8:at + 8 + size]
        if kind == 0x4E4F534A and doc is None:
            doc = json.loads(body)
        elif kind == 0x004E4942 and not blob:
            blob = body
        at += 8 + size
    need(isinstance(doc, dict), f"{Path(path).name}: no JSON chunk")
    return doc, blob


WIDTH = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
COUNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def tight(doc, blob, index, rows=True):
    """The bytes of one accessor without padding: equal content gives equal bytes wherever the exporter put it.
    A sparse one (a face shape: only the rows that move) comes back whole; rows=False leaves its rows out, as digests 1 to 3 did."""
    acc = doc["accessors"][index]
    size = WIDTH[acc["componentType"]] * COUNT[acc["type"]]

    def packed(place, size, count):
        view = doc["bufferViews"][place["bufferView"]]
        start, step = view.get("byteOffset", 0) + place.get("byteOffset", 0), view.get("byteStride") or size
        if step == size:
            return blob[start:start + size * count]
        return b"".join(blob[start + i * step:start + i * step + size] for i in range(count))
    raw = packed(acc, size, acc["count"]) if "bufferView" in acc else bytes(size * acc["count"])
    if "sparse" not in acc or not rows:
        return raw
    some, out = acc["sparse"], bytearray(raw)
    which = array({5121: "B", 5123: "H", 5125: "I"}[some["indices"]["componentType"]], packed(some["indices"], WIDTH[some["indices"]["componentType"]], some["count"]))
    values = packed(some["values"], size, some["count"])
    for at, i in enumerate(which):
        out[i * size:(i + 1) * size] = values[at * size:(at + 1) * size]
    return bytes(out)


def grid(doc):
    """How the file writes its positions. A compact one (KHR_mesh_quantization) puts them all on one grid that follows its largest part."""
    kinds = {5126: "floats", 5122: "16-bit steps", 5120: "8-bit steps"}
    out = set()
    for node in doc.get("nodes", []):
        for prim in doc["meshes"][node["mesh"]].get("primitives", []) if "mesh" in node else ():
            kind = doc["accessors"][prim["attributes"]["POSITION"]]["componentType"]
            size = max(abs(s) for s in node.get("scale", (1, 1, 1)))
            out.add(kinds.get(kind, str(kind)) + ("" if kind == 5126 else f" of {size / (32767 if kind == 5122 else 127) * 1000:.4g} mm"))
    return sorted(out)


def full_detail(doc, blob, prim):
    """(vertices of the full-detail level in order of first use, its triangles renumbered by that order). Levels of detail share the buffers of
    the first level: counting the whole buffer would call every new distant level a change of the close-up."""
    if "indices" not in prim:
        return list(range(doc["accessors"][prim["attributes"]["POSITION"]]["count"])), b""
    seat = {}
    kind = {5121: "B", 5123: "H", 5125: "I"}[doc["accessors"][prim["indices"]]["componentType"]]
    order = array("I", (seat.setdefault(i, len(seat)) for i in array(kind, tight(doc, blob, prim["indices"]))))
    return list(seat), order.tobytes()


def picked(doc, blob, index, used, rows=True):
    raw = tight(doc, blob, index, rows)
    size = len(raw) // max(doc["accessors"][index]["count"], 1)
    return b"".join(raw[i * size:(i + 1) * size] for i in used)


def picture(doc, blob, index):
    """{sha256, bytes, size, type} of an embedded image; the pixel size comes from its own header."""
    image = doc["images"][index]
    if "bufferView" not in image:
        return {"name": image.get("name"), "uri": image.get("uri"), "embedded": False}
    view = doc["bufferViews"][image["bufferView"]]
    data = blob[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
    size = None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        size = list(struct.unpack(">II", data[16:24]))
    elif data[:2] == b"\xff\xd8":
        at = 2
        while at + 9 < len(data) and data[at] == 0xFF:
            if data[at + 1] in (0xC0, 0xC1, 0xC2):
                size = [struct.unpack(">H", data[at + 7:at + 9])[0], struct.unpack(">H", data[at + 5:at + 7])[0]]
                break
            at += 2 + struct.unpack(">H", data[at + 2:at + 4])[0]
    return {"name": image.get("name"), "sha256": sha(data), "bytes": len(data), "size": size, "type": image.get("mimeType")}


def material(doc, blob, index):
    """A material with its textures replaced by their content hash and colour space, so equal looks compare equal."""
    if index is None:
        return {"name": None}
    source = json.loads(json.dumps(doc["materials"][index]))
    maps = {}

    def walk(node, path):
        for key, value in list(node.items()):
            if isinstance(value, dict):
                if key.endswith("Texture") and "index" in value:
                    image = doc["textures"][value["index"]].get("source")
                    extension = doc["textures"][value["index"]].get("extensions") or {}
                    for other in extension.values():
                        image = other.get("source", image)
                    space = "srgb" if key in ("baseColorTexture", "emissiveTexture", "diffuseTexture", "sheenColorTexture", "specularColorTexture") else "linear"
                    maps[key] = dict(picture(doc, blob, image), space=space, uv=value.get("texCoord", 0)) if image is not None else {}
                    value["index"] = maps[key].get("sha256")
                walk(value, path + [key])
    walk(source, [])
    return {"name": source.get("name"), "definition": source, "maps": maps}


def flaws(doc, blob):
    """What an engine loads in silence and shows as a fault later: twice the same clip, twice the same skeleton, a vertex no bone moves."""
    out = []
    names = [a.get("name") for a in doc.get("animations", [])]
    out += [f"clip {n!r} is in the file {names.count(n)} times" for n in sorted({n for n in names if n and names.count(n) > 1})]
    bones = [tuple(sorted(doc["nodes"][j].get("name", str(j)) for j in s["joints"])) for s in doc.get("skins", [])]
    out += [f"{bones.count(b)} skeletons with the same bones ({', '.join(b[:3])}): bind every part with one skeleton id" for b in sorted({b for b in bones if bones.count(b) > 1})]
    scale = {5126: ("f", 1), 5121: ("B", 255), 5123: ("H", 65535)}
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            sums = None
            for key in sorted(k for k in prim["attributes"] if k.startswith("WEIGHTS")):
                kind, top = scale[doc["accessors"][prim["attributes"][key]]["componentType"]]
                raw = array(kind, tight(doc, blob, prim["attributes"][key]))
                rows = [sum(raw[i:i + 4]) / top for i in range(0, len(raw), 4)]
                sums = [a + b for a, b in zip(sums, rows)] if sums else rows
            loose = sum(v < 0.5 for v in sums or [])
            if loose:
                out.append(f"{mesh.get('name')}: {loose} vertices that no bone moves (weights add up to less than half)")
    return out



def bare(doc):
    """The parts with one flat colour: no picture, no colour per vertex, no glass, no light and not an unlit look."""
    def flat(prim):
        if "COLOR_0" in prim.get("attributes", {}):
            return False
        look = doc["materials"][prim["material"]] if "material" in prim else {}
        pbr, extra = look.get("pbrMetallicRoughness", {}), look.get("extensions", {})
        return not ({"baseColorTexture", "metallicRoughnessTexture"} & set(pbr) or "normalTexture" in look or any(look.get("emissiveFactor", ()))
                    or look.get("alphaMode") == "BLEND" or {"KHR_materials_transmission", "KHR_materials_unlit"} & set(extra))
    return sorted({n.get("name", str(i)) for i, n in enumerate(doc.get("nodes", []))
                   if "mesh" in n and any(flat(p) for p in doc["meshes"][n["mesh"]]["primitives"])})


def warnings(doc):
    """What is not wrong in the file and still misleads an engine or looks unfinished: a bone and another node with one name, a flat colour."""
    bones = {j for s in doc.get("skins", []) for j in s["joints"]}
    named = [(n.get("name"), i in bones) for i, n in enumerate(doc.get("nodes", [])) if n.get("name")]
    both = sorted({n for n, bone in named if bone} & {n for n, bone in named if not bone})
    out = [f"{', '.join(both)}: a bone and a part have this name, and a game that looks for the bone may find the part (a camera on the head frames the "
           "feet). Rename the part"] if both else []
    plain = bare(doc)
    if plain:
        out.append(f"{len(plain)} parts have one flat colour: {', '.join(plain[:8])}{', ..' if len(plain) > 8 else ''}. A draft unless the look is flat: ask "
                   "the modeller for real surfaces (material_gate.py), or give each a textured material of the engine")
    return out


DIGESTS = 4     # how the digests below are computed. 1 counted the vertices of the distant levels together with those of the close-up;
                # 1 and 2 did not look at the colours (a repainted coat read as unchanged) nor at the normals;
                # 1 to 3 did not look at the rows of a sparse accessor (a new smile read as unchanged)
LEVELS = "NC_primitive_lods"


def mean_colour(doc, raw, index):
    acc = doc["accessors"][index]
    kind, top = {5126: ("f", 1), 5121: ("B", 255), 5123: ("H", 65535)}[acc["componentType"]]
    values, wide = array(kind, raw), {"VEC3": 3, "VEC4": 4}[acc["type"]]
    return [sum(values[k::wide]) * wide / max(len(values), 1) / top for k in range(3)]


def repainted(a, b):
    """Two parts whose vertices do not match one to one: their colour changed when the average did."""
    a, b = a.get("colour"), b.get("colour")
    return a != b and (a is None or b is None or max(abs(x - y) for x, y in zip(a, b)) > 0.02)


def describe(path, digests=DIGESTS):
    """Everything the contract states about an export, read from the file, with one digest per part and per aspect.
    digests=1 to 3 computes them the old way, to read a delivery recorded then."""
    doc, blob = glb_parts(path)
    nodes, meshes = doc.get("nodes", []), doc.get("meshes", [])
    parent = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
    joints = {j for s in doc.get("skins", []) for j in s["joints"]}

    def label(i):
        return nodes[i].get("name") or f"node{i}"
    parts, materials, triangles = {}, {}, 0
    for i, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        mesh, digest, tris, verts, used = meshes[node["mesh"]], {}, 0, 0, []
        bags = {k: hashlib.sha256() for k in (*PER_VERTEX, "lods", *(("paint", "normals") if digests > 2 else ()))}
        sets, tones = set(), []
        for prim in mesh.get("primitives", []):
            attr = prim["attributes"]
            seen, order = full_detail(doc, blob, prim) if digests > 1 else (
                range(doc["accessors"][attr["POSITION"]]["count"]), tight(doc, blob, prim["indices"]) if "indices" in prim else b"")
            count = len(seen)
            verts += count
            bags["topology"].update(struct.pack("<II", prim.get("mode", 4), count) + order)
            levels = (prim.get("extensions") or {}).get(LEVELS, {}).get("levels", [])
            bags["lods"].update(json.dumps([[doc["accessors"][n["indices"]]["count"], n.get("screenSize")] for n in levels]).encode())
            tris += doc["accessors"][prim["indices"]]["count"] // 3 if "indices" in prim else count // 3
            bags["shape"].update(picked(doc, blob, attr["POSITION"], seen))
            for key in sorted(attr):
                if key.startswith("TEXCOORD"):
                    bags["uv"].update(picked(doc, blob, attr[key], seen))
                    sets.add(key)
                elif key.startswith(("JOINTS", "WEIGHTS")):
                    bags["weights"].update(picked(doc, blob, attr[key], seen))
                elif key.startswith("COLOR") and digests > 2:
                    raw = picked(doc, blob, attr[key], seen)
                    bags["paint"].update(key.encode() + raw)
                    tones.append((count, mean_colour(doc, raw, attr[key])))
                elif key == "NORMAL" and digests > 2:  # tangents follow from these and the UVs
                    bags["normals"].update(picked(doc, blob, attr[key], seen))
            for target in prim.get("targets", []):
                for key in sorted(target):
                    bags["morphs"].update(picked(doc, blob, target[key], seen, digests > 3))
            row = material(doc, blob, prim.get("material"))
            used.append(row["name"])
            if row["name"] is not None:
                materials[row["name"]] = {"digest": short(row["definition"]), "double_sided": bool(row["definition"].get("doubleSided")),
                                          "alpha": row["definition"].get("alphaMode", "OPAQUE"), "maps": row["maps"]}
        digest = {k: v.hexdigest()[:16] for k, v in bags.items() if digests > 1 or k != "lods"}
        digest["material"] = short([materials[m]["digest"] if m is not None else None for m in used])
        digest["placement"] = short([node.get(k) for k in ("matrix", "translation", "rotation", "scale")] + [label(parent[i]) if i in parent else None])
        triangles += tris
        names = (mesh.get("extras") or {}).get("targetNames") or []
        parts[label(i)] = {"triangles": tris, "vertices": verts, "materials": used, "uv_sets": sorted(sets), "skinned": "skin" in node,
                           "tangents": all("TANGENT" in p["attributes"] for p in mesh.get("primitives", [])),
                           "pivot": node.get("translation", [0, 0, 0]), "morphs": names, "digest": digest}
        if tones:
            parts[label(i)]["colour"] = [round(sum(n * c[k] for n, c in tones) / sum(n for n, _ in tones), 3) for k in range(3)]
    skins = []
    for skin in doc.get("skins", []):
        bones = [{"name": label(j), "parent": label(parent[j]) if j in parent and parent[j] in joints else None} for j in skin["joints"]]
        # The bind matrices define the skeleton. The joints' own transforms are only the pose the file was saved in.
        bind_pose = sha(tight(doc, blob, skin["inverseBindMatrices"]))[:16] if "inverseBindMatrices" in skin else None
        skins.append({"joints": bones, "bind_pose": bind_pose, "digest": short([bones, bind_pose])})
    clips = {}
    for i, anim in enumerate(doc.get("animations", [])):
        bag, end = hashlib.sha256(), 0.0
        for ch in anim["channels"]:
            s = anim["samplers"][ch["sampler"]]
            bag.update(f"{label(ch['target']['node']) if 'node' in ch['target'] else ''}:{ch['target']['path']}:{s.get('interpolation', 'LINEAR')}".encode())
            bag.update(tight(doc, blob, s["input"]) + tight(doc, blob, s["output"]))
            end = max(end, (doc["accessors"][s["input"]].get("max") or [0])[0])
        clips[anim.get("name") or f"anim{i}"] = {"seconds": round(end, 4), "channels": len(anim["channels"]), "digest": bag.hexdigest()[:16]}
    images = [picture(doc, blob, i) for i in range(len(doc.get("images", [])))]
    empties = [label(i) for i, n in enumerate(nodes) if "mesh" not in n and i not in joints and not n.get("children")]
    return {"digests": digests, "grid": grid(doc), "parts": parts, "skins": skins, "clips": clips, "materials": materials, "attachments": empties,
            "extensions": {"used": sorted(doc.get("extensionsUsed", [])), "required": sorted(doc.get("extensionsRequired", []))},
            "cost": {"triangles": triangles, "materials": len(materials), "draw_primitives": sum(len(p["materials"]) for p in parts.values()),
                     "joints": max([len(s["joints"]) for s in skins] or [0]), "images": len(images),
                     "image_bytes": sum(i.get("bytes") or 0 for i in images),
                     # what an uncompressed RGBA8 upload with mips would take: an upper bound, engines usually compress
                     "texture_rgba8_mb": round(sum(i["size"][0] * i["size"][1] * 4 * 4 / 3 for i in images if i.get("size")) / 1048576, 2)}}


# ------------------------------------------------------------------------------------------------ what a change invalidates
def compare(old, new):
    """{part or skeleton or clip: changed aspects} between two descriptions."""
    changed = {}
    for name in sorted(old["parts"].keys() | new["parts"].keys()):
        a, b = old["parts"].get(name), new["parts"].get(name)
        if a is None or b is None:
            changed[name] = ["added" if a is None else "removed"]
            continue
        aspects = [k for k in (*PER_VERTEX, "material", "paint", "normals", "placement", "lods") if a["digest"].get(k) != b["digest"].get(k)]
        if "topology" in aspects:  # new vertices renumber everything stored per vertex: those are consequences, not separate edits
            aspects = [k for k in aspects if k in ("topology", "material", "placement") or (k == "paint" and repainted(a, b))]
        elif "shape" in aspects:  # a new shape turns its normals
            aspects = [k for k in aspects if k != "normals"]
        if aspects:
            changed[name] = aspects
    if [s["digest"] for s in old["skins"]] != [s["digest"] for s in new["skins"]]:
        changed["(skeleton)"] = ["skeleton"]
    for name in sorted(old["clips"].keys() | new["clips"].keys()):
        if old["clips"].get(name, {}).get("digest") != new["clips"].get(name, {}).get("digest"):
            changed[f"(clip) {name}"] = ["clip"]
    return changed


def before(project, old, glb, was=None):
    """(the previous delivery, the new export) described the same way, or None when they cannot be compared.
    A delivery recorded with older digests is described again from its own file, if that exact file is still there. If it is not, the old
    digests of the new file still tell, unless distant levels are in play: then an old digest cannot say which vertices changed. Colours and
    normals stay unknown then: see `blind`."""
    then = old.get("digests", 1)
    need(then <= DIGESTS, f"the previous delivery was recorded by a newer version of this script (digests {then}, here {DIGESTS}): update the skill")
    if was:
        need(sha(inside(project, was, "--was")) == old["export"]["sha256"], f"--was: {was} is not the export of delivery {old['revision']}")
    if then == DIGESTS:
        return old, describe(glb)
    for name in (was, old["export"]["path"]):
        path = Path(project) / name if name else None
        if path and path.is_file() and sha(path) == old["export"]["sha256"]:
            return {**old, **describe(path)}, describe(glb)
    now = describe(glb, then)
    doubt = LEVELS in old["extensions"]["used"] + now["extensions"]["used"] and any(set(v) & set(PER_VERTEX) for v in compare(old, now).values())
    return None if doubt else (old, now)


def covers(row, aspect):
    """Does this `keep` hold that aspect? A part that is gone always; `material` holds the colours painted on the vertices too; `*` all but the distant levels."""
    return aspect == "removed" or aspect in row["aspects"] or aspect == "paint" and "material" in row["aspects"] or "*" in row["aspects"] and aspect != "lods"


def touches(row, name, aspects):
    """Does this change reach that piece of evidence? A clip only reaches pictures of that clip; paint never reaches a
    measurement; a distant level only reaches evidence of kind `lods`."""
    if name.startswith("(clip) "):
        return row.get("clip") == name[7:]
    if name != "(skeleton)" and "*" not in (row.get("shows") or ["*"]) and name not in row["shows"]:
        return False
    if set(aspects) == {"lods"}:
        return row.get("kind") == "lods"
    return not (row.get("kind") == "geometry" and set(aspects) <= set(STATIC))


def impact(old, new, evidence=()):
    """What to redo per part, and which evidence survives. Evidence names what it `shows`; without that it covers everything."""
    changed = compare(old, new)
    then = min(old.get("digests", 1), new.get("digests", 1))
    blind = ["paint", "normals"] if then < 3 else []                                                      # aspects nobody wrote down then
    blind += ["morphs"] if then < 4 and any(p.get("morphs") for p in new["parts"].values()) else []
    grids = [d.get("grid") or ["floats"] for d in (old, new)]
    redo = {}
    for name, aspects in changed.items():
        for aspect in aspects:
            for item in DEPENDS.get(aspect, ("everything about this part",)):
                redo.setdefault(item, set()).add(name)
    keep, drop = [], []
    for row in evidence:
        because = [name for name, aspects in changed.items() if touches(row, name, aspects)]
        if blind and not because and any(touches(row, name, blind) for name in new["parts"]):
            because = [f"the {'colours' if 'paint' in blind else 'face shapes'} of the previous delivery were not recorded"]
        if because:
            drop.append({"id": row.get("id"), "because": because})
        else:
            keep.append(row.get("id"))
    return {"changed": changed, "redo": {k: sorted(v) for k, v in sorted(redo.items())}, "evidence_kept": keep, "evidence_dropped": drop,
            **({"not_compared": blind} if blind else {}),
            **({"note": f"the positions of the two files are written differently ({', '.join(grids[0])}; {', '.join(grids[1])}), so every part reads as changed in "
                        "`shape` and `placement`: export both with --floats and run `impact` on those two to see which ones really changed"}
               if changed and grids[0] != grids[1] else {})}


# ------------------------------------------------------------------------------------------------ the three files
def decisions(project, topics):
    """The state of the designer's choices the request rests on, copied from .gds/direction.json (its owner)."""
    path = Path(project) / ".gds" / "direction.json"
    if not path.is_file():
        return None
    state = read(path)
    need(state.get("schema") == "gds.direction/1", f"{path.name}: schema {state.get('schema')!r}, expected 'gds.direction/1'. Update the skill, do not edit the file")
    scopes = [s for d in state.get("delegations", []) if not d.get("revoked") for s in d["scope"]]
    held, out = state.get("reserved", []), {}

    def covers(scope, topic):
        return scope == "all" or topic == scope or topic.startswith(scope + ".")
    for topic in topics:
        probe, row = topic, None
        while probe and row is None:
            row = state.get("topics", {}).get(probe)
            probe = probe.rpartition(".")[0]
        waiting = [q["id"] for q in state.get("questions", []) if q["status"] == "open" and any(covers(t, topic) or covers(topic, t) for t in q["topics"])]
        delegated, kept = (max((0 if n == "all" else len(n) for n in names if covers(n, topic)), default=-1) for names in (scopes, held))
        delegated = delegated > kept                                        # the narrower word wins, as in direction.py
        status = "open" if waiting else (row or {}).get("status", "delegated" if delegated else "missing")
        out[topic] = {"status": status, "text": (row or {}).get("text"), **({"questions": waiting} if waiting else {})}
    full = "all" in scopes and not held
    return {"mode": "full" if full else "partial" if scopes else "guided", "brief": state.get("brief", {}).get("status"), "topics": out}


def check_request(project, doc):
    need(doc.get("kind") in KINDS, f"request.kind must be one of {', '.join(KINDS)}")
    need(doc.get("quality", "maximum") in QUALITY, f"request.quality must be one of {', '.join(QUALITY)}")
    for field in ("identity", "use"):
        need(isinstance(doc.get(field), str) and len(doc[field].strip()) >= 8, f"request.{field}: say it in a sentence")
    axes = doc.setdefault("axes", {"up": "+Y", "forward": "+Z", "unit": "m"})
    need(set(axes) == {"up", "forward", "unit"}, "request.axes needs up, forward and unit")
    size = doc.get("size_m")
    need(size is None or (isinstance(size, dict) and size and all(isinstance(v, (int, float)) and v > 0 for v in size.values())),
         "request.size_m: positive metres by name, for example {\"height\": 0.42}")
    for cam in rows(doc, "cameras", ("id", "fov_deg", "distance_m"), "request"):
        need(0 < cam["fov_deg"] < 180, f"request.cameras {cam['id']}: fov_deg out of range")
    need(doc.get("cameras") or doc["kind"] == "animation" or doc.get("no_camera_reason"),
         "request.cameras: give at least the camera of the game (id, fov_deg, distance_m, height_px), or no_camera_reason")
    for row in rows(doc, "references", ("path", "role"), "request"):
        row.update(bind(project, row["path"], "request.references"))
    rows(doc, "defects", ("id", "where", "expected"), "request")
    for row in rows(doc, "keep", ("parts", "aspects", "why"), "request"):
        bad = sorted(set(row["aspects"]) - set(DEPENDS) - {"*"})
        need(not bad, f"request.keep: unknown aspects {bad}; use {', '.join(DEPENDS)} or *")
    topics = doc.get("topics") or []
    state = decisions(project, topics)
    if state is not None:
        need(topics, "request.topics: name the decisions of .gds/direction.json this asset rests on")
        doc["direction"] = state
        doc["waiting"] = sorted(t for t, row in state["topics"].items() if row["status"] not in SETTLED)
    else:
        doc.setdefault("waiting", [])


def request(project, asset, source):
    doc, old = read(source), load(project, asset, "request")
    for key in ("schema", "role", "asset", "revision"):
        doc.pop(key, None)
    doc = {"schema": SCHEMA, "role": "request", "asset": asset, "revision": 1, **doc}
    check_request(project, doc)
    if old:
        same = {k: v for k, v in doc.items() if k != "revision"} == {k: v for k, v in old.items() if k not in ("revision", "history")}
        doc["revision"] = old["revision"] + (0 if same else 1)
        doc["history"] = old.get("history", []) if same else [*old.get("history", []), {
            "revision": old["revision"], "changed": sorted(k for k in doc.keys() | old.keys() if k not in ("revision", "history") and doc.get(k) != old.get(k)),
            "defects": sorted(d["id"] for d in old.get("defects") or [])}]
    write(where(project, asset, "request"), doc)
    return doc


def deliver(project, asset, source, glb, extra, was=None):
    asked, old = load(project, asset, "request"), load(project, asset, "delivery")
    if asked:
        need(not asked.get("waiting"), f"the request still waits for the designer on: {', '.join(asked['waiting'])}")
    gltf, blob = glb_parts(inside(project, glb, "delivery.export"))
    wrong, warn = flaws(gltf, blob), warnings(gltf)
    need(not wrong, "delivery.export: " + "; ".join(wrong))
    facts = read(extra) if extra else {}
    unknown = sorted(set(facts) - {"events", "root_motion", "groom", "lods", "collision", "evidence", "scope_cuts", "questions", "fixed", "notes",
                                   "keep_unproven"})
    need(not unknown, f"--from: unknown fields {unknown}")
    doc = {"schema": SCHEMA, "role": "delivery", "asset": asset, "revision": (old or {}).get("revision", 0) + 1,
           "answers": asked["revision"] if asked else None, "source": bind(project, source, "delivery.source"),
           "export": bind(project, glb, "delivery.export"), **describe(inside(project, glb, "delivery.export")), **facts}
    for clip, events in (doc.get("events") or {}).items():
        need(clip in doc["clips"], f"delivery.events: no clip {clip!r} in the export")
        for event in events:
            need(isinstance(event, dict) and event.get("name") and 0 <= event.get("t", -1) <= doc["clips"][clip]["seconds"] + 1e-3,
                 f"delivery.events.{clip}: every event needs a name and a time t inside the clip")
    for row in rows(doc, "evidence", ("id", "path"), "delivery"):
        row.update(bind(project, row["path"], "delivery.evidence"))
        row.setdefault("artifact_sha256", doc["export"]["sha256"])
    ceiling = (asked or {}).get("budget") or {}
    over = {k: [doc["cost"][k], limit] for k, limit in ceiling.items() if k in doc["cost"] and doc["cost"][k] > limit}
    if over:
        doc["over_budget"] = over
    if warn:
        doc["warnings"] = warn
    known = {d["id"] for d in (asked or {}).get("defects") or []}
    need(set(doc.get("fixed") or []) <= known, f"delivery.fixed names defects nobody asked about: {sorted(set(doc.get('fixed') or []) - known)}")
    if old:
        pair = before(project, old, inside(project, glb, "delivery.export"), was)
        kept = (asked or {}).get("keep") or []
        if pair:
            doc["impact"] = impact(*pair, old.get("evidence") or [])
        else:
            doc["impact"] = {"comparable": False, "changed": {}, "why": f"delivery {old['revision']} was recorded with older digests and its export is not at "
                             f"{old['export']['path']} any more: what changed is not known, look at every part and every piece of evidence again"}
            need(not kept or facts.get("keep_unproven"), f"the designer asked to keep something and it cannot be proven: {doc['impact']['why']}. If the old "
                 "file is elsewhere pass it with --was FILE; if it is lost, say in `keep_unproven` who compared the two by eye, and how")
        blind = [a for a in doc["impact"].get("not_compared", []) for row in kept if covers(row, a)]
        need(not blind or facts.get("keep_unproven"), f"the designer asked to keep the look, and delivery {old['revision']} did not record colours and normals: "
             "pass its export with --was FILE, or say in `keep_unproven` who compared the two by eye, and how")
        broken = sorted({f"{name}: {aspect}" for row in kept for name, aspects in doc["impact"]["changed"].items() for aspect in aspects
                         if ("*" in row["parts"] or name in row["parts"]) and covers(row, aspect)})
        need(not broken, f"the designer asked to keep these as they were, and they changed: {', '.join(broken)}")
        doc["history"] = [*old.get("history", []), {"revision": old["revision"], "export_sha256": old["export"]["sha256"]}]
    write(where(project, asset, "delivery"), doc)
    return doc


def receipt(project, asset, source):
    made = load(project, asset, "delivery")
    need(made, f"no delivery for {asset}: the engine cannot confirm what was not delivered")
    doc = read(source)
    for key in ("schema", "role", "asset"):
        doc.pop(key, None)
    doc = {"schema": SCHEMA, "role": "receipt", "asset": asset, "delivery": made["revision"], **doc}
    need(doc.get("export_sha256") == made["export"]["sha256"],
         "receipt.export_sha256 must be the hash of the delivered export that was imported; another file was imported, or it changed")
    need(isinstance(doc.get("engine"), str) and doc["engine"].strip(), "receipt.engine: name and version")
    need(isinstance(doc.get("imported"), dict), "receipt.imported: {parts, clips, materials, joints} as the engine reports them")
    lost = {}
    for key, expected in (("parts", made["parts"]), ("clips", made["clips"]), ("materials", made["materials"])):
        if key in doc["imported"]:
            got = doc["imported"][key]
            absent = sorted(set(expected) - set((doc.get("renamed") or {}).get(n, n) for n in got) - set(got))
            if absent:
                lost[key] = absent
    if made["skins"] and "joints" in doc["imported"] and doc["imported"]["joints"] != made["cost"]["joints"]:
        lost["joints"] = [f"{doc['imported']['joints']} of {made['cost']['joints']}"]
    said = {x.get("what") for x in rows(doc, "lost", ("what", "effect"), "receipt")}
    silent = [f"{k}: {', '.join(v)}" for k, v in lost.items() if k not in said]
    need(not silent, "the import lost things the receipt does not declare in `lost`: " + "; ".join(silent))
    for shot in rows(doc, "shots", ("camera", "path", "artifact_sha256", "ok"), "receipt"):
        need(shot["artifact_sha256"] == made["export"]["sha256"], f"receipt.shots {shot['camera']}: the picture shows another version of the asset")
        shot.update(bind(project, shot["path"], "receipt.shots"))
    rows(doc, "defects", ("id", "where", "expected"), "receipt")
    asked = {c["id"] for c in ((load(project, asset, "request") or {}).get("cameras") or [])}
    seen = {s["camera"] for s in doc.get("shots") or []}
    doc["cameras_not_judged"] = sorted(asked - seen)
    doc["accepted"] = not doc.get("defects") and not doc["cameras_not_judged"] and all(s["ok"] is True for s in doc.get("shots") or [])
    write(where(project, asset, "receipt"), doc)
    return doc


def turn(project, asset):
    """Whose move it is. One owner at a time, and a stop when the same defect keeps bouncing."""
    asked, made, seen = (load(project, asset, r) for r in ("request", "delivery", "receipt"))
    card = {"asset": asset, "request": (asked or {}).get("revision"), "delivery": (made or {}).get("revision"),
            "receipt_of": (seen or {}).get("delivery"), "accepted": bool(seen and seen["accepted"])}

    def say(owner, step):
        return dict(card, turn=owner, next=step)
    if not asked and not made:
        return say("game-developer", "write the request")
    if asked and asked.get("waiting"):
        return say("designer", "answer: " + ", ".join(asked["waiting"]))
    if made and (made.get("questions") or []) and made.get("answers") == (asked or {}).get("revision"):
        return say("designer", "answer through game-developer: " + "; ".join(str(q) for q in made["questions"]))
    if asked and (not made or (made.get("answers") or 0) < asked["revision"]):
        history = asked.get("history", [])
        for defect in asked.get("defects") or []:
            again = sum(defect["id"] in h.get("defects", []) for h in history)
            if again >= ROUNDS:
                return say("designer", f"defect {defect['id']} came back {again} times: change the approach or the requirement, do not send it again")
        return say("master-modeller", "fix " + ", ".join(d["id"] for d in asked["defects"]) if asked.get("defects") else "build and deliver")
    if not seen or seen["delivery"] != made["revision"]:
        return say("game-developer", "import the export, look at it from the game cameras, write the receipt")
    if seen["accepted"]:
        return say("nobody", "accepted")
    if seen.get("defects"):
        return say("game-developer", "put the defects " + ", ".join(d["id"] for d in seen["defects"]) + " in a new request revision")
    return say("game-developer", "judge the missing cameras: " + ", ".join(seen["cameras_not_judged"] or [s["camera"] for s in seen["shots"] if s["ok"] is not True]))


def assets(project):
    found = {p.name.split(".request.json")[0] for p in (Path(project) / FOLDER["request"]).glob("*.request.json")}
    return sorted(found | {p.name.split(".delivery.json")[0] for p in (Path(project) / FOLDER["delivery"]).glob("*.delivery.json")})


def check(project, asset):
    """Reread every file: structure, paths, hashes and the measured part of the delivery."""
    problems = []

    def attempt(what, action):
        try:
            action()
        except (Refused, KeyError, TypeError) as exc:
            problems.append(f"{what}: {exc}")
    asked, made, seen = {}, {}, {}
    for role, holder in (("request", asked), ("delivery", made), ("receipt", seen)):
        attempt(role, lambda role=role, holder=holder: holder.update(load(project, asset, role) or {}))
    refs = [("request.references", r) for r in asked.get("references") or []]
    refs += [("delivery." + k, made[k]) for k in ("source", "export") if k in made] + [("delivery.evidence", r) for r in made.get("evidence") or []]
    refs += [("receipt.shots", r) for r in seen.get("shots") or []]
    for what, ref in refs:
        attempt(what, lambda ref=ref, what=what: need(sha(inside(project, ref["path"], what)) == ref["sha256"], f"{ref['path']} changed after it was recorded"))
    if asked:
        attempt("request", lambda: check_request(project, json.loads(json.dumps(asked))))
    if made and not problems:
        now = describe(Path(project) / made["export"]["path"], made.get("digests", 1))
        attempt("delivery", lambda: need(not compare(made, now), f"the recorded parts differ from the export: {compare(made, now)}"))
    if seen and made:
        attempt("receipt", lambda: need(seen["delivery"] == made["revision"], f"it confirms delivery {seen['delivery']}, the current one is {made['revision']}"))
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", default=".")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("request", "receipt"):
        cmd = sub.add_parser(name)
        cmd.add_argument("asset")
        cmd.add_argument("--from", dest="source", required=True)
    cmd = sub.add_parser("deliver")
    cmd.add_argument("asset")
    cmd.add_argument("--source", required=True)
    cmd.add_argument("--glb", required=True)
    cmd.add_argument("--from", dest="extra")
    cmd.add_argument("--was", help="the export of the previous delivery, when it was moved")
    for name in ("next", "check"):
        sub.add_parser(name).add_argument("asset", nargs="?")
    cmd = sub.add_parser("impact")
    cmd.add_argument("old")
    cmd.add_argument("new")
    a = parser.parse_args()
    try:
        if a.command == "impact":
            result = {"ok": True, **impact(describe(a.old), describe(a.new))}
            result["summary"] = "no change" if not result["changed"] else f"{len(result['changed'])} changed, redo: {', '.join(result['redo'])}"
        elif a.command == "request":
            doc = request(a.project, a.asset, a.source)
            result = {"ok": True, "revision": doc["revision"], "waiting": doc["waiting"], "summary": f"request {a.asset} r{doc['revision']}"
                      + (f", waits for: {', '.join(doc['waiting'])}" if doc["waiting"] else "")}
        elif a.command == "deliver":
            doc = deliver(a.project, a.asset, a.source, a.glb, a.extra, a.was)
            result = {"ok": True, "revision": doc["revision"], "cost": doc["cost"], "summary": f"delivery {a.asset} r{doc['revision']}: "
                      f"{len(doc['parts'])} parts, {doc['cost']['triangles']} triangles, {len(doc['clips'])} clips"
                      + ("" if doc.get("impact", {}).get("comparable", True) else "; not comparable with the previous one")}
            result.update({k: doc[k] for k in ("over_budget", "warnings", "impact") if k in doc})
        elif a.command == "receipt":
            doc = receipt(a.project, a.asset, a.source)
            result = {"ok": True, "accepted": doc["accepted"], "cameras_not_judged": doc["cameras_not_judged"],
                      "summary": f"receipt {a.asset}: {'accepted' if doc['accepted'] else 'not accepted yet'}"}
        else:
            names = [a.asset] if a.asset else assets(a.project)
            if a.command == "next":
                cards = [turn(a.project, n) for n in names]
                result = {"ok": True, "assets": cards, "summary": "; ".join(f"{c['asset']}: {c['turn']}, {c['next']}" for c in cards) or "no asset contract here"}
            else:
                found = {n: check(a.project, n) for n in names}
                bad = {n: p for n, p in found.items() if p}
                result = {"ok": not bad, "assets": len(names), "problems": bad, "summary": "contract holds" if not bad
                          else "contract broken: " + "; ".join(f"{n}: {p[0]}" for n, p in bad.items())}
    except (Refused, OSError, struct.error, KeyError, IndexError) as exc:
        result = {"ok": False, "error": f"{exc if isinstance(exc, Refused) else type(exc).__name__ + ': ' + str(exc)}"}
    print(result.get("summary") or result.get("error"))
    print(json.dumps(result, ensure_ascii=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
