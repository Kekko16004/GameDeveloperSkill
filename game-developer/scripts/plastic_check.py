"""Find the materials that look like plastic: colour with a pattern, a surface with none. For a .glb of any program, a Unity project, or loose maps.

    python -IB scripts/plastic_check.py hero.glb [--allow "mug=glazed on purpose"]
    python -IB scripts/plastic_check.py --unity PROJECT/Assets [--only "Level_*"]
    python -IB scripts/plastic_check.py --normal wood_n.png --rough wood_r.png [--smoothness] --name "old oak"

Light tells wood from plastic by the relief it catches, not by the colour. On real scans (SCANS below) the normals lean 2 to 19 degrees on average.
PLASTIC = flatter than every one of the 112 scans measured; LOOK = flatter or shinier than nine out of ten. material_gate.py runs this on every delivery.
Exit 0 = no plastic, 1 = named with what to change. Metals only get a LOOK: they live on uneven roughness. Needs numpy and Pillow.
The same file is shipped in game-developer and in master-modeller."""
import argparse
import fnmatch
import io
import json
from pathlib import Path
import re
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

FLOOR = 0.7  # degrees, when the name says nothing
# Poly Haven scans (CC0), 1K maps of 0.3 to 2.6 m. Mean lean of the normals: flattest one, flattest tenth, median. Median roughness: shiniest tenth, median.
SCANS = {
    "raw wood": ((0.9, 1.8, 9.3), (0.50, 0.72)),
    "finished wood": ((0.7, 0.8, 1.7), (0.17, 0.45)),
    "plaster": ((1.5, 3.2, 6.3), (0.69, 0.86)),
    "stone": ((1.5, 7.7, 18.9), (0.58, 0.81)),
    "brick": ((2.0, 7.6, 11.3), (0.80, 0.88)),
    "roof tile": ((2.0, 10.3, 18.6), (0.51, 0.81)),
    "cloth": ((1.5, 2.7, 6.4), (0.59, 0.71)),
    "metal": ((0.7, 1.1, 11.5), (0.50, 0.69)),
}
WORDS = (  # first match wins
    ("cloth", r"cloth|fabric|linen|(?<![a-z])wool|velvet|denim|knit|canvas|felt(?![a-z])|velluto|(?<![a-z])tela(?!io)|(?<![a-z])lana|stoffa|tessuto|feltro"),
    ("brick", r"brick|mattone"),
    ("roof tile", r"roof|shingle|terracotta|coppi|tegol"),
    ("plaster", r"plaster|stucco|intonaco|adobe"),
    ("stone", r"stone|(?<![a-z])rock(?!et)|cobble|concrete|granite|pietra|roccia|sasso|cemento"),
    ("raw wood", r"wood|timber|plank|(?<![a-z])(?:beam|bark|oak|pine|trave(?!rt)|assi(?![a-z]))|parquet|laminate|walnut|mahogany|cherry|legno|noce(?![a-z])|mogano|ciliegio|quercia"),
    ("metal", r"(?<![a-z])iron|rust|steel|brass|bronze|copper|metal|ferro|ruggine|acciaio|ottone|rame(?![a-z])"),
)
FINISHED = re.compile(r"parquet|laminate|walnut|mahogany|cherry|noce(?![a-z])|mogano|ciliegio|polish|varnish|lacquer|shellac|lucid|vernic", re.I)
SMOOTH = re.compile(r"plastic|paper|carta(?![a-z])|glass|vetro|ceramic|porcelain|enamel|smalto|rubber|gomma|photo|foto|screen|(?<![a-z])eyes?(?![a-z])|eyeball|cornea|iris"
                    r"|tooth|teeth|(?<![a-z])nail|(?<![a-z])hair|(?<![a-z])fur|strand|brow|lash|whisker|(?<![a-z])pelo|ciocc|baffi", re.I)


def kind_of(name):
    kind = next((k for k, words in WORDS if re.search(words, name, re.I)), None)
    return "finished wood" if kind == "raw wood" and FINISHED.search(name) else kind


