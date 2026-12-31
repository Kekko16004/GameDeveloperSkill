#!/usr/bin/env python3
"""Fill a take that was rendered one frame in a few, so a slow machine can still deliver a cutscene at full rate.

    python scripts/fill_frames.py takes/s7 takes_full/s7 [--check]

Reads NNNN.png (NNNN = the real frame number; the step may change along the take), estimates how the pixels move between two rendered
frames (dense optical flow) and writes every frame in between. Rendered frames are copied untouched. Finished gaps are skipped on a second
run, so it can follow a render that is still going. --check hides every rendered frame in turn, rebuilds it from its neighbours and compares:
    error        mean difference from the true frame, 0..255
    if_repeated  what the difference would be by holding the frame before
Good up to one frame in 6 for slow gestures and one in 3 for quick hands; a cut, a flash or a lamp that turns on needs its own rendered frames.
Exit 0 = done (with --check: error under half of if_repeated), 1 = check failed, 2 = nothing to fill. Needs numpy and opencv-python-headless.
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError:
    raise SystemExit("fill_frames.py needs OpenCV: python -m pip install numpy opencv-python-headless") from None


def number(p):
    return int(re.search(r"(\d+)$", p.stem).group(1))


def frames(folder):
    return sorted((p for p in Path(folder).glob("*.png") if re.search(r"\d+$", p.stem)), key=number)


def moved(image, flow, grid):
    at = (grid + flow).astype(np.float32)
    return cv2.remap(image, at[..., 0], at[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)


def between(a, b, times):
    """The pictures at `times` (0..1) between two pictures."""
    lift = (255 * (np.arange(256) / 255) ** 0.6).astype(np.uint8)                 # night scenes: let the shadows count too
    ga, gb = (cv2.cvtColor(cv2.LUT(x, lift), cv2.COLOR_BGR2GRAY) for x in (a, b))
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    ab, ba = (cv2.GaussianBlur(dis.calc(x, y, None), (0, 0), 1.5) for x, y in ((ga, gb), (gb, ga)))
    h, w = ga.shape
    grid = np.stack(np.meshgrid(np.arange(w), np.arange(h)), -1).astype(np.float32)
    for t in times:
        from_a = moved(a, t * t * ba - (1 - t) * t * ab, grid)
        from_b = moved(b, (1 - t) ** 2 * ab - t * (1 - t) * ba, grid)
        yield ((1 - t) * from_a + t * from_b).clip(0, 255).astype(np.uint8)


def fill(src, dst):
    have, made = frames(src), 0
    if len(have) < 2:
        return None
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for a, b in zip(have, have[1:]):
        na, nb = number(a), number(b)
        out = [dst / f"{k:04d}.png" for k in range(na + 1, nb)]
        newest = max(a.stat().st_mtime, b.stat().st_mtime)
        if out and not all(p.exists() and p.stat().st_mtime > newest for p in out):
            for p, im in zip(out, between(cv2.imread(str(a)), cv2.imread(str(b)), [(k - na) / (nb - na) for k in range(na + 1, nb)])):
                cv2.imwrite(str(p), im)
                made += 1
    for p in have:
        shutil.copy(p, dst / f"{number(p):04d}.png")
    return {"ok": True, "rendered": len(have), "made": made, "first": number(have[0]), "last": number(have[-1])}


def check(src):
    have = frames(src)
    if len(have) < 3:
        return None
    err, held = [], []
    for a, m, b in zip(have, have[1:], have[2:]):
        ia, im, ib = (cv2.imread(str(p)) for p in (a, m, b))
        guess = next(between(ia, ib, [(number(m) - number(a)) / (number(b) - number(a))]))
        err.append(float(np.abs(guess.astype(int) - im).mean()))
        held.append(float(np.abs(ia.astype(int) - im).mean()))
    worst = int(np.argmax(err))
    e, h = sum(err) / len(err), sum(held) / len(held)
    return {"ok": e <= 0.5 * h or e < 0.3, "error": round(e, 2), "if_repeated": round(h, 2), "worst_frame": number(have[worst + 1]), "worst_error": round(err[worst], 2)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("take")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if not a.check and not a.out:
        ap.error("name the folder for the full take, or use --check")
    r = check(a.take) if a.check else fill(a.take, a.out)
    print(json.dumps(r or {"ok": False, "error": "too few numbered PNG frames in " + a.take}))
    return 2 if r is None else 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
