"""scene_passes.py: a scene is finished only with a better picture for every pass and a score at the bar."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scene_passes as sp  # noqa: E402

try:
    from PIL import Image
except ImportError:
    raise unittest.SkipTest("Pillow draws the pictures of this test")


class Climb(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = sp.main([args[0], "--scene", "roofs", "--gds", str(self.dir / ".gds"), *args[1:]])
        return code, json.loads(out.getvalue())

    def picture(self, tone, size=(64, 36)):
        p = self.dir / f"t{tone}-{size[0]}.png"
        Image.new("RGB", size, (tone, tone, tone)).save(p)
        return str(p)

    def shoot(self, step, tone, stage="after", cams=("wide", "play", "close")):
        for c in cams:
            code, r = self.run_("shot", "--pass", step, "--camera", c, "--stage", stage, "--image", self.picture(tone))
            self.assertEqual(code, 0, r)

    def close(self, step, verdict="better", judge="gd-reviewer", more=()):
        return self.run_("close", "--pass", step, "--verdict", verdict, "--weakest", "flat roofs", "--by", "gd-level-designer", "--judge", judge,
                         *more or {"materials": ("--surfaces", "flat: painted low-poly look"), "contact": ("--things", "none: a street without furniture")}.get(step, ()))

    def start(self, *more):
        code, r = self.run_("init", "--sentence", "A courier's roofs after the rain", *more)
        self.assertEqual((code, r["next"]), (0, "forms"))

    def climb(self):
        self.shoot("forms", 10, "before")
        for i, step in enumerate(sp.PASSES):
            self.shoot(step, 20 + i * 8 if step != "cost" else 20 + (i - 1) * 8)
            code, r = self.close(step)
            self.assertEqual(code, 0, r)

    def test_whole_ladder(self):
        self.start()
        self.climb()
        self.assertEqual(self.run_("check")[0], 1)
        self.assertEqual(self.run_("score", "--judge", "gd-level-designer", "--values", "4," * 9 + "4")[0], 2)      # built it
        code, r = self.run_("score", "--judge", "gd-reviewer", "--values", "4,4,4,4,4,2,4,4,4,4")
        self.assertEqual((code, r["reopen"]), (1, "light"))
        self.run_("score", "--judge", "gd-reviewer", "--values", "4,4,3,4,3,4,3,3,4,3")
        self.assertEqual(self.run_("check"), (0, {"ok": True, "problems": []}))
        self.assertEqual(self.run_("board")[0], 0)
        self.assertEqual(self.run_("reopen", "--pass", "light", "--why", "lamps without objects")[0], 0)
        code, r = self.run_("check")
        self.assertEqual((code, r["problems"][0]), (1, "light: open"))

    def test_no_closing_without_proof(self):
        self.start()
        self.assertIn("no picture after", self.close("forms")[1]["error"])
        self.shoot("forms", 30)
        self.assertIn("no picture before", self.close("forms")[1]["error"])
        self.shoot("forms", 30, "before")
        self.assertIn("same picture", self.close("forms")[1]["error"])
        self.shoot("forms", 31, "before")                                    # one grey level is noise, not work
        self.assertIn("same picture", self.close("forms")[1]["error"])
        self.shoot("forms", 10, "before")
        self.assertIn("does not judge", self.close("forms", judge="gd-level-designer")[1]["error"])
        self.assertIn("the open pass is forms", self.close("light")[1]["error"])
        self.run_("shot", "--pass", "forms", "--camera", "wide", "--image", self.picture(30, (32, 32)))
        self.assertIn("changed size", self.close("forms")[1]["error"])

    def test_two_misses_point_to_an_earlier_pass(self):
        self.start()
        self.shoot("forms", 10, "before")
        self.shoot("forms", 40)
        self.assertIn("another idea", self.close("forms", "same")[1]["do"])
        self.assertIn("earlier pass", self.close("forms", "worse")[1]["do"])
        self.assertEqual(self.run_("status")[1]["next"], "forms")

    def test_materials_are_measured(self):
        self.start()
        self.shoot("forms", 10, "before")
        for i, step in enumerate(("forms", "secondary", "contact", "materials")):
            self.shoot(step, 20 + i * 8)
            if step != "materials":
                self.close(step)
        assets = self.dir / "Assets"
        assets.mkdir()
        self.assertIn("--surfaces", self.close("materials", more=("--change", "x"))[1]["error"])
        self.assertIn("in words", self.close("materials", more=("--surfaces", "flat: yes"))[1]["error"])
        self.assertIn("no .glb and no .mat", self.close("materials", more=("--surfaces", str(assets)))[1]["error"])
        Image.effect_noise((64, 64), 60).convert("RGB").save(assets / "oak.png")
        (assets / "oak.png.meta").write_text("guid: aa11\n")
        (assets / "OakBeam.mat").write_text("    - _BaseMap:\n        m_Texture: {fileID: 2800000, guid: aa11, type: 3}\n    - _Smoothness: 0.4\n")
        self.assertIn("1 of 1 materials look like plastic", self.close("materials", more=("--surfaces", str(assets)))[1]["error"])
        self.assertIn("in words", self.close("materials", more=("--surfaces", str(assets), "--allow", "OakBeam=ok"))[1]["error"])
        self.assertEqual(self.close("materials", more=("--surfaces", str(assets), "--allow", "OakBeam*=grain cut in the mesh"))[1]["closed"], "materials")

    def test_contact_asks_whether_things_stand(self):
        from test_stand_check import RIGHT, UPSIDE_DOWN, glb
        self.start()
        self.shoot("forms", 10, "before")
        for i, step in enumerate(("forms", "secondary", "contact")):
            self.shoot(step, 20 + i * 8)
            if step != "contact":
                self.close(step)
        models = self.dir / "Models"
        models.mkdir()
        self.assertIn("--things", self.close("contact", more=("--change", "x"))[1]["error"])
        self.assertIn("in words", self.close("contact", more=("--things", "none: yes"))[1]["error"])
        self.assertIn("no .glb", self.close("contact", more=("--things", str(models)))[1]["error"])
        glb(models / "Table.glb", RIGHT)
        glb(models / "Photo.glb", UPSIDE_DOWN)
        self.assertIn("1 of 2 things would fall", self.close("contact", more=("--things", str(models)))[1]["error"])
        self.assertEqual(self.close("contact", more=("--things", str(models), "--allow", "Photo=screwed to the wall"))[1]["closed"], "contact")

    def test_cost_may_not_change_the_picture(self):
        self.start()
        self.shoot("forms", 10, "before")
        for i, step in enumerate(sp.PASSES[:-1]):
            self.shoot(step, 20 + i * 8)
            self.close(step)
        self.shoot("cost", 200)
        self.assertIn("optimisation changed", self.close("cost")[1]["error"])

    def test_init_refuses_shortcuts(self):
        self.assertEqual(self.run_("init", "--sentence", " ")[0], 2)
        self.assertEqual(self.run_("init", "--sentence", "x", "--cameras", "wide,wide,play")[0], 2)
        self.assertEqual(self.run_("init", "--sentence", "x", "--skip", "light=no time")[0], 2)
        self.start("--skip", "story=seen only from the train")
        self.assertEqual(self.run_("init", "--sentence", "again")[0], 2)
        self.assertNotIn("story", [r["pass"] for r in self.run_("status")[1]["passes"]])


if __name__ == "__main__":
    unittest.main()
