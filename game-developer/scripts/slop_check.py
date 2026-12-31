#!/usr/bin/env python3
"""Find the measurable signs of a generated-looking game: interface styles, default fonts, worn-out text, placeholders.

  python slop_check.py PROJECT [--json] [--path FOLDER_OR_FILE ...]

Exit 0 = nothing to fix, 1 = at least one FIX, 2 = wrong call. LOOK lines are for a person to judge and never fail.
A line the owner wants anyway: write `slop-ok: reason` on the same line, or list the rule under `slopAllow` in .gds/project.json.
The picture itself is judged by a worker (references/visual-identity.md), not here."""
import argparse
import json
import os
import re
import sys

STYLE = (".css", ".uss", ".rcss", ".scss")
PAGE = (".html", ".htm", ".uxml", ".rml")
TEXT = (".csv", ".strings", ".po", ".ftl")
MAX_BYTES = 2_000_000
SKIP = {".git", ".gds", "node_modules", "Library", "Temp", "obj", "bin", "target", "dist", "build", "Saved", "Intermediate",
        "DerivedDataCache", ".godot", "vendor", "third_party", "ThirdParty", "Packages", "PackageCache", "__pycache__", "Plugins", "addons"}
FONT = r"(?:inter|roboto|open sans|poppins|montserrat|arial|helvetica(?: neue)?|orbitron|cinzel|press start 2p|system-ui)"
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2694\u26A1\u2B50\u2728\u2764]")
WORN = [r"your (?:journey|adventure|story) (?:begins|awaits|starts)", r"welcome,? (?:brave )?(?:adventurer|traveler|traveller|hero|warrior)",
        r"embark on (?:an?|your)", r"ancient evil", r"chosen one", r"in a world where", r"unleash (?:your|the)", r"test your (?:skills|might)",
        r"il tuo viaggio (?:inizia|comincia)", r"la tua avventura (?:inizia|comincia|ti aspetta)", r"benvenut[oa],? (?:avventurier[oa]|viandante|eroe|eroina)",
        r"antico male", r"in un mondo (?:dove|in cui)", r"scatena (?:il tuo|la tua|il|la)", r"metti alla prova le tue"]
TITLE = re.compile(r"^(?:echoes|whispers|shadows|chronicles|legends?|tales?|realms?|shards?|fragments|secrets) of\b|\b(?:chronicles|odyssey|legacy|reborn|awakening|ascension|unleashed)$", re.I)

# id, level, file kinds, pattern, what to do
RULES = [
    ("placeholder-text", "FIX", "page text", r"lorem ipsum|\b(?-i:TODO|FIXME)\b|\bplaceholder\b(?!\s*[=\"'-])|\b(?:your text here|button text)\b", "replace it with the final text"),
    ("purple-gradient", "FIX", "style page", r"gradient\([^;{}]*(?:#(?:667eea|764ba2|8b5cf6|7c3aed|6366f1|a855f7|4f46e5)|\b(?:purple|violet|indigo)\b)[^;{}]*", "use the colours of IDENTITY.md"),
    ("gradient-text", "FIX", "style page", r"-webkit-text-fill-color\s*:\s*transparent|background-clip\s*:\s*text", "one solid colour: legible over any place of the level"),
    ("default-font", "FIX", "style page", r"font-family\s*:\s*[\"']?" + FONT + r"\b", "choose a type that belongs to this game and write why in IDENTITY.md"),
    ("worn-out-text", "FIX", "page text", "|".join(WORN), "say something only this game can say, or remove it"),
    ("glass-panel", "LOOK", "style page", r"backdrop-filter\s*:[^;]*blur", "is there a reason in the game's world for blurred glass?"),
    ("neon-glow", "LOOK", "style page", r"(?:box|text)-shadow\s*:\s*0(?:px)?\s+0(?:px)?\s+(?:[2-9]\d|1\d{2})px", "does the glow mean something in the game?"),
    ("inherited-opacity", "LOOK", "rmlui", r"(?<![-\w])opacity\s*:\s*0(?:\.0+)?(?![.\d])(?!.*(?:visibility\s*:\s*hidden|display\s*:\s*none))",
     "in RmlUi a child with its own opacity stays visible inside this: add visibility: hidden"),
    ("pill-everywhere", "LOOK", "style page", r"border-radius\s*:\s*(?:9{3,}px|50px|100px)", "do these shapes follow the shape rule of the game?"),
]


def kind(path):
    ext = os.path.splitext(path)[1].lower()
    return "style" if ext in STYLE else "page" if ext in PAGE else "text" if ext in TEXT else None


