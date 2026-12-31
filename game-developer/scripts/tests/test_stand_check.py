"""stand_check.py: a thing whose weight is not over its feet falls, and the report says which way."""
import io
import json
import math
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in (HERE.parent / "scripts", HERE.parent) if (p / "stand_check.py").is_file())))
import contact_check  # noqa: E402
import stand_check as sc  # noqa: E402

FACES = np.array([[0, 1, 2], [2, 1, 3], [4, 6, 5], [6, 7, 5], [0, 4, 1], [4, 5, 1], [2, 3, 6], [6, 3, 7], [0, 2, 4], [2, 6, 4], [1, 5, 3], [3, 5, 7]])


def turn(v, deg):
    a = math.radians(deg)
    return np.c_[v[:, 0], v[:, 1] * math.cos(a) - v[:, 2] * math.sin(a), v[:, 1] * math.sin(a) + v[:, 2] * math.cos(a)]


def box(x, y, z, at=(0, 0, 0), deg=0):
    v = np.array([[i * x / 2, k * y / 2, q * z / 2] for i in (-1, 1) for k in (-1, 1) for q in (-1, 1)], float)
    return turn(v, deg) + at, FACES


def frame(lean, strut, at):
    """A picture frame leaning by `lean` degrees with a strut behind it; the front looks at +Z, up is Y."""
    parts = {"frame": box(0.128, 0.168, 0.012, (0, 0.084, 0.006)), "strut": box(0.034, 0.135, 0.0035, at, strut)}
    return {k: (turn(v, lean), f) for k, (v, f) in parts.items()}


