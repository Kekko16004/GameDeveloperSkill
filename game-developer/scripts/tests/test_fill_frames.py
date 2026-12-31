"""fill_frames.py: a ball that moves is put where it belongs, rendered frames stay untouched, a changing step is accepted."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    import cv2
    import numpy as np
    import fill_frames as f
except (ImportError, SystemExit) as e:
    raise unittest.SkipTest(f"needs OpenCV: {e}")


def picture(k):
    """A textured ball that travels two pixels per frame on a still, textured ground."""
    rng = np.random.default_rng(1)
    ground = cv2.GaussianBlur(rng.integers(20, 90, (120, 240, 3), dtype=np.uint8), (0, 0), 3)
    skin = cv2.GaussianBlur(rng.integers(90, 255, (61, 61, 3), dtype=np.uint8), (0, 0), 2)
    y, x = np.mgrid[-30:31, -30:31]
    on, at = x * x + y * y < 900, 40 + 2 * k
    spot = ground[30:91, at - 30:at + 31]
    spot[on] = skin[on]
    return ground


class Fill(unittest.TestCase):
    def take(self, d, numbers):
        for k in numbers:
            cv2.imwrite(str(Path(d) / f"{k:04d}.png"), picture(k))
        return d

    def test_the_missing_frames_are_where_they_belong(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as o:
            r = f.fill(self.take(d, (0, 3, 6, 10, 12)), o)
            self.assertEqual((r["made"], r["first"], r["last"]), (8, 0, 12))
            self.assertEqual(len(list(Path(o).glob("*.png"))), 13)
            for k in (2, 8):
                true = picture(k).astype(int)
                got = np.abs(cv2.imread(f"{o}/{k:04d}.png") - true).mean()
                held = np.abs(picture(6 if k == 8 else 0) - true).mean()
                self.assertLess(got, 0.5 * held, k)
            self.assertEqual((Path(o) / "0006.png").read_bytes(), (Path(d) / "0006.png").read_bytes())
            self.assertEqual(f.fill(d, o)["made"], 0)                            # a second run does nothing again

    def test_a_window_that_goes_dark_fades_where_it_is(self):
        def window(k, light):
            wall = cv2.GaussianBlur(np.random.default_rng(2).integers(10, 40, (160, 260, 3), dtype=np.uint8), (0, 0), 2)
            pane = np.zeros((44, 40, 3), np.float32) + (30, 120, 235)
            pane[20:24], pane[:, 18:22], pane[8:14, 6:14] = 15, 15, (120, 200, 255)
            lit = wall.astype(np.float32)
            lit[60:104, 90:130] = light * pane + (1 - light) * 12
            return cv2.warpAffine(lit, np.float32([[1, 0, 0.5 * k], [0, 1, 0]]), (260, 160), borderMode=cv2.BORDER_REPLICATE).astype(np.uint8)   # the camera drifts
        got = next(f.between(window(0, 1.0), window(4, 0.0), [0.5])).astype(int)
        true = window(2, 0.5).astype(int)
        self.assertLess(np.abs(got - true)[56:108, 86:136].mean(), 3)

    def test_check_and_too_few(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(f.main([d, "--check"]), 2)
            r = f.check(self.take(d, range(0, 16, 3)))
            self.assertTrue(r["ok"], r)


if __name__ == "__main__":
    unittest.main()
