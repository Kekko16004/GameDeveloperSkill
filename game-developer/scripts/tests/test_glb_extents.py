import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest

S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, S)
import glb_extents as ge  # noqa: E402
import nc_gds  # noqa: E402


def make_glb(path, gltf):
    js = json.dumps(gltf).encode("utf-8")
    js += b" " * (-len(js) % 4)
    body = struct.pack("<I4s", len(js), b"JSON") + js
    with open(path, "wb") as f:
        f.write(b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body)


def box_gltf(translation=(0, 0, 0), scale=(1, 1, 1)):
    return {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
            "nodes": [{"children": [1], "translation": [0, 1, 0]}, {"mesh": 0, "translation": list(translation), "scale": list(scale)}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
            "accessors": [{"componentType": 5126, "count": 8, "type": "VEC3", "min": [-0.5, 0, -0.1], "max": [0.5, 2.0, 0.1]}]}


class Extents(unittest.TestCase):
    def test_size_through_node_transforms(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.glb")
            make_glb(p, box_gltf(translation=(0.0, 0.0, 0.0), scale=(2, 1, 1)))
            lo, hi = ge.extents(ge.read_glb(p))
            self.assertEqual([round(hi[i] - lo[i], 6) for i in range(3)], [2.0, 2.0, 0.2])
            self.assertEqual(round(lo[1], 6), 1.0)                 # the parent node lifts the box by 1 m

    def test_a_compact_file_is_measured_in_metres(self):
        """NucleonModeller writes the places of a game file as 16-bit steps (KHR_mesh_quantization): the bounds in the file are whole numbers."""
        with tempfile.TemporaryDirectory() as d:
            p, g = os.path.join(d, "m.glb"), box_gltf(scale=(2.0479,) * 3)
            g["accessors"][0].update(componentType=5122, normalized=True, min=[-8000, 0, -1600], max=[8000, 32000, 1600])
            make_glb(p, g)
            for lo, hi in (ge.extents(ge.read_glb(p)), nc_gds.gltf_bounds(p)):
                self.assertEqual([round(hi[i] - lo[i], 3) for i in range(3)], [1.0, 2.0, 0.2])

    def test_cli_exit_code_follows_the_tolerance(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.glb")
            make_glb(p, box_gltf())
            run = lambda *a: subprocess.run([sys.executable, os.path.join(S, "glb_extents.py"), p, *a], capture_output=True, text=True)
            self.assertEqual(run("--size", "1.0", "2.0", "0.2", "--tol", "0.001").returncode, 0)
            bad = run("--size", "1.0", "2.1", "0.2", "--tol", "0.001")
            self.assertEqual(bad.returncode, 1)
            self.assertFalse(json.loads(bad.stdout)["ok"])

    def test_against_a_design_folder(self):
        with tempfile.TemporaryDirectory() as d:
            design = make_design(d)
            p = os.path.join(d, "crate.glb")
            g = box_gltf()
            g["accessors"][0].update(min=[-0.5, 0, -0.1], max=[0.5, 0.8, 0.1])      # glTF: width 1.0, height 0.8, depth 0.2
            make_glb(p, g)
            run = lambda *a: subprocess.run([sys.executable, os.path.join(S, "glb_extents.py"), p, "--design-dir", design, *a], capture_output=True, text=True)
            self.assertEqual(run().returncode, 0)
            g["accessors"][0].update(max=[0.5, 0.9, 0.1])
            make_glb(p, g)
            self.assertEqual(run().returncode, 1)


PLAN_PY = """import copy, json
from pathlib import Path
DESIGN = json.loads((Path(__file__).parent / 'crate.json').read_text())


def variant(name=None):
    d = copy.deepcopy(DESIGN)
    for k, v in (DESIGN['variants'].get(name, {}) if name else {}).items():
        a, b = k.split('.')
        d[a][b] = v
    return d


def parts(d=DESIGN):
    b = d['body']
    return [{'name': 'box', 'min': (-b['width'] / 2, -b['depth'] / 2, 0), 'max': (b['width'] / 2, b['depth'] / 2, b['height'])}]
"""


def make_design(root):
    """A design folder in master-modeller's format (numbers by path, origin strings, arbitrary) with parts(): a 1.0 x 0.2 x 0.8 m crate (z up)."""
    base = os.path.join(root, "design", "crate")
    os.makedirs(base)
    open(os.path.join(root, "design", "__init__.py"), "w").close()
    open(os.path.join(base, "__init__.py"), "w").close()
    json.dump({"about": "A crate. Metres. x right, y front, z up.", "job": "Holds loot in a corridor.", "body": {"width": 1.0, "depth": 0.2, "height": 0.8},
               "origin": {"body.height": "measured: a shipping crate"}, "arbitrary": ["body.width", "body.depth"],
               "variants": {"low": {"body.height": 0.4}}, "used_in": ["corridor"], "open_points": ["lid?"]},
              open(os.path.join(base, "crate.json"), "w"))
    open(os.path.join(base, "plan.py"), "w").write(PLAN_PY)
    return base


class Drawings(unittest.TestCase):
    def test_drawings_and_page_carry_the_designs_numbers(self):
        sys.path.insert(0, S)
        import design_draw
        import design_page
        with tempfile.TemporaryDirectory() as d:
            design = make_design(d)
            out = os.path.join(d, "out")
            files = design_draw.write(design, out, basic=True)
            self.assertEqual(len(files), 4)
            front = open(os.path.join(out, "crate_front.svg"), encoding="utf-8").read()
            side = open(os.path.join(out, "crate_side.svg"), encoding="utf-8").read()
            self.assertIn('data-part="box"', front)
            self.assertIn("1000 mm", front)      # width
            self.assertIn("800 mm", front)       # height
            self.assertIn("200 mm", side)        # depth
            page = design_page.render(design)
            self.assertIn("`body.height` | 0.8 | measured: a shipping crate", page)
            self.assertIn("`body.width` | 1.0 | arbitrary", page)
            self.assertIn("1000 x 200 x 800 mm", page)
            low = design_page.render(design, "low")
            self.assertIn("`body.height` | 0.4", low)

    def test_a_design_without_parts_is_refused_with_a_hint(self):
        sys.path.insert(0, S)
        import design_draw
        with tempfile.TemporaryDirectory() as d:
            design = make_design(d)
            src = open(os.path.join(design, "plan.py")).read().split("def parts")[0]
            open(os.path.join(design, "plan.py"), "w").write(src)
            with self.assertRaises(SystemExit) as cm:
                design_draw.write(design, os.path.join(d, "o"))
            self.assertIn("parts(", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
