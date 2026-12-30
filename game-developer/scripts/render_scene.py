#!/usr/bin/env python3
"""The test scene of render_check.py: one wet roof at night, made from numbers, and the twelve A/B cases on it.

Everything here is calibration, not art: smooth shapes with known sizes, textures with a known answer (which side of a dome is lit, where
the sun of the sky image is). So a wrong picture has one reading. Nothing is downloaded. Standard library only.

  write(folder)            the files of the project: models, textures, materials, level
  CASES                    twelve cases: camera, base settings, what A and B change, what the player must report, the sequence
Engine axes: Y up, metres. A camera is {x, y, z, target x, y, z, field of view}.
"""
import json
import math
import os
import struct
import zlib

LEVEL = "Content/Levels/Tetto.nclevel"


# ---------------------------------------------------------------- files the engine reads

def png(path, w, h, pixel, channels=3):
    """pixel(x, y) -> 0..255 values, y = 0 is the top row."""
    rows = bytearray()
    for y in range(h):
        rows.append(0)
        for x in range(w):
            rows += bytes(max(0, min(255, int(v + 0.5))) for v in pixel(x, y))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[channels], 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + chunk(b"IEND", b""))


def hdr(path, w, h, radiance):
    """A Radiance picture; radiance(x, y) -> linear r, g, b."""
    out = bytearray(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n" % (h, w))
    for y in range(h):
        for x in range(w):
            c = radiance(x, y)
            m = max(c)
            if m < 1e-9:
                out += b"\0\0\0\0"
                continue
            mant, e = math.frexp(m)
            out += bytes(min(255, int(v * mant * 256 / m)) for v in c) + bytes([e + 128])
    with open(path, "wb") as f:
        f.write(out)


class Mesh:
    """Positions, normals, one UV set, triangles. Every curved part has its true normals: no facets."""

    def __init__(self):
        self.p, self.n, self.uv, self.tri = [], [], [], []

    def grid(self, f, nu, nv, uv=(1, 1), normal=None, place=None):
        """f(u, v) -> point, u and v in 0..1; the front is dP/du x dP/dv."""
        base, e = len(self.p), 1e-4
        sub = lambda a, b: [a[i] - b[i] for i in range(3)]
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu, j / nv
                self.p.append(f(u, v))
                if normal:
                    n = normal(u, v)
                else:
                    uu, vv = min(max(u, 2 * e), 1 - 2 * e), min(max(v, 2 * e), 1 - 2 * e)
                    a, b = sub(f(uu + e, vv), f(uu - e, vv)), sub(f(uu, vv + e), f(uu, vv - e))
                    n = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
                k = math.sqrt(sum(c * c for c in n)) or 1
                self.n.append([c / k for c in n])
                self.uv.append(place(u, v) if place else (u * uv[0], (1 - v) * uv[1]))
        for j in range(nv):
            for i in range(nu):
                a = base + j * (nu + 1) + i
                self.tri += [(a, a + 1, a + nu + 2), (a, a + nu + 2, a + nu + 1)]
        return self

    def ellipsoid(self, c, r, seg=48, bump=None):
        def f(u, v):
            a, b = 2 * math.pi * u, math.pi * (v - 0.5)
            d = (math.cos(b) * math.sin(a), math.sin(b), math.cos(b) * math.cos(a))
            k = 1 + (bump(d) if bump else 0)
            return [c[i] + r[i] * d[i] * k for i in range(3)]

        def n(u, v):
            a, b = 2 * math.pi * u, math.pi * (v - 0.5)
            return [math.cos(b) * math.sin(a) / r[0], math.sin(b) / r[1], math.cos(b) * math.cos(a) / r[2]]
        return self.grid(f, seg, seg // 2, normal=None if bump else n)

    def rounded_box(self, c, size, radius, steps=4):
        """steps: rows on each rounded edge, so the edges stay smooth and the flat faces cost nothing."""
        h = [x / 2 for x in size]
        r = min(radius, *h)
        arc = [r * (1 - math.cos(k / steps * math.pi / 2)) for k in range(steps + 1)]
        for axis in range(3):
            stops = [[-x + a for a in arc] + [x - a for a in reversed(arc)] for x in h]
            for sign in (1, -1):
                a, b = (axis + 1) % 3, (axis + 2) % 3
                if sign < 0:
                    a, b = b, a

                def corner(u, v, axis=axis, sign=sign, a=a, b=b, stops=stops):
                    q = [0, 0, 0]
                    q[axis] = sign * h[axis]
                    q[a], q[b] = stops[a][int(u * (2 * steps + 1) + .5)], stops[b][int(v * (2 * steps + 1) + .5)]
                    inner = [max(-(h[i] - r), min(h[i] - r, q[i])) for i in range(3)]
                    d = [q[i] - inner[i] for i in range(3)]
                    k = math.sqrt(sum(x * x for x in d))
                    # the texture by position, one tile over the face: by row it would be squeezed into the rounded edges
                    return [c[i] + inner[i] + r * d[i] / k for i in range(3)], d, (q[a] / size[a] + 0.5, 0.5 - q[b] / size[b])
                part = lambda n: lambda u, v, co=corner: co(u, v)[n]
                self.grid(part(0), 2 * steps + 1, 2 * steps + 1, normal=part(1), place=part(2))
        return self

    def blend(self, field, lo, hi, cell):
        """The surface field(p) = 0 as one smooth skin (surface nets), normals from the field: joined parts melt into each other."""
        n = [int(math.ceil((hi[i] - lo[i]) / cell)) + 1 for i in range(3)]
        at = lambda i, j, k: i + n[0] * (j + n[1] * k)
        axis = [[lo[a] + i * cell for i in range(n[a])] for a in range(3)]
        val = []
        for z in axis[2]:
            for y in axis[1]:
                i, row = 0, []
                while i < n[0]:                                           # the field is a distance: far from the skin a stride of it holds no surprise
                    v = field((axis[0][i], y, z))
                    stride = max(1, min(n[0] - i, int(abs(v) / cell) - 2))
                    row += [v] * stride
                    i += stride
                val += row
        corners = [(i, j, k) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
        edges = [(a, b) for a in range(8) for b in range(a + 1, 8) if bin(a ^ b).count("1") == 1]
        ids, e = {}, cell * 0.5
        for k in range(n[2] - 1):
            for j in range(n[1] - 1):
                for i in range(n[0] - 1):
                    v = [val[at(i + a, j + b, k + c)] for a, b, c in corners]
                    if min(v) >= 0 or max(v) < 0:
                        continue
                    cross = []
                    for a, b in edges:
                        if (v[a] < 0) != (v[b] < 0):
                            t = v[a] / (v[a] - v[b])
                            cross.append([corners[a][m] + (corners[b][m] - corners[a][m]) * t for m in range(3)])
                    p = [lo[m] + ((i, j, k)[m] + sum(c[m] for c in cross) / len(cross)) * cell for m in range(3)]
                    for _ in range(2):                                    # onto the surface itself: no steps of the grid are left
                        g = [field([p[m] + (e if m == q else 0) for m in range(3)]) - field([p[m] - (e if m == q else 0) for m in range(3)]) for q in range(3)]
                        size = math.sqrt(sum(c * c for c in g)) or 1
                        d = field(p)
                        p = [p[m] - d * 2 * e * g[m] / size / size for m in range(3)]
                    ids[(i, j, k)] = len(self.p)
                    self.p.append(p)
                    self.n.append([c / size for c in g])
                    self.uv.append((p[0] - lo[0], p[1] - lo[1]))
        for k in range(1, n[2] - 1):
            for j in range(1, n[1] - 1):
                for i in range(1, n[0] - 1):
                    a = val[at(i, j, k)]
                    for q, step in enumerate(((1, 0, 0), (0, 1, 0), (0, 0, 1))):
                        b = val[at(i + step[0], j + step[1], k + step[2])]
                        if (a < 0) == (b < 0):
                            continue
                        r, t = (q + 1) % 3, (q + 2) % 3
                        cells = []
                        for dr, dt in ((0, 0), (-1, 0), (-1, -1), (0, -1)):
                            c = [i, j, k]
                            c[r] += dr
                            c[t] += dt
                            cells.append(ids[tuple(c)])
                        if a >= 0:
                            cells.reverse()
                        self.tri += [(cells[0], cells[1], cells[2]), (cells[0], cells[2], cells[3])]
        return self

    def glb(self, path, name):
        flat = lambda rows, fmt: b"".join(struct.pack(fmt, *r) for r in rows)
        parts = [flat(self.p, "<3f"), flat(self.n, "<3f"), flat(self.uv, "<2f"), flat(self.tri, "<3I")]
        views, blob = [], b""
        for part in parts:
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(part)})
            blob += part
        lo, hi = [min(p[i] for p in self.p) for i in range(3)], [max(p[i] for p in self.p) for i in range(3)]
        doc = {"asset": {"version": "2.0", "generator": "render_scene"}, "scene": 0, "scenes": [{"nodes": [0]}],
               "nodes": [{"mesh": 0, "name": name}], "materials": [{"name": name, "pbrMetallicRoughness": {"metallicFactor": 0}}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
               "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(self.p), "type": "VEC3", "min": lo, "max": hi},
                             {"bufferView": 1, "componentType": 5126, "count": len(self.n), "type": "VEC3"},
                             {"bufferView": 2, "componentType": 5126, "count": len(self.uv), "type": "VEC2"},
                             {"bufferView": 3, "componentType": 5125, "count": 3 * len(self.tri), "type": "SCALAR"}],
               "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
        js = json.dumps(doc).encode()
        js += b" " * (-len(js) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(blob)) + struct.pack("<I4s", len(js), b"JSON") + js +
                    struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def noise(x, y, period, seed=0):
    """Smooth value noise that repeats every `period` cells (so a texture tiles)."""
    def cell(i, j):
        k = ((i % period) * 374761393 + (j % period) * 668265263 + seed * 1442695041) & 0xffffffff
        k = ((k ^ (k >> 13)) * 1274126177) & 0xffffffff
        return ((k ^ (k >> 16)) & 0xffff) / 65535
    i, j = math.floor(x), math.floor(y)
    s, t = x - i, y - j
    s, t = s * s * s * (s * (6 * s - 15) + 10), t * t * t * (t * (6 * t - 15) + 10)
    a, b = cell(i, j) + (cell(i + 1, j) - cell(i, j)) * s, cell(i, j + 1) + (cell(i + 1, j + 1) - cell(i, j + 1)) * s
    return a + (b - a) * t


# ---------------------------------------------------------------- textures with a known answer

T = 256


def tile_height(u, v):
    """Four slabs with rounded, slightly uneven grooves and grain at three scales. 0..1, repeats at 1."""
    u, v = u + 0.014 * (noise(u * 3, v * 3, 3, 21) - .5), v + 0.014 * (noise(u * 3, v * 3, 3, 22) - .5)
    groove = min(1, max(0, (0.5 - max(abs((u * 2) % 1 - 0.5), abs((v * 2) % 1 - 0.5))) / 0.05))
    groove = groove * groove * (3 - 2 * groove)
    grain = 0.16 * noise(u * 7, v * 7, 7, 4) + 0.07 * noise(u * 22, v * 22, 22, 1) + 0.03 * noise(u * 61, v * 61, 61, 2)
    return groove * (0.74 + grain)


def domes_height(u, v):
    """A dome in every quarter: the side towards the light must be bright, the other dark. This is how the green channel is checked."""
    x, y = (u * 2) % 1 - 0.5, (v * 2) % 1 - 0.5
    r = math.hypot(x, y) / 0.36
    return math.sqrt(max(0, 1 - r * r)) if r < 1 else 0


def normal_map(height, depth):
    """+Y (green up), as glTF and the engine read it. depth: height of the relief as a share of the tile."""
    def pixel(x, y):
        s = lambda i, j: height(((x + i + .5) / T) % 1, ((y + j + .5) / T) % 1)
        nx, ny = -(s(1, 0) - s(-1, 0)) * depth * T / 2, (s(0, 1) - s(0, -1)) * depth * T / 2
        k = 127.5 / math.sqrt(nx * nx + ny * ny + 1)
        return 127.5 + nx * k, 127.5 + ny * k, 127.5 + k
    return pixel


def flipped_green(pixel):
    return lambda x, y: (lambda c: (c[0], 255 - c[1], c[2]))(pixel(x, y))


def stone_color(x, y):
    u, v = (x + .5) / T, (y + .5) / T
    k = 0.62 + 0.38 * tile_height(u, v) + 0.30 * (noise(u * 5, v * 5, 5, 3) - .5)
    return 84 * k, 90 * k, 101 * k


def wet_orm(x, y):
    """R occlusion, G roughness, B metal. Three bands over the tile: dry 0.85, damp 0.40, a film of water 0.06 (still not a metal)."""
    u, v = (x + .5) / T, (y + .5) / T
    edge = 0.03 * (noise(u * 9, v * 9, 9, 5) - .5)
    band = u + edge
    s = lambda a: min(1, max(0, (band - a) / 0.05 + .5))
    rough = 0.85 + (0.40 - 0.85) * s(0.36) + (0.06 - 0.40) * s(0.67)
    return 255 * (0.55 + 0.45 * min(1, tile_height(u, v) / 0.8)), 255 * min(1, rough + 0.05 * (noise(u * 40, v * 40, 40, 6) - .5)), 0


def grade_lut(x, y):
    """16 slices of 16 x 16 (blue between the slices, red along x, green along y): cold shadows, warm lights, corals kept."""
    r, g, b = (x % 16) / 15, y / 15, (x // 16) / 15
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    s = lambda c: c + 0.55 * (c * c * (3 - 2 * c) - c)
    warm = lum * lum * (3 - 2 * lum)
    out = [s(r) + 0.13 * (warm - .35), s(g) + 0.02 * (warm - .35), s(b) + 0.15 * (.40 - warm)]
    return [255 * c for c in out]


SUN_AZIMUTH = 40.0          # degrees, the bright spot of the test sky: atan2(z, x) of its direction
SUN_ELEVATION = 28.0


def test_sky(w, h):
    """A sky with one small sun, a warm half around it and a cold one behind. The layout is the engine's: u = atan2(z, x) / 2pi + 0.5."""
    a, e = math.radians(SUN_AZIMUTH), math.radians(SUN_ELEVATION)
    sun = (math.cos(e) * math.cos(a), math.sin(e), math.cos(e) * math.sin(a))

    def at(x, y):
        az, el = ((x + .5) / w - .5) * 2 * math.pi, (0.5 - (y + .5) / h) * math.pi
        d = (math.cos(el) * math.cos(az), math.sin(el), math.cos(el) * math.sin(az))
        k = max(-1, min(1, sum(d[i] * sun[i] for i in range(3))))
        up = max(0, d[1])
        base = [0.10 + .05 * up, 0.14 + .10 * up, 0.24 + .22 * up] if d[1] > 0 else [0.05, 0.05, 0.055]
        glow = 0.9 * max(0, k) ** 6
        disc = 45.0 * math.exp((k - 1) / 0.0022)
        return [base[0] + glow + disc, base[1] + .55 * glow + .85 * disc, base[2] + .22 * glow + .6 * disc]
    return at


# ---------------------------------------------------------------- materials and level

def lua(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "nil"
    if isinstance(v, (int, float)):
        return repr(round(v, 5) if isinstance(v, float) else v)
    if isinstance(v, str):
        return '"%s"' % v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    if isinstance(v, (list, tuple)):
        return "{%s}" % ",".join(lua(x) for x in v)
    return "{%s}" % ",".join('["%s"]=%s' % (k, lua(x)) for k, x in v.items())


def noise_graph():
    """Three scales of one surface, in world space so that nothing repeats with the tile: broad damp patches, grain, fine pores.
    Colour and roughness move together (a damp patch is darker AND smoother)."""
    n = lambda i, scale, octaves, kind: ('{id=%d,def="noise.noise",x=0,y=%d,values={0,%s,2.1,0.5},'
                                         'props={noise="%s",octaves="%d",turbulence="No",range="0 to 1"}}' % (i, i * 90, scale, kind, octaves))
    rows = [n(1, 0.9, 3, "Perlin"), n(2, 8.0, 2, "Simplex"), n(3, 48.0, 1, "Value"),
            '{id=13,def="math.smoothstep",x=120,y=0,values={0.38,0.62,0}}', '{id=14,def="math.smoothstep",x=120,y=90,values={0.22,0.78,0}}',
            '{id=15,def="math.smoothstep",x=120,y=180,values={0.24,0.44,0}}',
            '{id=4,def="math.multiply",x=260,y=0,values={1,0.52}}', '{id=5,def="math.multiply",x=260,y=90,values={1,0.28}}',
            '{id=6,def="math.multiply",x=260,y=180,values={1,0.20}}', '{id=7,def="math.add",x=340,y=0,values={0,0}}',
            '{id=8,def="math.add",x=460,y=0,values={0,0}}',
            '{id=9,def="const.color",x=460,y=200,values={0.070,0.080,0.095,1}}', '{id=10,def="const.color",x=460,y=320,values={0.38,0.35,0.31,1}}',
            '{id=11,def="math.lerp",x=640,y=100,values={0,1,0.5}}', '{id=12,def="math.lerp",x=640,y=260,values={0.16,0.92,0.5}}',
            '{id=16,def="output.material",x=900,y=100,values={0.5,0.5,0,0,0,1},props={blend="Opaque",cutoff="0.5",twoSided="No",shading="Lit"}}']
    wire = lambda a, b, c, d: "{from=%d,fromPin=%d,to=%d,toPin=%d}" % (a, b, c, d)
    links = [wire(1, 1, 13, 3), wire(2, 1, 14, 3), wire(3, 1, 15, 3), wire(13, 1, 4, 1), wire(14, 1, 5, 1), wire(15, 1, 6, 1), wire(4, 1, 7, 1), wire(5, 1, 7, 2), wire(7, 1, 8, 1), wire(6, 1, 8, 2),
             wire(9, 2, 11, 1), wire(10, 2, 11, 2), wire(8, 1, 11, 3), wire(8, 1, 12, 3), wire(11, 1, 16, 1), wire(12, 1, 16, 2)]
    return "return {version=1,nodes={\n%s},\nlinks={%s},comments={}}\n" % (",\n".join(rows), ",".join(links))


STONE = dict(baseColor=[1, 1, 1], baseColorTexture="Content/Textures/pietra_c.png", roughness=1, metallic=0)
MATERIALS = {
    "pietra": dict(STONE, normalTexture="Content/Textures/pietra_n.png", ormTexture="Content/Textures/pietra_orm.png"),
    "pietra_liscia": dict(STONE, roughness=0.55, ormTexture="Content/Textures/pietra_orm.png"),
    "pietra_uniforme": dict(STONE, roughness=0.55, normalTexture="Content/Textures/pietra_n.png"),
    "tinta": dict(baseColor=[0.47, 0.48, 0.49], roughness=0.55, metallic=0),
    "rumore": dict(baseColor=[1, 1, 1], roughness=1, metallic=0, graph="Content/Materials/rumore.ncmatgraph"),
    "cupole": dict(baseColor=[0.55, 0.56, 0.58], roughness=0.6, metallic=0, normalTexture="Content/Textures/cupole_n.png"),
    "cupole_verde": dict(baseColor=[0.55, 0.56, 0.58], roughness=0.6, metallic=0, normalTexture="Content/Textures/cupole_verde_n.png"),
    "cupole_senza": dict(baseColor=[0.55, 0.56, 0.58], roughness=0.6, metallic=0),
    "mattone": dict(baseColor=[0.46, 0.27, 0.21], roughness=0.85, metallic=0),
    "malta": dict(baseColor=[0.42, 0.40, 0.38], roughness=0.95, metallic=0),
    "corallo": dict(baseColor=[0.95, 0.33, 0.24], roughness=0.5, metallic=0),
    "cromo": dict(baseColor=[0.95, 0.95, 0.95], roughness=0.03, metallic=1),
    "opaco": dict(baseColor=[0.72, 0.72, 0.72], roughness=0.95, metallic=0),
    "pelo": dict(baseColor=[0.42, 0.40, 0.42], roughness=0.8, metallic=0),
    "faro": dict(baseColor=[0.1, 0.08, 0.05], roughness=0.5, metallic=0, emissive=[4.0, 2.7, 1.3]),
    "scuro": dict(baseColor=[0.10, 0.11, 0.13], roughness=0.8, metallic=0),
}
for _m, _c, _metal in (("rame", [0.80, 0.42, 0.28], 1), ("cuoio", [0.30, 0.16, 0.09], 0), ("lana", [0.20, 0.27, 0.45], 0)):
    MATERIALS[_m] = dict(baseColor=_c, roughness=1, metallic=_metal, ormTexture="Content/Textures/%s_orm.png" % _m)
    MATERIALS[_m + "_uniforme"] = dict(baseColor=_c, roughness=0.5, metallic=_metal)
for _m, _c, _s, _t in (("pelle", [0.62, 0.42, 0.36], [0.70, 0.24, 0.15], 0.75), ("neve", [0.80, 0.84, 0.88], [0.55, 0.70, 0.85], 0.60)):
    MATERIALS[_m + "_opaca"] = dict(baseColor=_c, roughness=0.55, metallic=0)
    _map = "Content/Textures/spessore_%s.png" % {"pelle": "orecchio", "neve": "neve"}[_m]
    MATERIALS[_m + "_sss"] = dict(baseColor=_c, roughness=0.55, metallic=0, shadingModel="subsurface", sssColor=_s, thickness=_t, thicknessTexture=_map)
    MATERIALS[_m + "_profilo"] = dict(baseColor=_c, roughness=0.55, metallic=0, shadingModel="subsurfaceProfile",
                                      sssProfile={"pelle": 1, "neve": 5}[_m], thickness=_t, thicknessTexture=_map)


def band_orm(lo, hi, cells, seed):
    """A roughness map with its own scale: G from lo to hi, white occlusion, B at 1 (the metal of the material is a factor)."""
    return lambda x, y: (255, 255 * (lo + (hi - lo) * noise((x + .5) / T * cells, (y + .5) / T * cells, cells, seed)), 255)


def puddle_depth(x, z):
    """The hollow in the floor that holds the puddle: a soft irregular shape, never a rectangle."""
    a = math.atan2(z - 1.0, x)
    r = math.hypot(x / 1.55, (z - 1.0) / 1.0) * (1 + 0.10 * math.sin(3 * a + 0.6) + 0.06 * math.sin(5 * a))
    k = min(1, max(0, (1.25 - r) / 0.5))
    return -0.07 * k * k * (3 - 2 * k)


WATER_LEVEL = -0.022
PUDDLE = {"size": [4.2, 2.8], "waveHeight": 0.0, "wavelength": 1.5, "choppiness": 0, "waveSpeed": 0.4, "windDirection": 30,
          "roughness": 0.03, "refraction": 0.02, "reflection": 1, "foam": 0, "foamWidth": 0, "absorption": 0.6,
          "color": [0.55, 0.75, 0.80], "deepColor": [0.01, 0.03, 0.045], "tileSize": 8, "rings": 2, "caustics": 0, "planarReflection": False}


def melt(parts, k):
    """Union of tapered limbs (from a to b, with radii ra and rb) with a soft joint of about k metres. A list among the parts is a chain, such as a
    tail: its links share their ends, so they join without the soft joint, which would swell every link into a bead."""
    ready = []
    for part in parts:
        chain = []
        for a, b, ra, rb in part if isinstance(part, list) else [part]:
            d = [b[i] - a[i] for i in range(3)]
            chain.append((*a, *d, d[0] * d[0] + d[1] * d[1] + d[2] * d[2] or 1e-9, ra, rb - ra))
        ready.append(chain)

    def field(p):
        x, y, z = p
        d = 9.0
        for chain in ready:
            e = 9.0
            for ax, ay, az, bx, by, bz, size, ra, grow in chain:
                px, py, pz = x - ax, y - ay, z - az
                t = (px * bx + py * by + pz * bz) / size
                t = 0.0 if t < 0 else 1.0 if t > 1 else t
                px, py, pz = px - bx * t, py - by * t, pz - bz * t
                e = min(e, math.sqrt(px * px + py * py + pz * pz) - ra - grow * t)
            h = k - abs(d - e)
            d = min(d, e)
            if h > 0:
                d -= h * h / (4 * k)
        return d
    return field


def runner():
    """The stand-in of a small cat at a trot, facing +X, paws on y = 0, 0.9 m from nose to tail."""
    parts = [((-.22, .43, 0), (.18, .46, 0), .115, .125), ((.20, .49, 0), (.35, .63, 0), .092, .070), ((.39, .675, 0), (.42, .68, 0), .092, .088),
             ((.46, .655, 0), (.515, .645, 0), .045, .030)]
    for z in (1, -1):
        parts += [((.375, .745, .050 * z), (.355, .835, .068 * z), .034, .010), ((-.24, .39, .055 * z), (-.21, .27, .075 * z), .098, .055)]
        f, b = .11 * z, -.10 * z                                       # diagonal pairs, as in a trot
        parts += [((.18, .42, .07 * z), (.19 + f * .5, .23, .078 * z), .062, .038), ((.19 + f * .5, .23, .078 * z), (.18 + f, .045, .075 * z), .036, .029),
                  ((.18 + f, .036, .075 * z), (.225 + f, .034, .075 * z), .034, .030),
                  ((-.21, .27, .075 * z), (-.31 + b * .6, .16, .078 * z), .048, .032), ((-.31 + b * .6, .16, .078 * z), (-.27 + b, .045, .075 * z), .032, .028),
                  ((-.27 + b, .036, .075 * z), (-.215 + b, .034, .075 * z), .034, .030)]
    tail = [(-.32 - .40 * t, .46 + .02 * math.sin(3 * t) + .34 * t * t, .05 * math.sin(4 * t)) for t in (i / 16 for i in range(17))]
    parts.append([(tail[i], tail[i + 1], .040 - .0010 * i, .039 - .0010 * i) for i in range(16)])
    return Mesh().blend(melt(parts, .045), (-.84, -.02, -.19), (.60, .90, .19), .015)


def scarf():
    """A knitted ring round the neck and one loose end that trails: the bright note that stays readable from far."""
    c, up = (.275, .565, 0), (.68, .73, 0)
    side = (-up[1], up[0], 0)
    ring = [tuple(c[i] + .098 * (math.cos(a) * side[i] + math.sin(a) * (0, 0, 1)[i]) for i in range(3)) for a in (2 * math.pi * q / 24 for q in range(24))]
    parts = [[(ring[i], ring[(i + 1) % 24], .030, .030) for i in range(24)]]
    end = [(.20 - .40 * t, .62 + .055 * math.sin(1.9 * t) + .012 * math.sin(9 * t), .05 + .035 * math.sin(3 * t)) for t in (i / 14 for i in range(15))]
    parts.append([(end[i], end[i + 1], .026 - .0006 * i, .0254 - .0006 * i) for i in range(14)])
    return Mesh().blend(melt(parts, .03), (-.26, .40, -.17), (.44, .74, .17), .014)


def ear():
    """The outer part of a cat's ear, 0.5 m tall so that it can be judged: a leaf with a thin rim, a shallow hollow and a thick root.
    -> (field, low corner, high corner, cell)"""
    def leaf(p, shrink, forward, bottom):
        t = max(0, min(1, p[1] / .50))
        base = 1 - .16 * (1 - t) ** 3                                    # it narrows where it grows out of the head
        w, depth = (.200 * (1 - t ** 2.1) + .016) * base - shrink, (.105 * (1 - t ** 1.7) + .013) * base - shrink * .8
        w, depth = max(w, .002), max(depth, .002)
        x, z = p[0] - .035 * t * t, p[2] + .055 * t * t - forward
        around = (math.hypot(x / w, z / depth) - 1) * min(w, depth)
        return max(around, bottom - p[1], p[1] - .50 + shrink)

    def field(p):
        low = max(0, min(1, (.17 - p[1]) / .17))                         # the hollow gets shallow towards the root and ends without a step
        outside, inside = leaf(p, 0, 0, 0), leaf(p, .026, .066 + .15 * low * low, .0)
        k = .022                                                         # the soft lip where the hollow is cut out
        h = max(0, k - abs(outside + inside)) / k
        return max(outside, -inside) + h * h * k / 4
    return field, (-.25, -.03, -.20), (.27, .54, .17), .008              # facets under a centimetre: a coarse mesh has a stepped shade edge


def snow():
    """Snow settled on a ledge: low, wide, soft, flat underneath. -> as ear()"""
    heaps = [((-.16, 0, 0), (.02, .02, 0), .15, .17), ((.02, .02, 0), (.20, .0, .01), .17, .12), ((-.02, .10, -.02), (.06, .10, .01), .11, .09)]
    pile = melt(heaps, .14)
    return lambda p: max(pile(p), -p[1] - .06), (-.36, -.10, -.22), (.38, .26, .22), .011


def translucency(field, lo, hi, cell, thick):
    """The thickness of a body measured through it, front to back, as the engine wants it: white lets the light through (nothing there or a thin
    rim), black is `thick` metres or more. Laid out like the UV of blend(): metres from the low corner."""
    n, side = 48, max(hi[0] - lo[0], hi[1] - lo[1])
    step, across = side / n, 32
    dz = (hi[2] - lo[2]) / across
    rows = [[sum(max(0, min(1, .5 - field((lo[0] + (i + .5) * step, lo[1] + (j + .5) * step, lo[2] + (k + .5) * dz)) / dz)) for k in range(across)) * dz / thick
             for i in range(n)] for j in range(n)]                        # a cell on the skin counts for its share: no rings in the map

    def pixel(x, y):                                                     # a coarse measure read back smoothly
        u, v = (x + .5) / T / step - .5, (y + .5) / T / step - .5
        i, j = math.floor(u), math.floor(v)
        g = lambda a, b: rows[max(0, min(n - 1, b))][max(0, min(n - 1, a))]
        s, t = u - i, v - j
        d = min(1, (g(i, j) * (1 - s) + g(i + 1, j) * s) * (1 - t) + (g(i, j + 1) * (1 - s) + g(i + 1, j + 1) * s) * t)
        return (255 * (1 - d * d * (3 - 2 * d)),) * 3
    return pixel


def models(out):
    floor = Mesh().grid(lambda u, v: [-7 + 14 * u, puddle_depth(-7 + 14 * u, 5 - 9 * v), 5 - 9 * v], 210, 135, uv=(14, 9))
    floor.glb(os.path.join(out, "pavimento.glb"), "Pavimento")
    Mesh().rounded_box((0, 0, 0), (3.4, 0.16, 3.0), 0.03).glb(os.path.join(out, "falda.glb"), "Falda")
    wall = Mesh()
    for row in range(6):
        for i in range(-11, 12):
            jitter = noise(i * 1.7 + 31, row * 2.3 + 7, 97, 4) - .5
            wall.rounded_box((i * 0.66 + (0.33 if row % 2 else 0), 0.16 + row * 0.30, 0.03 * jitter), (0.60, 0.25, 0.34), 0.045, 2)
    wall.glb(os.path.join(out, "mattoni.glb"), "Mattoni")
    Mesh().rounded_box((0, 0.9, 0), (15.2, 1.8, 0.24), 0.02).glb(os.path.join(out, "malta.glb"), "Malta")
    Mesh().rounded_box((0, 0, 0), (1.3, 1.3, 0.10), 0.03).glb(os.path.join(out, "lastra.glb"), "Lastra")
    Mesh().ellipsoid((0, 0, 0), (1, 1, 1), 144).glb(os.path.join(out, "sfera.glb"), "Sfera")
    Mesh().blend(*ear()).glb(os.path.join(out, "orecchio.glb"), "Orecchio")
    Mesh().blend(*snow()).glb(os.path.join(out, "neve.glb"), "Neve")
    Mesh().rounded_box((0, 0, 0), (1.9, 0.12, 0.62), 0.04).glb(os.path.join(out, "mensola.glb"), "Mensola")
    Mesh().rounded_box((0, 0, 0), (0.20, 0.20, 1.3), 0.095).glb(os.path.join(out, "sbarra.glb"), "Sbarra")
    scarf().glb(os.path.join(out, "sciarpa.glb"), "Sciarpa")
    runner().glb(os.path.join(out, "corridore.glb"), "Corridore")


def textures(out):
    at = lambda n: os.path.join(out, n)
    png(at("pietra_c.png"), T, T, stone_color)
    png(at("pietra_n.png"), T, T, normal_map(tile_height, 0.016))
    png(at("pietra_orm.png"), T, T, wet_orm)
    domes = normal_map(domes_height, 0.18)
    png(at("cupole_n.png"), T, T, domes)
    png(at("cupole_verde_n.png"), T, T, flipped_green(domes))
    png(at("rame_orm.png"), T, T, band_orm(0.12, 0.75, 6, 11))
    png(at("cuoio_orm.png"), T, T, band_orm(0.30, 0.80, 18, 12))
    png(at("lana_orm.png"), T, T, band_orm(0.85, 1.0, 40, 13))
    png(at("spessore_orecchio.png"), T, T, translucency(*ear(), .14))
    png(at("spessore_neve.png"), T, T, translucency(*snow(), .34))
    png(at("tono.png"), 256, 16, grade_lut)
    hdr(at("cielo.hdr"), 768, 384, test_sky(768, 384))     # a visible sky below 768 shows its texels as squares


def level():
    e, ids = [], iter(range(1, 200))

    def add(name, kind, pos, rot=(0, 0, 0), scale=(1, 1, 1), **more):
        e.append(dict(id=next(ids), name=name, type=kind, position=list(pos), rotation=list(rot), scale=list(scale), visible=True, **more))

    def model(name, mesh, material, pos, rot=(0, 0, 0), scale=1):
        add(name, "model", pos, rot, (scale,) * 3 if isinstance(scale, (int, float)) else scale, source="Content/Models/%s.glb" % mesh,
            materials=[{"slot": 0, "source": "Content/Materials/%s.ncmat" % material}])

    def light(name, kind, pos, color, cd, rng, rot=(0, 0, 0), **more):
        add(name, "light", pos, rot, lightType=kind, color=list(color), intensity=cd, unit="cd", range=rng,
            **dict({"sourceRadius": 0.05, "castShadows": True}, **more))
    model("Pavimento", "pavimento", "pietra", (0, 0, 0))
    model("Mattoni", "mattoni", "mattone", (0, 0, -2.4))
    model("Malta", "malta", "malta", (0, 0, -2.4))
    model("Falda", "falda", "pietra", (-4.4, 0.75, 0.2), (28, 0, 0))
    model("Lastra", "lastra", "cupole", (4.6, 0.85, 0.4), (-12, 0, 0))
    for i, (n, m) in enumerate((("Pietra", "pietra"), ("Rame", "rame"), ("Cuoio", "cuoio"), ("Lana", "lana"))):
        model("Sfera" + n, "sfera", m, (3.0 + i * 0.95, 0.40, 2.4), scale=0.40)
    model("Cromata", "sfera", "cromo", (-1.0, 0.75, -0.6), scale=0.6)
    model("Opaca", "sfera", "opaco", (0.5, 0.75, -0.6), scale=0.6)
    model("Orecchio", "orecchio", "pelle_sss", (-0.45, 0.66, -0.3), scale=1.1)
    model("Neve", "neve", "neve_sss", (0.50, 0.725, -0.3), scale=1.1)
    model("Mensola", "mensola", "scuro", (0.05, 0.60, -0.3))
    model("Palla", "sfera", "corallo", (0.0, 0.75, 0.2), scale=0.26)
    model("Ostacolo", "sfera", "opaco", (0.2, 0.95, -1.0), scale=0.22)
    model("Sbarra", "sbarra", "scuro", (1.0, 1.53, -0.4))
    model("Riparo", "lastra", "scuro", (-2.2, 0.9, -0.4), (0, 90, 0))
    model("Faro", "sfera", "faro", (3.52, 1.7, -0.4), scale=0.11)
    model("Corridore", "corridore", "pelo", (0, 0, 0))
    model("Sciarpa", "sciarpa", "corallo", (0, 0, 0))
    light("Chiave", "point", (2.6, 2.6, 2.6), (1.0, 0.86, 0.70), 9, 14)
    light("Radente", "point", (3.05, 0.95, 0.72), (1.0, 0.90, 0.78), 2.2, 8, castShadows=False)
    light("Lampada", "point", (0.2, 1.05, 0.9), (1.0, 0.80, 0.55), 7, 9, sourceRadius=0.14)
    light("Controluce", "point", (0.1, 1.15, -1.35), (1.0, 0.93, 0.85), 2.4, 8)
    light("Segnale", "spot", (3.4, 1.7, -0.4), (1.0, 0.72, 0.38), 90, 14, (4, -90, 0), outerCone=13, innerCone=9, sourceRadius=0.04)
    add("Pozza", "water", (0, WATER_LEVEL, 1.0), fx=dict(PUDDLE))
    add("Camera", "camera", (0, 1.4, 5), (8, 180, 0), camera={"default": True, "fov": 45})
    return {"version": 1, "environment": {"ambient": [0, 0, 0], "clear": [0.02, 0.03, 0.05], "sun": {"enabled": True, "direction": [0.45, 0.62, 0.64],
            "color": [1, 1, 1]}}, "entities": e}


# Shared by every case, on both sides of the pair. autoFeatures = false: the quality preset only scales what a case switches on. With the
# default (true) it switches on occlusion, soft shadows, fog and temporal smoothing by itself, and an "off" picture is not off.
BASE = {"autoFeatures": False, "autoExposure": False, "exposure": 0.6, "tonemapper": "aces", "bloom": False, "aa": "taa",
        "ssao": False, "ssr": False, "dof": False, "motionBlur": False, "vignette": False, "filmGrain": False, "volumetricFog": False,
        "heightFog": False, "softShadows": True, "lightSize": 0.08, "pcssTaps": 12, "contactShadows": False, "dfShadows": False, "dfao": False, "atmosphere": False, "clouds": False,
        "aerial": 0, "nightSky": False, "environment": "Content/Textures/cielo.hdr", "skyIntensity": 0.35, "ambient": 1, "reflections": 1,
        "sunIntensity": 0, "windSpeed": 0}

# The held sample of the engine's temporal filter leaves stepped edges; moving samples cure them, steady edges take out their blink.
SWITCHES = {"NC_TAA_FIXED_SAMPLE": 0, "NC_TAA_STEADY_EDGES": 1}

ALL = ("Falda Lastra SferaPietra SferaRame SferaCuoio SferaLana Cromata Opaca Orecchio Neve Mensola Palla Ostacolo Sbarra Riparo Faro Corridore Sciarpa "
       "Chiave Radente Lampada Controluce Segnale Pozza").split()

LAMPS = ["Chiave", "Radente", "Lampada", "Controluce", "Segnale"]


def hide_but(*shown):
    return [n for n in ALL if n not in shown]


PALLA = [{"f": 0, "p": [-0.55, 0.36, -0.35]}, {"f": 6, "p": [-0.10, 0.36, -0.35]}]
LANDS = [{"f": 0, "p": [0.0, 0.55, 1.0]}, {"f": 6, "p": [0.0, -0.05, 1.0]}, {"f": 60, "p": [0.0, -0.05, 1.0]}]
RUNS = [{"f": 0, "p": [-1.6, 0, 0]}, {"f": 20, "p": [1.2, 0, 0]}, {"f": 60, "p": [1.2, 0, 0]}]
KEY_FAR = [{"f": 0, "p": [1.4, 3.6, 6.0]}]            # the key lamp further off, where it would burn the nearest things
STILL = lambda *p: [{"f": 0, "p": list(p)}]
CASES = [
    dict(id="01", name="Rumore procedurale", asked="grafo del materiale, tre scale in coordinate mondo",
         look="chiazze larghe, grana di una mano e pori fini, tutti insieme e mai ripetuti", camera=[-4.4, 1.95, 3.1, -4.4, 0.80, 0.35, 42],
         hide=hide_but("Falda", "Chiave"), a={"materials": {"Falda": "tinta"}}, b={"materials": {"Falda": "rumore"}},
         expect={"b": {"material:Falda": "rumore"}}, series=dict(count=3, stride=8), moves={"camera": [
             {"f": 0, "p": [-4.4, 1.95, 3.1, -4.4, 0.80, 0.35]}, {"f": 16, "p": [-4.25, 1.35, 1.75, -4.4, 0.85, 0.55]}]}),
    dict(id="02", name="Mappe delle normali", asked="mappa tangente +Y, luce radente da sinistra",
         look="ogni cupola è chiara a sinistra, verso la lampada, e scura a destra", camera=[4.6, 0.95, 2.1, 4.6, 0.85, 0.4, 42],
         hide=hide_but("Lastra", "Radente"), a={"materials": {"Lastra": "cupole_senza"}}, b={"materials": {"Lastra": "cupole"}},
         expect={"b": {"material:Lastra": "cupole"}}, extra={"verde_invertito": {"materials": {"Lastra": "cupole_verde"}}}),
    dict(id="03", name="Mappe di rugosità", asked="canale G della mappa ORM, spazio lineare",
         look="il riflesso: largo e rotto sul rame, a chiazze sul cuoio, assente sulla lana", camera=[4.4, 1.15, 5.35, 4.4, 0.36, 2.3, 42],
         hide=hide_but("SferaPietra", "SferaRame", "SferaCuoio", "SferaLana", "Chiave"),
         a={"materials": {"SferaPietra": "pietra_uniforme", "SferaRame": "rame_uniforme", "SferaCuoio": "cuoio_uniforme", "SferaLana": "lana_uniforme",
                          "Pavimento": "pietra_uniforme"}}, b={"materials": {"SferaPietra": "pietra"}},
         expect={"b": {"material:SferaPietra": "pietra"}}, series=dict(count=3, stride=6), moves={"Chiave": KEY_FAR, "camera": [
             {"f": 0, "p": [4.4, 1.15, 5.35, 4.4, 0.36, 2.3]}, {"f": 12, "p": [5.9, 1.05, 4.9, 4.4, 0.36, 2.3]}]}),
    dict(id="04", name="Occlusione ambientale", asked="GTAO di schermo sulla sola luce indiretta",
         look="il buio dove la palla tocca muro e pavimento, sotto le zampe e nelle fughe dei mattoni", camera=[-0.30, 0.62, 0.35, -0.38, 0.34, -1.6, 42],
         hide=hide_but("Opaca", "Corridore", "Sciarpa"), moves={"Opaca": STILL(-1.00, 0.60, -1.60), "Corridore": STILL(0.10, 0, -1.45), "Sciarpa": STILL(0.10, 0, -1.45)},
         base={"skyIntensity": 1.6}, a={"lighting": {"ssao": False}}, b={"lighting": {"ssao": {"radius": 0.8, "intensity": 1.4}, "ssaoMethod": "gtao"}},
         expect={"a": {"ssao": False}, "b": {"ssao": True}},
         extra={"campione_fermo": {"lighting": {"ssao": {"radius": 0.8, "intensity": 1.4}, "ssaoMethod": "gtao"},
                                   "switches": {"NC_TAA_FIXED_SAMPLE": 1, "NC_TAA_STEADY_EDGES": 0}}}),
    dict(id="05", name="Cielo HDRI e luce ambientale", asked="immagine HDR che illumina e si riflette",
         look="nella sfera cromata compare il sole del cielo; la sfera opaca ha un lato caldo e uno freddo", camera=[-0.25, 1.1, 2.4, -0.25, 0.72, -0.6, 42],
         hide=hide_but("Cromata", "Opaca"), base={"skyIntensity": 1.0}, a={"lighting": {"environment": False}},
         b={"lighting": {"environment": "Content/Textures/cielo.hdr"}}, expect={"a": {"environmentSource": "procedural"}, "b": {"environmentSource": "image"}},
         extra={"ruotato_90": {"lighting": {"environment": "Content/Textures/cielo.hdr", "environmentRotation": 90}}}),
    dict(id="06", name="Ombre morbide", asked="PCSS con sorgente estesa",
         look="il bordo dell'ombra sul muro: netto in A, sfumato in B, e più largo quando la palla si allontana", camera=[0.10, 1.0, 0.55, 0.10, 0.85, -2.2, 42],
         hide=hide_but("Ostacolo", "Lampada"), base={"spotResolution": 1024}, main=20, a={"lighting": {"softShadows": False}}, b={"lighting": {"softShadows": True, "lightSize": 0.18, "pcssTaps": 16}},
         expect={"a": {"softShadows": False}, "b": {"softShadows": True}}, series=dict(count=4, stride=4),
         moves={"Lampada": STILL(-1.5, 1.5, 0.6), "Ostacolo": [{"f": 0, "p": [0.05, 0.92, -1.98]}, {"f": 12, "p": [-0.50, 1.10, -0.95]}]}),
    dict(id="07", name="Riflessioni planari", asked="planarReflection della pozza",
         look="nell'acqua: in A solo un tono di cielo, in B la palla e il muro capovolti", camera=[0.0, 0.62, 3.1, 0.0, 0.12, 0.3, 42],
         hide=hide_but("Palla", "Pozza"), base={"sunIntensity": 2.2},
         a={"water": {"Pozza": {"planarReflection": False}}}, b={"water": {"Pozza": {"planarReflection": True}}}, main=14,
         extra={"solo_luci_locali": {"lighting": {"sunIntensity": 0}, "show": ["Chiave"], "water": {"Pozza": {"planarReflection": True}}}},
         expect={"a": {"water.planar": False}, "b": {"water.planar": True}}, series=dict(count=5, stride=6),
         moves={"Palla": PALLA, "camera": [{"f": 0, "p": [0.0, 0.62, 3.1, 0.0, 0.12, 0.3]}, {"f": 14, "p": [0.0, 0.62, 3.1, 0.0, 0.12, 0.3]},
                                           {"f": 24, "p": [0.0, 0.62, 3.1, 0.0, -0.75, 0.6]}]}),
    dict(id="08", name="Diffusione sotto la superficie", asked="modello Subsurface, orecchio e neve in controluce",
         look="il bordo sottile dell'orecchio e della neve si accende, la parte spessa resta scura", camera=[0.05, 1.0, 1.35, 0.05, 0.84, -0.3, 36],
         hide=hide_but("Orecchio", "Neve", "Mensola", "Controluce"), base={"spotResolution": 1024}, a={"materials": {"Orecchio": "pelle_opaca", "Neve": "neve_opaca"}},
         b={"materials": {"Orecchio": "pelle_sss", "Neve": "neve_sss"}}, expect={"b": {"material:Orecchio": "pelle_sss"}},
         extra={"profilo": {"materials": {"Orecchio": "pelle_profilo", "Neve": "neve_profilo"}}}, series=dict(count=3, stride=8),
         moves={"Controluce": [{"f": 0, "p": [0.1, 1.15, -1.35]}, {"f": 16, "p": [1.6, 1.3, 0.9]}]}),
    dict(id="09", name="Particelle", asked="schizzo all'appoggio, proporzionato alla caduta",
         look="gocce, spruzzo e velo partono dal punto dell'appoggio, non dall'aria", camera=[0.15, 0.55, 2.9, 0.1, 0.30, 1.0, 42],
         hide=hide_but("Corridore", "Sciarpa", "Pozza", "Chiave"), a={}, b={"splash": {"f": 6, "p": [0.05, WATER_LEVEL, 1.0], "strength": 1.0}},
         expect={"a": {"particleRecords": 0}, "b": {"particleRecords": ">0"}}, main=10, series=dict(count=6, stride=4),
         extra={"passo_leggero": {"splash": {"f": 6, "p": [0.05, WATER_LEVEL, 1.0], "strength": 0.35}}},
         moves={"Corridore": LANDS, "Sciarpa": LANDS}),
    dict(id="10", name="Luce volumetrica", asked="nebbia a volumi illuminata dal faro, con ombra",
         look="il fascio del faro ha corpo, e la sbarra vi scava dentro una striscia d'ombra", camera=[0.75, 1.5, 4.0, 0.75, 1.15, -0.4, 45],
         hide=hide_but("Segnale", "Faro", "Sbarra", "Riparo"), a={"lighting": {"volumetricFog": False}},
         b={"lighting": {"volumetricFog": {"density": 0.045, "height": 0, "falloff": 0.15, "anisotropy": 0.45, "distance": 14, "quality": "high"}}},
         expect={"a": {"fogActive": False}, "b": {"fogActive": True, "fogLights": ">0"}}, series=dict(count=4, stride=4),
         moves={"Sbarra": [{"f": 0, "p": [1.0, 1.53, -0.4]}, {"f": 12, "p": [1.0, 2.05, -0.4]}]}),
    dict(id="11", name="Mosso di movimento", asked="mosso su vettori di camera e oggetti",
         look="il gatto che corre lascia una scia breve, il muro dietro resta nitido", camera=[-0.45, 0.62, 2.05, -0.45, 0.45, 0.0, 42],
         hide=hide_but("Corridore", "Sciarpa", "Chiave"), a={"lighting": {"motionBlur": False}},
         b={"lighting": {"motionBlur": {"intensity": 1, "shutter": 180, "max": 5, "quality": 2}}},
         expect={"a": {"motionBlur": False}, "b": {"motionBlur": True}}, main=8, series=dict(count=4, stride=4),
         moves={"Corridore": RUNS, "Sciarpa": RUNS}),
    dict(id="12", name="Correzione del colore", asked="tabella LUT dopo la curva tonale",
         look="ombre più fredde e luci più calde; la sciarpa corallo resta corallo", camera=[0.9, 1.0, 3.3, 0.15, 0.50, -0.5, 45],
         hide=hide_but("Corridore", "Sciarpa", "Pozza", "Lampada", "Opaca", "Cromata"), a={"lighting": {"lut": False}},
         b={"lighting": {"lut": "Content/Textures/tono.png", "lutIntensity": 1}}, expect={"a": {"grade": False}, "b": {"grade": True}},
         moves={"Lampada": STILL(1.2, 1.9, 1.6)}, extra={"bianco_e_contrasto": {"lighting": {"whiteTemp": 7800, "colorContrast": 1.12, "colorSaturation": 1.05}}}),
]


for _c in CASES:                                            # the temporal filter runs on both sides of every pair, and the player must say so
    for _side in ("a", "b"):
        _c["expect"].setdefault(_side, {})["taa"] = True


def write(folder):
    for d in ("Levels", "Scripts", "Models", "Textures", "Materials"):
        os.makedirs(os.path.join(folder, "Content", d), exist_ok=True)
    at = lambda *p: os.path.join(folder, "Content", *p)
    models(at("Models"))
    textures(at("Textures"))
    for name, m in MATERIALS.items():
        with open(at("Materials", name + ".ncmat"), "w", encoding="utf-8") as f:
            f.write("return %s\n" % lua(dict(version=1, **m)))
    with open(at("Materials", "rumore.ncmatgraph"), "w", encoding="utf-8") as f:
        f.write(noise_graph())
    with open(os.path.join(folder, *LEVEL.split("/")), "w", encoding="utf-8") as f:
        f.write("return %s\n" % lua(level()))
