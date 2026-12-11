#!/usr/bin/env python3
"""Dimensioned 2D drawings of a design, written by script from the design's own data (references/structured-assets.md, step 5).

  python design_draw.py design/<thing> OUT_FOLDER [--variant NAME] [--module plan] [--style blueprint|variant] [--see-through] [--basic]

When master-modeller's `scripts/blueprint.py` can be found (env MASTER_MODELLER = the skill folder or its scripts folder, else
~/.claude/skills/master-modeller/scripts), the drawings are its technical sheet: exact projections of each part's shape (fillets,
cylinders, wheels, extrusions, tubes), hidden lines, chain and overall dimensions, labels, title block; writes <thing>_side.svg,
_front.svg, _top.svg, <thing>_sheet.html and <thing>_sheet.svg (`--style variant --variant a,b` writes <thing>_variants.html).
Without it, or with `--basic`, the plain boxes below.

`design/<thing>/plan.py` follows master-modeller's template (templates/design/chair): `DESIGN`, optionally `variant(name)`, and, for the
drawings, one more function:

    def parts(d=DESIGN):  ->  [{"name": "seat", "min": (x, y, z), "max": (x, y, z)}, ...]     metres, the design's frame

Frame as in master-modeller: x to the right, y to the front, z up. Front, side and top views are computed from that one list, so they
agree; each carries the overall measures and a scale bar. The basic drawing writes <thing>_front.svg, _side.svg, _top.svg and
<thing>_drawing.html (SVG text only, no dependencies). Adapted from mango-gamedev's drawing scripts (MIT).
"""
import argparse
import importlib.util
import os
import sys
from pathlib import Path

PX = 260          # pixels per metre
PAD = 70
VIEWS = {"front": ((0, 2), "front (x right, z up)"), "side": ((1, 2), "side (y front, z up)"), "top": ((0, 1), "top (x right, y front)")}


