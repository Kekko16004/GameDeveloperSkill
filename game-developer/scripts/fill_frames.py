#!/usr/bin/env python3
"""Fill a take that was rendered one frame in a few, so a slow machine can still deliver a cutscene at full rate.

    python scripts/fill_frames.py takes/s7 takes_full/s7 [--check]

Reads NNNN.png (NNNN = the real frame number; the step may change along the take), estimates how the pixels move between two rendered
frames (dense optical flow) and writes every frame in between. Rendered frames are copied untouched. Finished gaps are skipped on a second
run, so it can follow a render that is still going. --check hides every rendered frame in turn, rebuilds it from its neighbours and compares:
    error        mean difference from the true frame, 0..255
    if_repeated  what the difference would be by holding the frame before
Good up to one frame in 6 for slow gestures and one in 3 for quick hands; a cut or a flash needs its own rendered frames. A lamp or a window that
goes on or off in place between two frames is no motion: there the light fades and the shape stays still, instead of being bent into the dark.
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


def switched(a, b, ab, ba, grid):
    """The motion with the lamps taken out: where the light changed and nothing moved, the pixels go along with what stands around them."""
    blur = lambda m, s: cv2.GaussianBlur(m, (0, 0), s)
    left = np.maximum(np.abs(moved(a, ba, grid) - b).max(2), np.abs(moved(b, ab, grid) - a).max(2))
    unexplained = blur(left, 3) > 20                                              # no motion turns one picture into the other here
    if unexplained.mean() < 2e-5:
        return ab, ba
    lost = np.maximum(*(np.abs(f + moved(r, f, grid)).max(2) for f, r in ((ab, ba), (ba, ab)))) > 1   # there and back does not come home
    known = blur((~lost & (blur(left, 3) < 10)).astype(np.float32), 1) > 0.99
    h, w = known.shape
    small = lambda m: cv2.resize(m, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    reach = max(6, h / 48)
    wide = lambda m: cv2.resize(blur(m, reach) + 0.01 * blur(m, 4 * reach), (w, h))   # from close by, and from further off where nothing close is known
    share = wide(small(known.astype(np.float32)))[..., None] + 1e-6
    calm = [wide(small(f * known[..., None])) / share for f in (ab, ba)]         # the motion of the surroundings, from what is known of it
    spread = np.sqrt(np.maximum(wide(small((ab ** 2).sum(2) * known)) / share[..., 0] - (calm[0] ** 2).sum(2), 0))
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
    count, label = cv2.connectedComponents(cv2.dilate((unexplained | lost).astype(np.uint8), disc))
    lamp = np.zeros(unexplained.shape, np.float32)
    for i in np.unique(label[unexplained]):
        blob = label == i
        if np.percentile(spread[blob], 75) < 0.75:                                # else its surroundings do not move as one: a limb, not a lamp
            lamp[blob] = 1
    lamp = blur(lamp, 3)[..., None]
    return [f * (1 - lamp) + c * lamp for f, c in zip((ab, ba), calm)]


def between(a, b, times):
    """The pictures at `times` (0..1) between two pictures."""
    lift = (255 * (np.arange(256) / 255) ** 0.6).astype(np.uint8)                 # night scenes: let the shadows count too
    ga, gb = (cv2.cvtColor(cv2.LUT(x, lift), cv2.COLOR_BGR2GRAY) for x in (a, b))
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    ab, ba = (cv2.GaussianBlur(dis.calc(x, y, None), (0, 0), 1.5) for x, y in ((ga, gb), (gb, ga)))
    h, w = ga.shape
    grid = np.stack(np.meshgrid(np.arange(w), np.arange(h)), -1).astype(np.float32)
    ab, ba = switched(a, b, ab, ba, grid)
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
