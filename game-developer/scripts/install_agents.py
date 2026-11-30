#!/usr/bin/env python3
"""Install the game specialists (SKILL/agents/gd-*.md) into a game project's .claude/agents/ (references/specialists.md).

  python install_agents.py --project PROJECT            copy new / changed agents, {{SKILL}} replaced by this skill folder
  python install_agents.py --project PROJECT --check    exit 1 when an agent is missing or out of date (nothing written)
  python install_agents.py --project PROJECT --force    also replace agents the owner edited in the project
  python install_agents.py --project PROJECT --dest DIR another agents folder (default PROJECT/.claude/agents)

A file in the project that differs from what this script wrote last time was edited by someone: it is kept (skipped) unless --force.
The hashes of what was written are in DEST/.game-developer-agents.json. One JSON object on stdout. Standard library only.
"""
import argparse
import hashlib
import json
import os
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(SKILL, "agents")
STATE = ".game-developer-agents.json"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def render(path, skill=SKILL):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return text.replace("{{SKILL}}", skill.replace("\\", "/"))


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def plan(dest, force=False, source=SOURCE, skill=SKILL):
    """[(name, action, text)] with action new | update | same | edited (kept) | replace-edited (force)."""
    try:
        state = json.load(open(os.path.join(dest, STATE), encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    out = []
    for name in sorted(os.listdir(source)):
        if not (name.startswith("gd-") and name.endswith(".md")):
            continue
        text = render(os.path.join(source, name), skill)
        have = read(os.path.join(dest, name))
        if have is None:
            out.append((name, "new", text))
        elif have == text:
            out.append((name, "same", text))
        elif state.get(name) != sha(have):
            # not what we wrote last time (or never written by us): someone edited it
            out.append((name, "replace-edited" if force else "edited", text))
        else:
            out.append((name, "update", text))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--dest")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    dest = os.path.abspath(a.dest or os.path.join(a.project, ".claude", "agents"))
    if not os.path.isdir(a.project):
        print(json.dumps({"ok": False, "error": "project folder not found: %s" % a.project}))
        return 2
    rows = plan(dest, a.force)
    res = {"ok": True, "dest": dest, "new": [], "updated": [], "unchanged": [], "kept_edited": []}
    key = {"new": "new", "update": "updated", "same": "unchanged", "edited": "kept_edited", "replace-edited": "updated"}
    for name, action, _ in rows:
        res[key[action]].append(name)
    if a.check:
        res["ok"] = not (res["new"] or res["updated"])
        print(json.dumps(res))
        return 0 if res["ok"] else 1
    os.makedirs(dest, exist_ok=True)
    try:
        state = json.load(open(os.path.join(dest, STATE), encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    for name, action, text in rows:
        if action in ("new", "update", "replace-edited"):
            with open(os.path.join(dest, name), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            state[name] = sha(text)
        elif action == "same":
            state[name] = sha(text)
    with open(os.path.join(dest, STATE), "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1, sort_keys=True)
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