def files(root, paths):
    for start in paths or [root]:
        start = start if os.path.isabs(start) else os.path.join(root, start)
        if os.path.isfile(start):
            yield start
            continue
        for folder, dirs, names in os.walk(start):
            dirs[:] = sorted(d for d in dirs if d not in SKIP and not os.path.islink(os.path.join(folder, d)))
            for name in sorted(names):
                yield os.path.join(folder, name)


def allowed(root):
    try:
        with open(os.path.join(root, ".gds", "project.json"), encoding="utf-8-sig") as f:
            data = json.load(f)
        names = data.get("slopAllow") if isinstance(data, dict) else None
        return {str(n) for n in names} if isinstance(names, list) else set()
    except (OSError, ValueError):
        return set()


def check_text(rel, what, text, skip=()):
    """Findings of one file: one per rule and line."""
    out = []
    for number, line in enumerate(text.splitlines(), 1):
        if "slop-ok:" in line:
            continue
        for rule, level, kinds, pattern, fix in RULES:
            if rule in skip or not ({what, "rmlui" if rel.lower().endswith((".rml", ".rcss")) else what} & set(kinds.split())):
                continue
            m = re.search(pattern, line, re.I)
            if m:
                out.append({"rule": rule, "level": level, "file": rel, "line": number, "found": m.group(0).strip()[:80], "do": fix})
        if "emoji-icon" not in skip and what in ("page", "text"):
            m = EMOJI.search(line)
            if m:
                out.append({"rule": "emoji-icon", "level": "FIX", "file": rel, "line": number, "found": m.group(0),
                            "do": "draw the symbol in the style of the game"})
    return out


def check_title(root, skip=()):
    if "worn-out-title" in skip:
        return []
    for name in ("GDD.md", os.path.join(".gds", "GDD.md")):
        try:
            with open(os.path.join(root, name), encoding="utf-8-sig") as f:
                for number, line in enumerate(f, 1):
                    m = re.match(r"#\s+(?:GDD\s*[:\-\u2013\u2014]?\s*)?(.+)", line)
                    if m:
                        title = m.group(1).strip()
                        if TITLE.search(title):
                            return [{"rule": "worn-out-title", "level": "LOOK", "file": name.replace(os.sep, "/"), "line": number, "found": title[:80],
                                     "do": "a hundred games have this title: would a stranger remember it?"}]
                        break
        except (OSError, UnicodeDecodeError):
            continue
    return []


def check_escape(root, skip=()):
    """Nucleon: a game with its own pause screen must take Escape from the engine too, or in the player's hands Escape closes the window."""
    if "escape-closes-game" in skip:
        return []
    own, taken = None, False
    for path in files(root, None):
        if path.endswith((".ncproject", ".lua")) and os.path.getsize(path) <= MAX_BYTES:
            with open(path, encoding="utf-8-sig", errors="replace") as f:
                text = re.sub(r"--.*", "", f.read())
            taken = taken or bool(re.search(r"\bSetEscapeQuits\s*\(\s*false\s*\)", text))
            off = re.search(r"\bpauseMenu\s*=\s*false\b", text) if path.endswith(".ncproject") else None
            if off:
                own = {"rule": "escape-closes-game", "level": "FIX", "file": os.path.relpath(path, root).replace(os.sep, "/"), "line": text.count("\n", 0, off.start()) + 1,
                       "found": off.group(0), "do": "call SetEscapeQuits(false) once in onGameStart: without it Escape closes the game"}
    return [own] if own and not taken else []


def check(root, paths=None):
    skip, seen = allowed(root), 0
    found = check_title(root, skip) + check_escape(root, skip)
    for path in files(root, paths):
        what = kind(path)
        if not what:
            continue
        try:
            if os.path.getsize(path) > MAX_BYTES:
                continue
            with open(path, encoding="utf-8-sig", errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        seen += 1
        found += check_text(os.path.relpath(path, root).replace(os.sep, "/"), what, text, skip)
    return {"files": seen, "fix": sum(f["level"] == "FIX" for f in found), "look": sum(f["level"] == "LOOK" for f in found), "findings": found}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--path", action="append", help="check only this folder or file (repeatable)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.project)
    missing = [p for p in [root] + [os.path.join(root, p) for p in a.path or []] if not os.path.exists(p)]
    if missing:
        print("not found: " + ", ".join(missing), file=sys.stderr)
        return 2
    r = check(root, a.path)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        for f in r["findings"]:
            print("%-4s %s:%d  %s  \"%s\"  -> %s" % (f["level"], f["file"], f["line"], f["rule"], f["found"], f["do"]))
        print("slop: {\"files\": %d, \"fix\": %d, \"look\": %d}" % (r["files"], r["fix"], r["look"]))
        if not r["files"]:
            print("no interface or text files found: this proves nothing about the look of the game")
    return 1 if r["fix"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