def load_plan(design_dir, module="plan"):
    """Import <design_dir>/<module>.py as a package member so that its relative imports work."""
    design_dir = Path(design_dir).resolve()
    top = design_dir.parent.name
    mine = lambda: [m for m in sys.modules if m == top or m.startswith(top + ".")]
    saved = {m: sys.modules.pop(m) for m in mine()}               # another folder's `design` package must not shadow this one
    sys.path.insert(0, str(design_dir.parent.parent))             # the folder that holds design/
    try:
        pkg = "%s.%s" % (top, design_dir.name)
        return importlib.import_module("%s.%s" % (pkg, module))
    except ImportError:
        spec = importlib.util.spec_from_file_location("_design_plan", design_dir / (module + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.path.pop(0)
        for m in mine():                                           # ...nor this one the caller's, afterwards
            del sys.modules[m]
        sys.modules.update(saved)


def find_blueprint():
    """master-modeller's blueprint module, or None when it cannot be found or loaded (numpy missing, an old copy)."""
    places = []
    env = os.environ.get("MASTER_MODELLER")
    if env:
        places += [Path(env), Path(env) / "scripts"]
    places.append(Path.home() / ".claude" / "skills" / "master-modeller" / "scripts")
    for folder in places:
        f = folder / "blueprint.py"
        if not f.is_file():
            continue
        spec = importlib.util.spec_from_file_location("mm_blueprint", f)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception:                                          # noqa: BLE001 - any failure means: use the basic drawing
            continue
        if hasattr(mod, "write"):
            return mod
    return None


def get_parts(plan, variant=None):
    if not hasattr(plan, "parts"):
        raise SystemExit("plan.py has no parts(d=DESIGN): add it (a list of {name, min, max} boxes in metres) so that drawings and the model check can read the shape")
    if variant:
        return plan.parts(plan.variant(variant))
    return plan.parts()


def extents(parts):
    lo = tuple(min(p["min"][i] for p in parts) for i in range(3))
    hi = tuple(max(p["max"][i] for p in parts) for i in range(3))
    return lo, hi


def overall_glb_frame(parts, frame="zup"):
    """(width, height, depth) in glTF axes (x right, y up, z toward the viewer) from the design's boxes: zup = x right, y front, z up."""
    lo, hi = extents(parts)
    size = [hi[i] - lo[i] for i in range(3)]
    return (size[0], size[2], size[1]) if frame == "zup" else tuple(size)


def _fmt(m):
    return "%.0f mm" % round(m * 1000)


def view(parts, axes, title):
    ax, ay = axes
    lo, hi = extents(parts)
    wm, hm = hi[ax] - lo[ax], hi[ay] - lo[ay]
    width, height = int(wm * PX + 2 * PAD), int(hm * PX + 2 * PAD + 30)
    sx = lambda v: PAD + (v - lo[ax]) * PX
    sy = lambda v: PAD + (hi[ay] - v) * PX
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="monospace" font-size="12">' % (width, height, width, height),
           '<rect width="100%%" height="100%%" fill="#fff"/><text x="10" y="18" font-weight="bold">%s</text>' % title]
    for p in parts:
        x0, x1, y0, y1 = sx(p["min"][ax]), sx(p["max"][ax]), sy(p["max"][ay]), sy(p["min"][ay])
        out.append('<rect data-part="%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#d9d9d9" stroke="#222" stroke-width="1.5"/>' % (p["name"], x0, y0, x1 - x0, y1 - y0))
        out.append('<text x="%.1f" y="%.1f" fill="#555" font-size="10">%s</text>' % (x0 + 3, y0 + 12, p["name"]))
    by = sy(lo[ay]) + 22
    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#c00"/><text x="%.1f" y="%.1f" fill="#c00" text-anchor="middle">%s</text>' % (sx(lo[ax]), by, sx(hi[ax]), by, (sx(lo[ax]) + sx(hi[ax])) / 2, by + 14, _fmt(wm)))
    lx = sx(lo[ax]) - 22
    mid = (sy(hi[ay]) + sy(lo[ay])) / 2
    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#c00"/><text x="%.1f" y="%.1f" fill="#c00" transform="rotate(-90 %.1f %.1f)" text-anchor="middle">%s</text>' % (lx, sy(hi[ay]), lx, sy(lo[ay]), lx - 6, mid, lx - 6, mid, _fmt(hm)))
    out.append('<line x1="10" y1="%d" x2="%d" y2="%d" stroke="#000" stroke-width="3"/><text x="%d" y="%d">scale bar 0.5 m</text>' % (height - 12, 10 + PX // 2, height - 12, 16 + PX // 2, height - 8))
    out.append("</svg>")
    return "\n".join(out)


def write(design_dir, out_folder, variant=None, module="plan", basic=False, style="blueprint", see_through=False):
    bp = None if basic or module != "plan" else find_blueprint()
    if bp is not None:
        try:
            return bp.write(design_dir, out_folder, style=style, variant=variant, see_through=see_through)
        except SystemExit:
            raise
        except Exception as e:                                     # noqa: BLE001
            print("blueprint.py failed (%s: %s); writing the basic drawing" % (type(e).__name__, e), file=sys.stderr)
    return write_basic(design_dir, out_folder, variant, module)


def write_basic(design_dir, out_folder, variant=None, module="plan"):
    plan = load_plan(design_dir, module)
    parts = get_parts(plan, variant)
    name = Path(design_dir).resolve().name
    out = Path(out_folder)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for key, (axes, title) in VIEWS.items():
        path = out / ("%s_%s.svg" % (name, key))
        path.write_text(view(parts, axes, "%s %s" % (name, title)), encoding="utf-8")
        written.append(str(path))
    page = out / ("%s_drawing.html" % name)
    body = "\n".join("<div>%s</div>" % Path(p).read_text(encoding="utf-8") for p in written)
    page.write_text("<!doctype html><meta charset=utf-8><title>%s</title><body style='margin:12px;background:#fff'>%s</body>" % (name, body), encoding="utf-8")
    written.append(str(page))
    return written


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("design_dir")
    ap.add_argument("out")
    ap.add_argument("--variant")
    ap.add_argument("--module", default="plan")
    ap.add_argument("--style", choices=("blueprint", "variant"), default="blueprint",
                    help="blueprint: the technical sheet; variant: one page with the variants side by side")
    ap.add_argument("--see-through", action="store_true", help="the shell translucent in the side view (vehicles)")
    ap.add_argument("--basic", action="store_true", help="the plain box drawing even when blueprint.py is found")
    a = ap.parse_args(argv)
    for p in write(a.design_dir, a.out, a.variant, a.module, a.basic, a.style, a.see_through):
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
