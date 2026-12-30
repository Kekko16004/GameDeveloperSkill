"""library_model.py: a downloaded GLB gets its real size, loses lights and cameras, keeps skeleton and clips."""
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import library_model as lm
from glb_extents import extents, read_glb

NM = os.environ.get("NMODELLER_BIN")


def cube(path, size=2.0, at=(5, 3, 1), extra=None):
    """A box away from the origin, with a camera and a light, and one clip."""
    h = size / 2
    pts = [(x, y, z) for x in (-h, h) for y in (-h, h) for z in (-h, h)]
    idx = [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3]
    blob = b"".join(struct.pack("<3f", *p) for p in pts) + struct.pack("<36H", *idx) + struct.pack("<2f", 0, 1) + struct.pack("<6f", *at, *at)
    g = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0, 1]}], "cameras": [{"type": "perspective", "perspective": {"yfov": 1, "znear": 0.1}}],
         "extensionsUsed": ["KHR_lights_punctual"], "extensions": {"KHR_lights_punctual": {"lights": [{"type": "point"}]}},
         "nodes": [{"mesh": 0, "translation": list(at)}, {"camera": 0, "extensions": {"KHR_lights_punctual": {"light": 0}}}],
         "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
         "animations": [{"name": "idle", "channels": [{"sampler": 0, "target": {"node": 0, "path": "translation"}}], "samplers": [{"input": 2, "output": 3}]}],
         "buffers": [{"byteLength": len(blob)}],
         "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 96}, {"buffer": 0, "byteOffset": 96, "byteLength": 72},
                         {"buffer": 0, "byteOffset": 168, "byteLength": 8}, {"buffer": 0, "byteOffset": 176, "byteLength": 24}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": 8, "type": "VEC3", "min": [-h] * 3, "max": [h] * 3},
                       {"bufferView": 1, "componentType": 5123, "count": 36, "type": "SCALAR"},
                       {"bufferView": 2, "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0], "max": [1]},
                       {"bufferView": 3, "componentType": 5126, "count": 2, "type": "VEC3"}]}
    g.update(extra or {})
    lm.write(path, g, blob)


def run(*args):
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "library_model.py"), *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])


class LibraryModel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src, self.out = (os.path.join(self.tmp.name, n) for n in ("in.glb", "exports/barrel.glb"))
        self.facts = ("--source", "polypizza", "--url", "https://example.org/m", "--licence", "CC0")

    def test_size_ground_and_ledger(self):
        cube(self.src)
        code, out = run(self.src, "--out", self.out, "--height", "1.2", *self.facts)
        self.assertEqual((code, out["ok"], out["triangles"], out["clips"]), (0, True, 12, ["idle"]), out)
        lo, hi = extents(read_glb(self.out))
        for got, want in zip(lo + hi, [-0.6, 0, -0.6, 0.6, 1.2, 0.6]):
            self.assertAlmostEqual(got, want, places=5)
        g = read_glb(self.out)
        self.assertNotIn("cameras", g)
        self.assertNotIn("KHR_lights_punctual", json.dumps(g))
        self.assertIn("| barrel | prop | polypizza https://example.org/m | CC0 |", out["ledger"])

    def test_refusals_say_what_to_do(self):
        cube(self.src, extra={"extensionsRequired": ["KHR_draco_mesh_compression"]})
        self.assertIn("plain GLB", run(self.src, "--out", self.out, "--height", "1", *self.facts)[1]["error"])
        cube(self.src, extra={"images": [{"uri": "wood.png"}]})
        self.assertIn("self-contained", run(self.src, "--out", self.out, "--height", "1", *self.facts)[1]["error"])
        cube(self.src)
        self.assertIn("--height or --size", run(self.src, "--out", self.out, *self.facts)[1]["error"])
        self.assertIn("--author", run(self.src, "--out", self.out, "--height", "1", "--source", "s", "--url", "u", "--licence", "CC-BY")[1]["error"])
        self.assertIn("skeleton or clips", run(self.src, "--out", self.out, "--height", "1", "--tris", "4", *self.facts)[1]["error"])
        with open(self.src, "wb") as f:
            f.write(b"<html>blocked</html>" * 4)
        self.assertIn("not a GLB", run(self.src, "--out", self.out, "--height", "1", *self.facts)[1]["error"])

    @unittest.skipUnless(NM and os.path.isfile(NM), "needs NMODELLER_BIN")
    def test_reduction_is_native(self):
        script = os.path.join(self.tmp.name, "ball.forma")
        with open(script, "w") as f:
            f.write("ball = sphere(1, segs=64)\n")
        subprocess.run([NM, "eval", "--scene", script, "--out", self.src], check=True, capture_output=True)
        before = lm.triangles(read_glb(self.src))
        code, out = run(self.src, "--out", self.out, "--size", "0.5", "--tris", "800", *self.facts)
        self.assertEqual(code, 0, out)
        self.assertGreater(before, 2000)
        self.assertLess(out["triangles"], before / 2)
        self.assertAlmostEqual(max(out["size_m"]), 0.5, places=3)


if __name__ == "__main__":
    unittest.main()
