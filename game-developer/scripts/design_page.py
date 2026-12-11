#!/usr/bin/env python3
"""The asset's page, written by script from its design (references/structured-assets.md, step 9): what it is for, the measures with where
each comes from, joints, variants, parts, the open points at the end. Present tense, no history; it cannot disagree with the design
because it reads it.

  python design_page.py design/<thing> OUT.md [--variant NAME]

Reads `design/<thing>/<thing>.json` (master-modeller's format: numbers by dotted path, `origin` strings, `arbitrary`, `joints`,
`variants`, optional `used_in`, `open_points`, `materials`) and, when plan.py has `parts()`, the overall size and the parts.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import design_draw as dd  # noqa: E402

SKIP = {"about", "job", "origin", "arbitrary", "joints", "variants", "used_in", "open_points", "materials"}


def numbers(node, prefix=""):
    if isinstance(node, bool):
        return
    if isinstance(node, (int, float)):
        yield prefix, node
    elif isinstance(node, dict):
        for k, v in node.items():
            if not prefix and k in SKIP:
                continue
            yield from numbers(v, prefix + "." + k if prefix else k)


def render(design_dir, variant=None):
    d_dir = Path(design_dir).resolve()
    data = json.loads((d_dir / (d_dir.name + ".json")).read_text(encoding="utf-8"))
    plan = dd.load_plan(d_dir)
    if variant:
        data = plan.variant(variant)
    arb = set(data.get("arbitrary", []))
    origin = data.get("origin", {})
    out = ["# %s" % d_dir.name, "", data.get("about", ""), "", "## What it is for", "", data.get("job", ""), ""]
    if hasattr(plan, "parts"):
        parts = dd.get_parts(plan, variant)
        lo, hi = dd.extents(parts)
        out += ["## Overall", "", "%.0f x %.0f x %.0f mm (x, y, z)." % tuple((hi[i] - lo[i]) * 1000 for i in range(3)), ""]
    out += ["## Measures", "", "| Measure | Value | Origin |", "|---|---|---|"]
    for path, v in numbers(data):
        out.append("| `%s` | %s | %s |" % (path, v, "arbitrary" if path in arb else origin.get(path, "(no origin)")))
    if data.get("joints"):
        out += ["", "## Joints", "", "| Joint | Part | Axis | Travel | Driven by |", "|---|---|---|---|---|"]
        for j in data["joints"]:
            out.append("| %s | %s | %s | %s to %s %s | %s |" % (j["name"], j.get("part", ""), j["axis"], j["min"], j["max"], j.get("unit", ""), j.get("drives", "")))
    if data.get("variants"):
        out += ["", "## Variants", ""] + ["- `%s`: %s" % (n, ", ".join("%s = %s" % kv for kv in o.items())) for n, o in data["variants"].items()]
    if hasattr(plan, "parts"):
        out += ["", "## Parts", "", "| Part | From | To |", "|---|---|---|"]
        for p in parts:
            out.append("| %s | %s | %s |" % (p["name"], tuple(round(c, 3) for c in p["min"]), tuple(round(c, 3) for c in p["max"])))
    if data.get("materials"):
        out += ["", "## Materials", ""] + ["- %s: %s" % kv for kv in data["materials"].items()]
    if data.get("used_in"):
        out += ["", "## Where it is used", ""] + ["- %s" % u for u in data["used_in"]]
    if data.get("open_points"):
        out += ["", "## Open points", ""] + ["- %s" % o for o in data["open_points"]]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("design_dir")
    ap.add_argument("out")
    ap.add_argument("--variant")
    a = ap.parse_args(argv)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(render(a.design_dir, a.variant), encoding="utf-8")
    print(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
