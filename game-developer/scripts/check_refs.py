#!/usr/bin/env python3
"""The skill's own text must not point at things that do not exist.

  python scripts/check_refs.py            exit 1 on a problem (one line each)

Checks (the idea is mango-gamedev's scripts/check.mjs, MIT, docs/PROVENANCE.md):
  - every relative markdown link in references/, agents/, templates/, command/ and SKILL.md resolves to a file (anchors, URLs and
    `{{...}}` / `<...>` placeholders are skipped; a link into `../../docs/` resolves from the repository parent);
  - every agent file `agents/gd-*.md` has frontmatter `name` equal to its file name, a `description` and a `model`;
  - every `"agent"` of config/phases.json is an existing agent file, and every `gd-*` named in references/specialists.md exists;
  - every `references/*.md` is named (by link or by file name) in at least one other file or in config/phases.json (an orphan
    reference is never read).
Standard library only.
"""
import json
import os
import re
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(SKILL)
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
SCAN = ("references", "agents", "templates", "command")
# references nobody names yet (found by the first run of this check); delete the entry when it is linked or removed
KNOWN_ORPHANS = {"blender-game-assets.md"}


def md_files():
    out = [os.path.join(SKILL, "SKILL.md")]
    for d in SCAN:
        for root, _, files in os.walk(os.path.join(SKILL, d)):
            out += [os.path.join(root, f) for f in files if f.endswith(".md")]
    return out


def main():
    problems = []
    linked = set()
    texts = {}
    for path in md_files():
        with open(path, encoding="utf-8", errors="replace") as f:
            texts[path] = f.read()
    for path, text in texts.items():
        rel = os.path.relpath(path, SKILL)
        for target in LINK.findall(text):
            if target.startswith(("http:", "https:", "mailto:", "#")) or "{{" in target or "<" in target:
                continue
            target = target.split("#")[0]
            if not target:
                continue
            full = os.path.normpath(os.path.join(os.path.dirname(path), target))
            if not os.path.exists(full) and target.startswith(("docs/", "../../docs/")):
                # docs/ lives at the repository root and is copied into the installed skill (skillkit.json "include")
                full = os.path.join(REPO, "docs", target.split("docs/", 1)[1])
            if not os.path.exists(full):
                problems.append(f"{rel}: link to {target} does not exist")
            else:
                linked.add(full)
    agents = os.path.join(SKILL, "agents")
    names = set()
    for f in sorted(os.listdir(agents)):
        if not (f.startswith("gd-") and f.endswith(".md")):
            continue
        names.add(f[:-3])
        head = texts[os.path.join(agents, f)].split("---")
        front = head[1] if len(head) > 2 else ""
        n = re.search(r"^name:\s*(\S+)", front, re.M)
        if not n or n.group(1) != f[:-3]:
            problems.append(f"agents/{f}: frontmatter name is not {f[:-3]}")
        for key in ("description", "model"):
            if not re.search(rf"^{key}:", front, re.M):
                problems.append(f"agents/{f}: frontmatter has no {key}")
    with open(os.path.join(SKILL, "config", "phases.json"), encoding="utf-8") as f:
        phases = json.load(f)["phases"]
    for ph, row in phases.items():
        if "agent" in row and row["agent"] not in names:
            problems.append(f"config/phases.json: phase {ph} names agent {row['agent']}, which does not exist")
    spec = texts[os.path.join(SKILL, "references", "specialists.md")]
    for n in set(re.findall(r"`(gd-[a-z-]+)`", spec)):
        if n not in names:
            problems.append(f"references/specialists.md: names {n}, which does not exist")
    with open(os.path.join(SKILL, "config", "phases.json"), encoding="utf-8") as f:
        phases_text = f.read()
    for f in sorted(os.listdir(os.path.join(SKILL, "references"))):
        full = os.path.join(SKILL, "references", f)
        if f.endswith(".md") and full not in linked:
            named = any(f in text for other, text in texts.items() if other != full) or f in phases_text
            if not named and f not in KNOWN_ORPHANS:
                problems.append(f"references/{f}: no other file names it")
    if problems:
        print("\n".join(problems))
        return 1
    print(f"ok: {len(texts)} files, {len(names)} agents, {len(phases)} phases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
