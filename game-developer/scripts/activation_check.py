#!/usr/bin/env python3
"""Does the skill start when it should, and stay silent when it should? A fresh model answers, this script asks and counts.

    python scripts/activation_check.py [--other PATH/TO/SKILL.md ...]     the question, to hand to a model that knows nothing else
    python scripts/activation_check.py --score answers.json               {"1": "game-developer", "2": "none", ...}

The question lists the skills as a host shows them (name and description) and the requests of data/activation.json in a fixed shuffled order.
--other adds neighbours that must win their own requests (master-modeller); without it their requests are left out. Exit 0 = every request
right, 1 = the wrong ones are listed: change the description, not the case, unless the case is unfair.
"""
import argparse
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def header(path):
    """Name and description of a SKILL.md, folded lines joined."""
    top = Path(path).read_text(encoding="utf-8").split("---")[1]
    name = re.search(r"^name:\s*(\S+)", top, re.M).group(1)
    text = re.search(r"^description:\s*(?:>-?|\|)?\s*(.*?)(?=^\S|\Z)", top, re.M | re.S).group(1)
    return name, " ".join(text.split())


def cases(names):
    rows = json.loads((HERE / "data" / "activation.json").read_text(encoding="utf-8"))["cases"]
    rows = [r for r in rows if r["want"] == "none" or r["want"] in names]
    random.Random(7).shuffle(rows)
    return {str(i): r for i, r in enumerate(rows, 1)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--other", action="append", default=[])
    ap.add_argument("--score")
    a = ap.parse_args(argv)
    skills = dict(header(p) for p in [HERE.parent / "SKILL.md", *a.other])
    rows = cases(skills)
    if a.score:
        got = json.loads(Path(a.score).read_text(encoding="utf-8"))
        wrong = [f"{i}. {r['ask']}  want {r['want']}, got {got.get(i, 'nothing')}" for i, r in rows.items() if got.get(i) != r["want"]]
        print(json.dumps({"ok": not wrong, "asked": len(rows), "right": len(rows) - len(wrong), "wrong": wrong}, ensure_ascii=False, indent=1))
        return 1 if wrong else 0
    print("You can load at most one of these skills before answering a request, or none.\n")
    print("\n".join(f"- {n}: {t}" for n, t in skills.items()))
    print("\nFor each request below, on its own and as the first message of a conversation, which one do you load? "
          "Answer with one JSON object, number to skill name or \"none\", and nothing else.\n")
    print("\n".join(f"{i}. {r['ask']}" for i, r in rows.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