def eight_bits(image):
    """A picture of 16 or 32 bits per texel at the scale of the others: Pillow would cut it at 255 and read every roughness as 1."""
    if not image.mode.startswith(("I", "F")):
        return image
    a = np.asarray(image, np.float64)
    top = 1.0 if image.mode == "F" and a.max() <= 1 else 65535.0
    return Image.fromarray(np.clip(np.rint(a / top * 255), 0, 255).astype(np.uint8))


def lean(normal, scale=1.0, used=None):
    """Mean angle in degrees between the mapped normals and the surface, over the texels in use."""
    n = (np.asarray(normal.convert("RGB"), np.float32) - 128) / 127
    side = np.hypot(n[..., 0], n[..., 1]) * scale
    angle = np.degrees(np.arctan2(side, np.maximum(n[..., 2], 0.05)))
    return float(angle[used].mean() if used is not None and used.any() else angle.mean())


def middle(channel, used=None):
    v = np.asarray(channel, np.float32) / 255
    return float(np.median(v[used] if used is not None and used.any() else v))


def verdict(name, relief, rough, pattern=1.0, metal=False):
    """(refused?, lines): relief None = no normal map."""
    kind = "metal" if metal else kind_of(name)
    if pattern < (0.1 if kind else 0.3) or rough is None or rough < 0.3 or SMOOTH.search(name):
        return False, []                                                          # one tone, wet, glazed or meant to be smooth all over
    (floor, flat, mean), (shiny, dull) = SCANS.get(kind, ((FLOOR, 0, 6), (0, 1)))
    real = f"real {kind} {flat:g} to {mean:g}" if kind else "real surfaces 2 to 19"
    if relief is None:
        return kind != "metal", [f"no relief at all under a patterned colour ({real} degrees)"]
    if relief < floor:
        return kind != "metal", [f"relief {relief:.2f} degrees, {real}: make it about {max(2, round(mean / max(relief, 0.3))):d} times stronger"]
    out = [f"relief {relief:.1f} degrees, flatter than nine {kind} scans in ten (typical {mean:g})"] if relief < flat else []
    if rough < shiny:
        out.append(f"roughness {rough:.2f}, shinier than nine {kind} scans in ten (typical {dull:g})")
    return False, out