def glb(path, parts, normalized=False):
    blob, views, acc, meshes, nodes = b"", [], [], [], []
    for name, (v, f) in parts.items():
        size = float(np.abs(v).max())
        data = np.round(v / size * 32767).astype("<i2") if normalized else v.astype("<f4")
        rows = np.c_[data, np.zeros(len(data), "<i2")].astype("<i2") if normalized else data
        for raw, a in ((rows.tobytes(), {"componentType": 5122 if normalized else 5126, "count": len(v), "type": "VEC3", **({"normalized": True} if normalized else {})}),
                       (f.astype("<u4").tobytes(), {"componentType": 5125, "count": f.size, "type": "SCALAR"})):
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(raw), **({"byteStride": 8} if normalized and a["type"] == "VEC3" else {})})
            acc.append({**a, "bufferView": len(views) - 1})
            blob += raw + b"\0" * (-len(raw) % 4)
        meshes.append({"primitives": [{"attributes": {"POSITION": len(acc) - 2}, "indices": len(acc) - 1}]})
        nodes.append({"name": name, "mesh": len(meshes) - 1, **({"scale": [size] * 3} if normalized else {})})
    js = json.dumps({"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "accessors": acc,
                     "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + blob
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)
    return str(path)


UPSIDE_DOWN = frame(12, 26, (0, 0.064, -0.029))
RIGHT = frame(-12, 37.3, (0, 0.0727, -0.0448))
CHAIR = {"seat": box(0.4, 0.04, 0.4, (0, 0.44, 0)), "back": box(0.4, 0.5, 0.03, (0, 0.7, -0.19)),
         **{f"leg{i}": box(0.04, 0.44, 0.04, (x, 0.21, z)) for i, (x, z) in enumerate(((-.18, -.18), (.18, -.18), (-.18, .18), (.18, .18)))}}


class Stand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def run_(self, *args, module=sc):
        out = io.StringIO()
        with redirect_stdout(out):
            code = module.main([str(a) for a in args])
        return code, out.getvalue()

    def test_a_frame_with_its_strut_upside_down_falls_forward(self):
        code, said = self.run_(glb(self.dir / "f.glb", UPSIDE_DOWN))
        self.assertEqual(code, 1)
        self.assertIn("towards +Z", said)
        self.assertIn("hinged at the top", said)

    def test_the_same_frame_put_right_stands_on_both(self):
        r = sc.stand(RIGHT)
        self.assertEqual((r["state"], r["touches"]), ("stands", ["frame", "strut"]))
        self.assertGreater(r["tips_after_deg"], 5)

    def test_a_chair_stands_a_short_leg_settles_a_missing_one_falls(self):
        self.assertEqual(sc.stand(CHAIR)["state"], "stands")
        short = {**CHAIR, "leg0": box(0.04, 0.434, 0.04, (-.18, 0.213, -.18)), "leg1": box(0.04, 0.434, 0.04, (.18, 0.213, -.18))}
        r = sc.stand(short)
        self.assertEqual((r["state"], r["towards"]), ("settles", "-Z"))
        self.assertLess(r["tips_deg"], 1.5)
        self.assertEqual(sc.stand({k: v for k, v in CHAIR.items() if k not in ("leg0", "leg1")})["state"], "falls")

    def test_a_file_exported_lying_down_is_told_apart(self):
        lying = {k: (np.c_[v[:, 0], -v[:, 2], v[:, 1]], f) for k, (v, f) in RIGHT.items()}
        tall = {"pole": box(0.02, 0.02, 1.8, (0, 0, 0.95)), "base": box(0.4, 0.4, 0.05, (0, 0, 0.025))}
        code, said = self.run_(glb(self.dir / "lamp.glb", tall))
        self.assertEqual(code, 1)
        self.assertIn("export it with Y up", said)
        self.assertEqual(self.run_(self.dir / "lamp.glb", "--up", "z")[0], 0)
        self.assertEqual(sc.stand(lying, up=2)["state"], "stands")

    def test_a_chair_that_would_stand_on_its_back_is_not_called_a_bad_export(self):
        """Two legs gone: it falls, and lying on its back it would rest. The repair comes first, the export is only asked about."""
        chair = {k: v for k, v in CHAIR.items() if k not in ("leg0", "leg1")}
        r = sc.judge(chair)
        self.assertEqual(r["state"], "falls")
        said = sc.line("chair", r)
        self.assertIn("put the foot under that side", said)
        self.assertNotIn("was exported lying", said)
        self.assertTrue(r["lying"])
        self.assertIn("lying on its side?", said)

    def test_things_apart_are_judged_apart_and_parts_can_be_named(self):
        room = {**{k: (v + (2, 0, 0), f) for k, (v, f) in CHAIR.items()}, **UPSIDE_DOWN}
        code, said = self.run_(glb(self.dir / "room.glb", room))
        self.assertEqual(code, 1)
        self.assertIn("1 of 2 would fall", said)
        table = {**RIGHT, "table": box(0.6, 0.05, 0.6, (0, -0.0251, 0))}
        path = glb(self.dir / "table.glb", table)
        self.assertEqual(self.run_(path, "--stand", "frame,strut")[0], 0)
        code, said = self.run_(path, "--stand", "frame,foot")
        self.assertEqual(code, 2)
        self.assertIn("no part called foot", said)

    def test_what_is_hung_is_said_in_words(self):
        path = glb(self.dir / "f.glb", UPSIDE_DOWN)
        self.assertEqual(self.run_(path, "--fixed", "yes")[0], 2)
        self.assertEqual(self.run_(path, "--fixed", "hangs from the beam")[0], 0)

    def test_the_contact_check_says_it_without_failing(self):
        code, said = self.run_(glb(self.dir / "f.glb", UPSIDE_DOWN), "--tol", "0.02", module=contact_check)
        self.assertEqual(code, 0)
        self.assertIn("note, unless it is held", said)
        self.assertNotIn("note", self.run_(glb(self.dir / "chair.glb", CHAIR), module=contact_check)[1])

    def test_packed_vertices_are_read_at_their_size(self):
        parts = contact_check.load_parts(glb(self.dir / "q.glb", RIGHT, normalized=True))
        for name, (v, _) in RIGHT.items():
            self.assertLess(np.abs(parts[name][0] - v).max(), 1e-4)


if __name__ == "__main__":
    unittest.main()
