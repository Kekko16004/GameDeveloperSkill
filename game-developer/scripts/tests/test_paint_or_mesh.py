"""A zebra crossing of boxes is refused, a kerb or a book is not, in a .glb, in a Unity scene and by name and size."""
import contextlib
import io
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import paint_or_mesh as pm  # noqa: E402


def glb(path, boxes):
    """boxes: (name, own size, position[, scale]) with the bounds alone, as the tool reads them."""
    doc = {"asset": {"version": "2.0"}, "nodes": [], "meshes": [], "accessors": []}
    for name, size, at, *scale in boxes:
        doc["accessors"].append({"componentType": 5126, "type": "VEC3", "count": 36, "min": [-s / 2 for s in size], "max": [s / 2 for s in size]})
        doc["meshes"].append({"primitives": [{"attributes": {"POSITION": len(doc["accessors"]) - 1}}]})
        doc["nodes"].append({"name": name, "mesh": len(doc["meshes"]) - 1, "translation": at, **({"scale": scale[0]} if scale else {})})
    text = json.dumps(doc).encode()
    text += b" " * (-len(text) % 4)
    Path(path).write_bytes(struct.pack("<III", 0x46546C67, 2, 20 + len(text)) + struct.pack("<II", len(text), 0x4E4F534A) + text)


ROAD = ("road", (8, 0.2, 20), (0, -0.1, 0))


class PaintOrMesh(unittest.TestCase):
    def run_(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = pm.main([str(a) for a in args])
        return code, out.getvalue()

    def scene(self, *boxes, extra=()):
        with tempfile.TemporaryDirectory() as d:
            glb(Path(d, "s.glb"), [ROAD, *boxes])
            return self.run_(Path(d, "s.glb"), *extra)

    def test_a_zebra_crossing_of_boxes_is_refused(self):
        code, text = self.scene(("crosswalk_1", (0.5, 0.02, 3), (0, 0.01, 0)), ("striscia_pedonale", (1, 1, 1), (1, 0.01, 0), (0.5, 0.02, 3)))
        self.assertEqual(code, 1)
        self.assertIn("PAINT crosswalk_1: 20 mm thick", text)
        self.assertIn("PAINT striscia_pedonale: 20 mm", text)
        self.assertIn("decal", text)

    def test_real_things_pass(self):
        code, text = self.scene(("kerb", (0.2, 0.15, 5), (4, 0.07, 0)), ("book", (0.2, 0.01, 0.3), (0, 0.005, 0)), ("crosswalk_quad", (0.5, 0, 3), (0, 0.002, 0)),
                                ("letter_A_brass", (0.2, 0.02, 0.3), (0, 0.01, 0)), ("stainless_sheet_wall", (3, 0.05, 3), (0, 2, 0)))
        self.assertEqual((code, text), (0, "OK: no paint made of mesh\n"))

    def test_an_unnamed_sheet_on_the_ground_is_a_question(self):
        code, text = self.scene(("Cube_7", (0.5, 0.01, 3), (0, 0.005, 0)), ("Cube_8", (0.5, 0.01, 3), (0, 2, 0)))
        self.assertEqual(code, 0)
        self.assertIn("LOOK Cube_7: a sheet of 10.0 mm on road", text)
        self.assertNotIn("Cube_8", text)

    def test_a_reason_in_words(self):
        stripe = ("lane_line_1", (0.1, 0.004, 3), (0, 0.002, 0))
        self.assertEqual(self.scene(stripe)[0], 1)
        self.assertEqual(self.scene(stripe, extra=["--allow", "lane_line_*=thermoplastic seen from the ground"])[0], 0)
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.scene(stripe, extra=["--allow", "lane_line_1=ok"])

    def test_squashed_cubes_of_a_unity_scene(self):
        def thing(n, name, scale, father="0", mesh="10202"):
            return (f"--- !u!1 &{n}0\nGameObject:\n  m_Name: {name}\n--- !u!4 &{n}1\nTransform:\n  m_GameObject: {{fileID: {n}0}}\n"
                    f"  m_LocalScale: {{x: {scale[0]}, y: {scale[1]}, z: {scale[2]}}}\n  m_Father: {{fileID: {father}}}\n"
                    f"--- !u!33 &{n}2\nMeshFilter:\n  m_GameObject: {{fileID: {n}0}}\n  m_Mesh: {{fileID: {mesh}, guid: 0000000000000000e000000000000000, type: 0}}\n")
        with tempfile.TemporaryDirectory() as d:
            Path(d, "Street.unity").write_text("%YAML 1.1\n" + thing(1, "Street", (2, 1, 2), mesh="10209") + thing(2, "Zebra_1", (0.25, 0.02, 1.5), father="11") + thing(3, "Kerb", (0.2, 0.15, 5)))
            code, text = self.run_("--unity", d)
        self.assertEqual(code, 1)
        self.assertIn("PAINT Street.unity/Zebra_1: 20 mm", text)
        self.assertNotIn("Kerb", text)

    def test_what_a_relief_is_worth_in_pixels(self):
        self.assertIn("decal or material", self.run_("--depth", 0.0005, "--distance", 2)[1])
        self.assertIn("normal map", self.run_("--depth", 0.003, "--distance", 2)[1])
        self.assertIn("parallax", self.run_("--depth", 0.02, "--distance", 2)[1])

    def test_names(self):
        flat = (0.5, 0.01, 1)
        for name, say in (("parking_line_3", "paint"), ("graffiti", "paint"), ("macchia_olio", "paint"), ("crepa_muro", "paint"), ("cracker", "look"), ("texture_board", "look"), ("window_glass", None)):
            self.assertEqual(pm.verdict(name, flat), say, name)


if __name__ == "__main__":
    unittest.main()
