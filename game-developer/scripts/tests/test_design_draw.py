"""design_draw.py uses master-modeller's blueprint.py when it is found and falls back to the basic drawing otherwise;
design_page.py embeds whichever drawing is there."""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, S)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_draw  # noqa: E402
import design_page  # noqa: E402
from test_glb_extents import make_design  # noqa: E402


def _only(folder):
    """MASTER_MODELLER = folder and no installed skill: find_blueprint looks nowhere else."""
    return mock.patch.multiple(os, environ={**os.environ, "MASTER_MODELLER": str(folder)}), \
        mock.patch.object(Path, "home", return_value=Path(folder) / "no-home")


class Route(unittest.TestCase):
    def test_a_missing_or_broken_blueprint_falls_back_to_the_basic_drawing(self):
        with tempfile.TemporaryDirectory() as d:
            design = make_design(d)
            mm = Path(d) / "mm"
            mm.mkdir()
            env, home = _only(mm)
            with env, home:
                self.assertIsNone(design_draw.find_blueprint())
                (mm / "blueprint.py").write_text("raise ImportError('no numpy')\n")
                self.assertIsNone(design_draw.find_blueprint())
                (mm / "blueprint.py").write_text("def write(*a, **k):\n    raise RuntimeError('boom')\n")
                self.assertIsNotNone(design_draw.find_blueprint())
                files = design_draw.write(design, os.path.join(d, "out"))
            self.assertEqual(sorted(Path(f).name for f in files),
                             ["crate_drawing.html", "crate_front.svg", "crate_side.svg", "crate_top.svg"])

    def test_the_blueprint_route_passes_its_options(self):
        with tempfile.TemporaryDirectory() as d:
            design = make_design(d)
            mm = Path(d) / "mm" / "scripts"
            mm.mkdir(parents=True)
            (mm / "blueprint.py").write_text("CALLS = []\ndef write(*a, **k):\n    CALLS.append((a, k))\n    return ['x']\n")
            env, home = _only(mm.parent)                     # the skill folder works as well as its scripts folder
            with env, home:
                bp = design_draw.find_blueprint()
                with mock.patch.object(design_draw, "find_blueprint", return_value=bp):
                    self.assertEqual(design_draw.write(design, "o", "low", see_through=True), ["x"])
                    self.assertEqual(len(design_draw.write(design, os.path.join(d, "b"), basic=True)), 4)
            self.assertEqual(bp.CALLS, [((design, "o"), {"style": "blueprint", "variant": "low", "see_through": True})])


@unittest.skipUnless(design_draw.find_blueprint(), "master-modeller's blueprint.py not found (set MASTER_MODELLER)")
class RealBlueprint(unittest.TestCase):
    def test_the_sheet_carries_the_designs_numbers_and_the_page_embeds_it(self):
        with tempfile.TemporaryDirectory() as d:
            design = make_design(d)
            out = os.path.join(d, ".gds", "art", "drawings", "crate")
            names = sorted(Path(f).name for f in design_draw.write(design, out))
            self.assertIn("crate_sheet.html", names)
            sheet = Path(out, "crate_sheet.svg").read_text(encoding="utf-8")
            values = {round(float(v), 6) for v in re.findall(r'data-value="([\d.]+)"', sheet)}
            self.assertTrue({1.0, 0.2, 0.8} <= values, values)          # width, depth, height
            page = os.path.join(d, ".gds", "art", "pages", "crate.md")
            self.assertEqual(design_page.main([design, page, "--no-draw"]), 0)
            self.assertIn("![crate sheet](../drawings/crate/crate_sheet.svg)", Path(page).read_text(encoding="utf-8"))


class Page(unittest.TestCase):
    def test_the_page_writes_and_embeds_the_drawing_when_none_is_there(self):
        with tempfile.TemporaryDirectory() as d:
            design = make_design(d)
            page = os.path.join(d, "pages", "crate.md")
            with mock.patch.object(design_draw, "find_blueprint", return_value=None):
                self.assertEqual(design_page.main([design, page]), 0)
            text = Path(page).read_text(encoding="utf-8")
            self.assertIn("## Drawing", text)
            self.assertIn("](../drawings/crate/crate_side.svg)", text)
            self.assertTrue(Path(d, "drawings", "crate", "crate_front.svg").is_file())
            os.remove(page)
            other = os.path.join(d, "x", "pages", "crate.md")          # its ../drawings/crate is empty
            self.assertEqual(design_page.main([design, other, "--no-draw"]), 0)
            self.assertNotIn("## Drawing", Path(other).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
