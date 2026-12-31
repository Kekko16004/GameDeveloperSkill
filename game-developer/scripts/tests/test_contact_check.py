"""contact_check.py (vendored from master-modeller, keep in sync): a floating part is found, touching and embedded parts are not.
Needs numpy and scipy: skipped without them."""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    import scipy  # noqa: F401
except ImportError:
    raise unittest.SkipTest("numpy and scipy are needed for contact_check.py")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import contact_check  # noqa: E402


def box(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], np.float32)
    f = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                  [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]], np.uint32)
    return v, f


def write_glb(path, parts, offset=None):
    """parts: {name: (V, F)}; offset moves the last node by a translation (tests the node transform)."""
    binc, bvs, accs, meshes, nodes = b"", [], [], [], []
    for i, (name, (v, f)) in enumerate(parts.items()):
        for arr, kind in ((v, "VEC3"), (f.reshape(-1), "SCALAR")):
            data = arr.tobytes()
            bvs.append({"buffer": 0, "byteOffset": len(binc), "byteLength": len(data)})
            acc = {"bufferView": len(bvs) - 1, "componentType": 5126 if kind == "VEC3" else 5125,
                   "count": len(arr), "type": kind}
            if kind == "VEC3":
                acc.update(min=v.min(0).tolist(), max=v.max(0).tolist())
            accs.append(acc)
            binc += data + b"\0" * (-len(data) % 4)
        meshes.append({"primitives": [{"attributes": {"POSITION": len(accs) - 2}, "indices": len(accs) - 1}]})
        nd = {"name": name, "mesh": i}
        if offset is not None and i == len(parts) - 1:
            nd["translation"] = list(offset)
        nodes.append(nd)
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes,
         "meshes": meshes, "accessors": accs, "bufferViews": bvs, "buffers": [{"byteLength": len(binc)}]}
    js = json.dumps(j).encode()
    js += b" " * (-len(js) % 4)
    out = b"glTF" + struct.pack("<II", 2, 12 + 8 + len(js) + 8 + len(binc))
    out += struct.pack("<I", len(js)) + b"JSON" + js + struct.pack("<I", len(binc)) + b"BIN\0" + binc
    Path(path).write_bytes(out)


class ContactCheck(unittest.TestCase):
    def run_on(self, parts, **kw):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "m.glb"
            write_glb(p, parts, **kw)
            return contact_check.check(contact_check.load_parts(str(p)), tol=0.002)

    def test_a_damaged_file_is_an_error_not_a_verdict(self):
        with tempfile.TemporaryDirectory() as t:
            good, bad = Path(t) / "m.glb", Path(t) / "bad.glb"
            write_glb(good, {"body": box((0, 0, 0), (1, 1, 1))})
            self.assertEqual(contact_check.main([str(good)]), 0)
            whole = good.read_bytes()
            for broken in (b"glTF broken", whole[:len(whole) // 2], whole[:-4], b"", b"PK" + whole[2:]):
                bad.write_bytes(broken)
                self.assertEqual(contact_check.main([str(bad)]), 2, len(broken))
            self.assertEqual(contact_check.main([str(Path(t) / "missing.glb")]), 2)

    def test_touching_and_embedded_parts_are_one_group(self):
        r = self.run_on({"body": box((0, 0, 0), (2, 1, 1)),
                         "lid": box((0.5, 0.2, 1.0), (1.5, 0.8, 1.1)),              # face on face
                         "column": box((0.9, 0.4, 0.8), (1.0, 0.5, 1.6))})          # goes into the body
        self.assertEqual(r["floating"], [])
        self.assertEqual(r["groups"], 1)

    def test_a_floating_part_is_found_with_its_gap(self):
        r = self.run_on({"body": box((0, 0, 0), (2, 1, 1)),
                         "wheel": box((0.9, 0.4, 1.08), (1.1, 0.6, 1.2))})          # 8 cm above the body
        self.assertEqual(len(r["floating"]), 1)
        f = r["floating"][0]
        self.assertEqual(f["parts"], ["wheel"])
        self.assertAlmostEqual(f["gap_m"], 0.08, delta=0.005)

    def test_node_translation_is_applied(self):
        r = self.run_on({"body": box((0, 0, 0), (2, 1, 1)), "cap": box((0, 0, 0), (0.2, 0.2, 0.2))},
                        offset=(0.5, 0.4, 1.0))                                      # moved onto the top face
        self.assertEqual(r["floating"], [])

    def test_a_ring_around_a_column_without_spokes_floats(self):
        ring = [box((x0, -0.2, 1.5), (x0 + 0.05, 0.2, 1.55)) for x0 in (-0.2, 0.15)]
        ring += [box((-0.2, y0, 1.5), (0.2, y0 + 0.05, 1.55)) for y0 in (-0.2, 0.15)]
        v = np.vstack([r[0] for r in ring])
        f = np.vstack([r[1] + 8 * i for i, r in enumerate(ring)])
        r = self.run_on({"dash": box((-0.5, -0.5, 0), (0.5, 0.5, 1.0)),
                         "column": box((-0.02, -0.02, 0.9), (0.02, 0.02, 1.6)),
                         "wheel": (v, f)})
        self.assertEqual([x["parts"] for x in r["floating"]], [["wheel"]])

    def test_the_command_line_prints_ok_and_exits_0_or_1(self):
        import subprocess
        script = str(Path(contact_check.__file__))
        with tempfile.TemporaryDirectory() as t:
            good, bad = Path(t) / "good.glb", Path(t) / "bad.glb"
            write_glb(good, {"body": box((0, 0, 0), (2, 1, 1)), "lid": box((0.5, 0.2, 1.0), (1.5, 0.8, 1.1))})
            write_glb(bad, {"body": box((0, 0, 0), (2, 1, 1)), "wheel": box((0.9, 0.4, 1.08), (1.1, 0.6, 1.2))})
            p = subprocess.run([sys.executable, script, str(good)], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stdout.strip().splitlines()[-1]), (0, "ok"))
            p = subprocess.run([sys.executable, script, str(bad)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            self.assertIn("FLOATING wheel", p.stdout)


if __name__ == "__main__":
    unittest.main()