def patterned(colour, used=None):
    """The part of the picture, 0 to 1, with grain, veins or a photo in it. The flat fields of a palette have none."""
    grey = np.asarray(colour.convert("L"), np.float32)
    h, w = (s // 8 * 8 for s in grey.shape)
    blocks = grey[:h, :w].reshape(h // 8, 8, w // 8, 8).std((1, 3)) > 1.2
    if used is not None:
        inside = used[4:h:8, 4:w:8]
        blocks = blocks[inside] if inside.any() else blocks
    return float(blocks.mean()) if blocks.size else 0.0


def read_glb(path):
    data = Path(path).read_bytes()
    if data[:4] != b"glTF":
        raise SystemExit(f"{path}: not a .glb file")
    at, doc, binary = 12, None, b""
    while at + 8 <= len(data):
        size, kind = struct.unpack_from("<II", data, at)
        if kind == 0x4E4F534A:
            doc = json.loads(data[at + 8:at + 8 + size])
        elif kind == 0x004E4942:
            binary = data[at + 8:at + 8 + size]
        at += 8 + size
    return doc, binary


def picture(gltf, binary, slot):
    if slot is None:
        return None
    try:
        image = gltf["images"][gltf["textures"][slot["index"]]["source"]]
        view = gltf["bufferViews"][image["bufferView"]]
    except (KeyError, IndexError):
        return None                                                               # a picture kept outside the file, or in a format of its own
    at = view.get("byteOffset", 0)
    return eight_bits(Image.open(io.BytesIO(binary[at:at + view["byteLength"]])))


def numbers(gltf, binary, index):
    a = gltf["accessors"][index]
    kind = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}.get(a["componentType"])
    if kind is None or "bufferView" not in a or "sparse" in a:
        return None
    view, width = gltf["bufferViews"][a["bufferView"]], {"SCALAR": 1, "VEC2": 2}[a["type"]]
    at, step = view.get("byteOffset", 0) + a.get("byteOffset", 0), view.get("byteStride") or kind().itemsize * width
    raw = np.ndarray((a["count"], width), kind, binary, at, (step, kind().itemsize))
    return raw / np.iinfo(kind).max if a.get("normalized") else np.array(raw)


def in_use(gltf, binary, prim, slot, size):
    """The texels some triangle uses, so that the empty paper between the islands does not count as flat."""
    uv = prim["attributes"].get(f"TEXCOORD_{slot.get('texCoord', 0)}")
    if uv is None or slot.get("extensions") or "indices" not in prim:
        return None
    uv, tri = numbers(gltf, binary, uv), numbers(gltf, binary, prim["indices"])
    if uv is None or tri is None:
        return None
    tri = tri.astype(np.int64).reshape(-1, 3)
    tri = tri[:: max(1, len(tri) // 60000)]
    paper = Image.new("1", (256, 256))
    pen, spots = ImageDraw.Draw(paper), (uv[tri] % 1.000001) * 256
    for a, b, c in spots:
        pen.polygon([tuple(a), tuple(b), tuple(c)], fill=1)
    return np.asarray(paper.resize(size, Image.NEAREST))


def judge(path):
    """{material name: (parts, refused?, lines)} for the materials that carry a picture."""
    gltf, binary = read_glb(path)
    where = {}
    for node in gltf.get("nodes", []):
        if "mesh" in node:
            for prim in gltf["meshes"][node["mesh"]]["primitives"]:
                if "material" in prim:
                    parts, first = where.setdefault(prim["material"], (set(), prim))
                    parts.add(node.get("name", "?"))
    out = {}
    for i, (parts, prim) in sorted(where.items()):
        mat = gltf["materials"][i]
        pbr, extra = mat.get("pbrMetallicRoughness", {}), mat.get("extensions", {})
        colour = picture(gltf, binary, pbr.get("baseColorTexture"))
        if colour is None or mat.get("alphaMode", "OPAQUE") != "OPAQUE" or any(mat.get("emissiveFactor", ())) or {"KHR_materials_unlit", "KHR_materials_transmission"} & set(extra):
            continue
        grain = patterned(colour, in_use(gltf, binary, prim, pbr["baseColorTexture"], colour.size))
        slot, ormslot = mat.get("normalTexture"), pbr.get("metallicRoughnessTexture")
        normal, orm = picture(gltf, binary, slot), picture(gltf, binary, ormslot)
        rough = pbr.get("roughnessFactor", 1.0) * (middle(orm.convert("RGB").getchannel("G"), in_use(gltf, binary, prim, ormslot, orm.size)) if orm else 1)
        relief = lean(normal, slot.get("scale", 1.0), in_use(gltf, binary, prim, slot, normal.size)) if normal else None
        metal = pbr.get("metallicFactor", 1.0) * (middle(orm.convert("RGB").getchannel("B")) if orm else 1) > 0.5
        name = mat.get("name", f"material {i}")
        words = name if kind_of(name) or SMOOTH.search(name) else name + " " + " ".join(sorted(parts))
        out[name] = (sorted(parts), *verdict(words, relief, rough, grain, metal))
    return out


def judge_unity(root, only="*"):
    """The same for the .mat files of a Unity project (Built-in, URP, HDRP), with the textures they name; Unity itself is not needed."""
    root, where = Path(root), {}
    for meta in root.rglob("*.meta"):
        guid = re.search(r"^guid: (\w+)", meta.read_text("utf-8", "replace"), re.M)
        if guid:
            where[guid.group(1)] = meta.with_suffix("")

    def opened(guid):
        try:
            image = Image.open(where[guid])
            image = eight_bits(image)
            image.thumbnail((1024, 1024))
            return image
        except (KeyError, OSError):
            return None                                                           # a texture of a package, or a format Pillow does not read
    out = {}
    for mat in sorted(root.rglob("*.mat")):
        text = mat.read_text("utf-8", "replace")
        tex = dict(re.findall(r"- (_\w+):\s*\n\s*m_Texture: \{fileID: \d+, guid: (\w+)", text))
        num = {k: float(v) for k, v in re.findall(r"^\s*- (_\w+): (-?[\d.]+(?:e-?\d+)?)\s*$", text, re.M)}
        first = lambda *keys: next((tex[k] for k in keys if k in tex), None)  # noqa: E731
        colour, bump = first("_BaseMap", "_MainTex", "_BaseColorMap"), first("_BumpMap", "_NormalMap")
        seen = opened(colour) if colour else None
        if seen is None or not fnmatch.fnmatchcase(mat.stem, only) or num.get("_Surface", num.get("_SurfaceType", 0)) or num.get("_AlphaClip", num.get("_AlphaCutoffEnable", 0)) or "_EMISSION" in text:
            continue
        normal, shine = opened(bump) if bump else None, num.get("_Smoothness", num.get("_Glossiness", 0.5))
        gloss = first("_MetallicGlossMap", "_MaskMap")
        source = seen if num.get("_SmoothnessTextureChannel") == 1 else opened(gloss) if gloss else None
        if source is not None and "A" in source.getbands():
            level = middle(source.getchannel("A"))
            shine = num.get("_SmoothnessRemapMin", 0) + level * (num.get("_SmoothnessRemapMax", 1) - num.get("_SmoothnessRemapMin", 0)) if "_MaskMap" in tex else level * num.get("_GlossMapScale", shine)
        if bump and normal is None:
            continue                                                              # there is one and it cannot be read here: say nothing rather than guess
        relief = lean(normal, num.get("_BumpScale", num.get("_NormalScale", 1.0))) if normal else None
        pattern = patterned(seen)
        refused, lines = verdict(mat.stem + " " + where[colour].stem, relief, 1 - shine, pattern, num.get("_Metallic", 0) > 0.5)
        if bump and not re.search(r"^\s*textureType: 1\s*$", Path(str(where[bump]) + ".meta").read_text("utf-8", "replace"), re.M):
            lines = [*lines, f"{where[bump].name} is imported as a colour: Texture Type = Normal map"]
        if source is None and pattern > 0.1 and 1 - shine >= 0.3:
            lines = [*lines, f"one smoothness everywhere ({shine:g}): a map from the same height as the normals"]
        out[str(mat.relative_to(root))] = ([mat.stem], refused, lines)
    return out


FIX = ('Give the pattern a height, not only a colour: bump(h, strength=1, distance=metres of the real pore, joint or thread) or a normal map from a height '
       'master (nmodeller maps --from-height), then look again with one lamp from the side.')


def main(argv=None):
    opt = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opt.add_argument("glb", nargs="?")
    opt.add_argument("--unity", metavar="ASSETS", help="the Assets folder of a Unity project: every .mat with its textures")
    opt.add_argument("--only", default="*", help="with --unity: names of the materials to read")
    opt.add_argument("--normal")
    opt.add_argument("--rough")
    opt.add_argument("--smoothness", action="store_true", help="the --rough picture is a smoothness map (Unity)")
    opt.add_argument("--name", default="", help="what the loose maps are, in words")
    opt.add_argument("--allow", action="append", default=[], metavar="NAME=why", help="a material or part that is smooth on purpose, or whose relief is modelled")
    arg = opt.parse_args(argv)
    if sum(map(bool, (arg.glb, arg.unity, arg.normal or arg.rough))) != 1:
        opt.error("give one .glb, or --unity FOLDER, or --normal and --rough")
    allowed = [row.partition("=") for row in arg.allow]
    if any(len(why.split()) < 2 for _, _, why in allowed):
        opt.error("--allow NAME=why, in words")
    if arg.glb:
        rows = judge(arg.glb)
    elif arg.unity:
        rows = judge_unity(arg.unity, arg.only)
    else:
        rough = middle(eight_bits(Image.open(arg.rough)).convert("L")) if arg.rough else 0.6
        rows = {arg.name or "maps": (["maps"], *verdict(arg.name, lean(eight_bits(Image.open(arg.normal))) if arg.normal else None, 1 - rough if arg.smoothness else rough))}
    bad = 0
    for name, (parts, refused, lines) in rows.items():
        if any(fnmatch.fnmatchcase(n, p.strip()) for n in [name, *parts] for p, _, _ in allowed):
            continue
        bad += refused
        for line in lines:
            print(f"{'PLASTIC' if refused else 'LOOK'} {name}: {line}")
    print(f"REFUSED: {bad} of {len(rows)} materials look like plastic. {FIX}" if bad else f"OK: {len(rows)} materials with a surface the light can read")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
