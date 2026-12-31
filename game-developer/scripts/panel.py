#!/usr/bin/env python3
"""Local web panel of a game project: what is running, what comes next, media, performance, launch.

  python panel.py [--project DIR] [--port N]     serve on 127.0.0.1 only, print the URL
  python panel.py --project DIR --heartbeat [S]  parent: mark Claude as listening (once, or every 30 s for S seconds)
  python panel.py --project DIR --drain          parent: print and empty the command queue, one JSON per line
  python panel.py --project DIR --ensure [--open]  parent: start the panel in the background unless this project's is
                                                 already running, print its URL (--open: the browser, first start only)
  python panel.py --project DIR --stop           stop the background panel of this project

Standard library only. Every value is read from the project on each request; nothing is stored.
The server writes one file only, .gds/panel-commands.jsonl, and only while the parent is listening.
It never executes a command: the parent reads the queue and decides. See references/panel.md.
"""
import argparse
import hashlib
import json
import mimetypes
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from urllib.request import urlopen

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "..", "templates", "panel", "index.html")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gds_paths as gp  # noqa: E402  (.gds/ working folder; old root folders are still read)
import direction as dr  # noqa: E402  (who decides what, open questions, brief)
import showcase as sc  # noqa: E402  (the first screen: shot, journey, models)

HEARTBEAT = os.path.join(".gds", "panel-listening")
QUEUE = os.path.join(".gds", "panel-commands.jsonl")
RUNNING = os.path.join(".gds", "panel.json")   # {pid, port, url}: written by the server, read by --ensure
STALE_SECONDS = 120
MEDIA_ROOTS = (os.path.join(".gds", "screenshots"), os.path.join(".gds", "captures"), os.path.join(".gds", "screens"),
               "screenshots", "captures", os.path.join("docs", "screens"))   # .gds first, then the folders of old projects
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
LAUNCH_PAGES = ("STATUS.html", "REPORT.html")
LAUNCH_SKILL = "game-launch-strategist"
MEDIA_LIMIT = 2000      # newest images sent to the page; the total is reported
LINT_MAX_BYTES = 1 << 20  # a lint JSON larger than this is skipped, not parsed
DAY = 86400
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
TYPES = (  # guessed from file names; the page says so
    ("Weapons", r"wpn|weapon|gun|rifle|pistol|sword|grip|recoil"),
    ("UI", r"ui|hud|menu|screen|settings|pause"),
    ("Effects", r"fx|vfx|impact|muzzle|particle|explosion"),
    ("Environment", r"look|world|level|env|terrain|hall|map|scene|greybox|lane|room|building"),
    ("Characters", r"char|hero|enemy|npc|arms|body|anim"),
    ("Tests", r"test|batch|gate|smoke|bench|playtest|probe"),
)


_CACHE, _CACHE_LOCK = {}, threading.Lock()


def read(path):
    """File text, cached by (mtime, size): the page polls every 15 s and most files do not change in between."""
    try:
        st = os.stat(path)
        key = (st.st_mtime_ns, st.st_size)
        with _CACHE_LOCK:
            hit = _CACHE.get(path)
        if hit and hit[0] == key:
            return hit[1]
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return ""
    with _CACHE_LOCK:
        if len(_CACHE) > 5000:
            _CACHE.clear()
        _CACHE[path] = (key, text)
    return text


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0


def when(t):
    """A file time for display: HH:MM today, else day month HH:MM."""
    if not t:
        return ""
    a, b = time.localtime(t), time.localtime()
    hm = time.strftime("%H:%M", a)
    return hm if a[:3] == b[:3] else "%d %s %s" % (a.tm_mday, MONTHS[a.tm_mon - 1], hm)


def day(t):
    a = time.localtime(t)
    return "%d %s" % (a.tm_mday, MONTHS[a.tm_mon - 1])


def listing(folder):
    try:
        with os.scandir(folder) as it:
            names = sorted(e.name for e in it if e.is_file())
    except OSError:
        return []
    return [(n, os.path.join(folder, n)) for n in names]


def clip(text, size):
    return text if len(text) <= size else text[:size - 3].rsplit(" ", 1)[0] + "..."


def short_title(text):
    text = re.sub(r"^\[[A-Z-]+\]\s*", "", text).strip()
    head = re.split(r":\s", text, maxsplit=1)[0]
    # "Verb: grapple" is a label and a name: cutting it would leave "Verb" on every row
    return clip(head if " " in head else text, 70)


# ---------------------------------------------------------------- tasks

def parse_rows(text):
    """Rows of the task table. Columns come from its header; the skill's templates differ in column count."""
    cols, rows = None, []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<=\s)\|(?=\s|$)", line.strip()[1:].strip())]
        low = [c.lower() for c in cells]
        if low and low[0] == "id" and any(c in ("stato", "status") for c in low):
            cols = {}
            for i, c in enumerate(low):
                for key, names in (("name", ("descri", "task", "name")), ("evidence", ("evidenz", "evidence")),
                                   ("deps", ("dipend", "depend")), ("status", ("stato", "status")), ("note", ("note",)),
                                   ("track", ("fase", "track", "phase")), ("start", ("inizio", "start")),
                                   ("dur", ("durata", "duration"))):
                    if key not in cols and any(c.startswith(n) for n in names):
                        cols[key] = i
            continue
        if cols is None or not cells[0].startswith("TASK-") or len(cells) <= cols.get("status", 99):
            continue
        get = lambda k: cells[cols[k]] if k in cols and cols[k] < len(cells) else ""
        rows.append({"id": cells[0][5:], "name": get("name"), "title": short_title(get("name")), "evidence": get("evidence"),
                     "deps": get("deps"), "status": get("status"), "note": get("note"), "track": get("track"),
                     "start": get("start"), "dur": get("dur")})
    return rows


def state_of(status):
    s = status.lower()
    if s.startswith("[x]"):
        return "done"
    if s.startswith(("[/]", "[~]")):
        return "active"
    if s.startswith("[!]"):
        return "blocked"
    if "built" in s:
        return "built"
    return "open"


def task_of_stem(stem, task_ids):
    """The longest task id written in a file name between - or _ separators (or at its ends), case-insensitive."""
    lookup = task_ids if isinstance(task_ids, dict) else {i.lower(): i for i in task_ids}
    parts, seps = re.split(r"[-_]", stem), re.findall(r"[-_]", stem)
    best = None
    for i in range(len(parts)):
        cand = parts[i]
        for j in range(i, len(parts)):
            if j > i:
                cand += seps[j - 1] + parts[j]
            hit = lookup.get(cand.lower())
            if hit and (best is None or len(hit) > len(best)):
                best = hit
    return best


def progress_files(project, ids):
    """task id -> docs/progress files; a file belongs to the longest id its name starts with or contains."""
    out, lookup = {}, {i.lower(): i for i in ids}
    for name, path in gp.listing(project, "progress"):
        i = task_of_stem(os.path.splitext(name)[0], lookup)
        if i:
            out.setdefault(i, []).append(path)
    return out


def tasks(project):
    rows = parse_rows(read(gp.read_path(project, "GAME_TASKS.md")))
    ids = {r["id"] for r in rows}
    states = {r["id"]: state_of(r["status"]) for r in rows}
    progress = progress_files(project, ids)
    for r in rows:
        r["state"] = states[r["id"]]
        files = sorted(progress.get(r["id"], []), key=mtime)
        r["progress"] = files[-1] if files else None
        ev = [gp.read_path(project, m) for m in re.findall(r"(?:\.gds|docs)/[\w./-]+\.\w+", r["evidence"])]
        times = [mtime(p) for p in ev + files]
        r["fileTime"] = max(times) if times else 0
        tokens = [t.replace("TASK-", "") for t in re.split(r"[,;\s]+", r["deps"])]
        r["waits"] = [t for t in tokens if t in ids and states[t] not in ("done", "built")]

    active, inferred, blocked, built, nxt, done, needs = [], [], [], [], [], [], []
    for r in rows:
        waits_user = "[WAIT-USER]" in r["name"] or re.search(
            r"\b(owner|user|utente|proprietario)\b.{0,30}\b(picks?|chooses?|decides?|answers?|sceglie|decide)\b", r["note"], re.I)
        if waits_user and r["state"] != "done":
            needs.append({"task": r["id"], "question": r["note"] or r["title"], "title": r["title"]})
        item = {"id": r["id"], "title": r["title"]}
        if r["state"] == "done":
            done.append(dict(item, time=when(r["fileTime"]), t=r["fileTime"]))
        elif r["state"] == "active":
            pt = mtime(r["progress"]) if r["progress"] else 0
            active.append(dict(item, detail="marked in the registry", pt=pt, time=when(pt), track=r["track"]))
        elif r["state"] == "blocked":
            blocked.append(dict(item, reason=r["note"] or "no reason in the registry"))
        elif r["state"] == "built":
            built.append(dict(item, detail=r["status"]))
        elif r["progress"]:
            line = re.search(r"^\**(?:status|stato)\**\s*:\s*(.+)$", read(r["progress"]), re.I | re.M)
            pt = mtime(r["progress"])
            inferred.append(dict(item, detail=(clip(line.group(1).strip(), 90) if line else ""), time=when(pt), pt=pt, track=r["track"]))
        else:
            nxt.append(dict(item, waits=r["waits"]))
    nxt.sort(key=lambda x: bool(x["waits"]))  # stable: ready first, each part in registry order
    done.sort(key=lambda x: -x["t"])
    for d in done:
        del d["t"]
    need_ids = {n["task"] for n in needs}
    table = [{"id": r["id"], "title": r["title"], "track": clip(r["track"], 24), "state": "inferred" if r["state"] == "open" and r["progress"] else r["state"],
              "status": clip(r["status"], 40), "waits": r["waits"], "needsYou": r["id"] in need_ids, "time": when(r["fileTime"]), "t": r["fileTime"],
              "note": clip(r["note"], 160)} for r in rows]
    return {"exists": bool(rows), "total": len(rows), "done": done, "active": active, "inferred": inferred, "blocked": blocked,
            "built": built, "next": nxt, "needs": needs, "open": sum(1 for r in rows if r["state"] in ("open", "active", "blocked")),
            "rows": table, "ids": sorted(ids)}


VERDICTS = ("PASS", "FAIL", "PARTIAL")


def verdict_of(status):
    """PASS, FAIL, PARTIAL, or "other" for anything else written in the status line."""
    word = {"PARZIALE": "PARTIAL", "FALLITO": "FAIL", "SUPERATO": "PASS"}.get(status.upper(), status.upper())
    return word if word in VERDICTS else ("other" if word else "")


def risks_of(text):
    """Items of a `risks:` block (YAML-like list under the key, or inline value); "none" and [] count as zero."""
    out = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^\**(?:risks?|rischi)\**\s*:\s*(.*)$", line, re.I)
        if not m:
            continue
        inline = m.group(1).strip().strip("`")
        if inline and inline.lower() not in ("[]", "none", "nessuno", "-", "n/a"):
            out.append(inline)
        for nxt in lines[i + 1:]:
            item = re.match(r"^\s+-\s+(.+)$|^-\s+(.+)$", nxt)
            if not item:
                if nxt.strip() and not nxt.startswith((" ", "	")):
                    break
                continue
            value = (item.group(1) or item.group(2)).strip().strip('"')
            if value.lower() not in ("none", "nessuno", "[]"):
                out.append(value)
        break
    return out


def gates(project):
    out = []
    for name, path in gp.listing(project, "gates"):
        if not name.endswith(".md"):
            continue
        text = read(path)
        status = re.search(r"^\**status\**\s*:\s*[`*]*([A-Za-z_-]+)", text, re.I | re.M)
        if not status:
            status = re.search(r"^\**(?:esito|verdict)\**\s*:?\**\s*:?\s*[`*]*([A-Za-z_-]+)", text, re.I | re.M)
        title = re.search(r"^#\s+(.+)$", text, re.M) or re.search(r"^title\s*:\s*(.+)$", text, re.M)
        date = re.search(r"^\**(?:date|data)\**\s*:\s*`?(\d{4}-\d{2}-\d{2})", text, re.I | re.M)
        raw = status.group(1) if status else ""
        risks = risks_of(text)
        t = mtime(path)
        out.append({"name": name, "declares": declared_superseded(text), "title": clip(title.group(1).strip(), 120) if title else name, "status": raw, "verdict": verdict_of(raw),
                    "date": date.group(1) if date else "", "risks": len(risks), "risk": clip(risks[0], 160) if risks else "",
                    "t": t, "time": when(t)})
    mark_superseded(out)
    for g in out:
        del g["declares"]
    out.sort(key=lambda g: -g["t"])
    return out


# A FAIL gate is "superseded" when a newer PASS gate with the same key, or one that says so, exists.
# The key is the file name without .md, lower case, with the revision marks taken off (see gate_base):
#   a date ("-2026-10-31", "_20261031"), a letter right after a number ("fix22b", "08b-x"),
#   a trailing "-b", "-2".."-9", "-v2", "-redo", "-fix", "-fixed", "-rerun", "-retry", "-bis", "-new".
# A plain number needs a separator and is 2..9, so that checkpoint-04 and checkpoint-05 (zero padded,
# different checkpoints) never look alike; "-a" is not a revision mark, so plan-a and plan-b differ.
REVISION_TAIL = re.compile(r"[-_.](?:v\d+|[2-9]|b|redo|fix|fixed|rerun|retry|bis|new)$")
DATE_IN_NAME = re.compile(r"[-_.]?(?:\d{4}-\d{2}-\d{2}|\d{4}\d{2}\d{2})(?=$|[-_.])")
SUPERSEDES = re.compile(r"^\W*(?:supersedes|supersede|supera)\W*\s*:\s*(.+)$", re.I | re.M)


def gate_stem(name):
    return re.sub(r"\.md$", "", os.path.basename(name.strip().strip("`'\" "))).lower()


def gate_base(name):
    """The gate key: stem without date, without the letter right after a number ("fix22b" -> "fix22") and without trailing revision marks."""
    base = gate_stem(name)
    stripped = DATE_IN_NAME.sub("", base)
    if re.search(r"[a-z]", stripped):  # never strip a name down to nothing or to digits
        base = stripped
    base = re.sub(r"(?<=\d)[a-z](?=$|[-_.])", "", base)
    prev = None
    while prev != base:
        prev = base
        stripped = REVISION_TAIL.sub("", base)
        if re.search(r"[a-z]", stripped):
            base = stripped
    return base


def declared_superseded(text):
    """Gate names listed on a `supersedes:` / `supera:` line (comma, space or bracket separated)."""
    names = set()
    for m in SUPERSEDES.finditer(text):
        for part in re.split(r"[,;\s\[\]()]+", m.group(1)):
            if part.strip("`'\"*"):
                names.add(gate_stem(part))
    return names


def gate_when(g):
    """(day, file time): the date written in the gate if there is one, else the day of its file time; the file time breaks ties."""
    return (g["date"] or time.strftime("%Y-%m-%d", time.localtime(g["t"])), g["t"])


def newer_gate(a, b):
    """True when gate a is more recent than b: by the date written in the gate (file time day when none), then by file time."""
    return gate_when(a) > gate_when(b)


def mark_superseded(items):
    """Set supersededBy (the PASS gate's name, without .md) on each FAIL gate that a newer PASS gate replaces."""
    for g in items:
        g["supersededBy"] = ""
        if g["verdict"] != "FAIL":
            continue
        stem = gate_stem(g["name"])
        base = gate_base(g["name"])
        best = None
        for other in items:
            if other is g or other["verdict"] != "PASS" or not newer_gate(other, g):
                continue
            if stem in other["declares"] or gate_base(other["name"]) == base:
                if best is None or newer_gate(other, best):
                    best = other
        if best:
            g["supersededBy"] = gate_stem(best["name"])


DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def decision_rows(project):
    """DECISIONI.md as {date, text, source}: bullet lines or table rows that start with a date. Newest first."""
    rows = []
    for line in read(os.path.join(project, "DECISIONI.md")).splitlines():
        if line.startswith("- "):
            text = line[2:].strip()
            d = DATE.match(text)
            rows.append({"date": d.group(0) if d else "", "text": clip(text, 600), "source": ""})
        elif line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and DATE.fullmatch(cells[0]):
                rows.append({"date": cells[0], "text": clip(cells[1], 600), "source": clip(" | ".join(cells[2:]), 160)})
    rows.reverse()  # appended in time order: the last line is the newest
    rows.sort(key=lambda r: r["date"], reverse=True)  # stable, so same-day lines keep file order
    return rows


def decisions(project):
    return [r["text"] for r in decision_rows(project)]


def engine_gaps(project):
    out = []
    for folder in ("progress", "gates"):
        for name, path in gp.listing(project, folder):
            for m in re.finditer(r"engine_issues:\s*(.+)", read(path)):
                value = m.group(1).strip().strip("`")
                if value and value.lower() not in ("[]", "none", "nessuno", "-") and "engine_issues" not in value:
                    out.append({"text": value[:160], "source": name})
    return out


# ---------------------------------------------------------------- media

def media_index(project):
    """(relative path, mtime, name) of every image under the media roots. One scandir pass; only links get a realpath check."""
    files = []
    for root in MEDIA_ROOTS:
        real = media_root(project, root)
        if not real:
            continue
        stack = [os.path.join(project, root)]
        while stack:
            try:
                it = os.scandir(stack.pop())
            except OSError:
                continue
            with it:
                for e in it:
                    try:
                        if e.is_dir():
                            if inside(e.path, real):  # a link or junction out of the project is skipped
                                stack.append(e.path)
                        elif e.name.lower().endswith(IMAGE_EXT) and e.is_file() and (not e.is_symlink() or inside(e.path, real)):
                            files.append((os.path.relpath(e.path, project).replace(os.sep, "/"), e.stat().st_mtime, e.name))
                    except OSError:
                        continue
    return files


def media_root(project, root):
    """The real path of a media folder, or None when it is a link leading out of the project."""
    real = os.path.realpath(os.path.join(project, root))
    return real if inside(real, os.path.realpath(project)) else None


def inside(path, real_root):
    try:
        return os.path.commonpath([os.path.realpath(path), real_root]) == real_root
    except ValueError:
        return False


def kind_of(name):
    low = name.lower()
    low = (low[5:] if low.startswith(".gds/") else low).split("/", 1)[-1]  # the root folder ("screenshots") says nothing about the image
    for label, pattern in TYPES:
        if re.search(r"(^|[-_/.\d])(" + pattern + r")", low):
            return label
    return "Other"


def media(project, task_ids):
    files = media_index(project)
    # Progress notes that belong to a task, newest first: an image prefix goes to the newest note that names it.
    docs, lookup = [], {i.lower(): i for i in task_ids}
    for n, p in gp.listing(project, "progress"):
        task = task_of_stem(os.path.splitext(n)[0], lookup) if n.endswith(".md") else None
        if task:
            docs.append((read(p), mtime(p), task))
    docs.sort(key=lambda d: -d[1])
    groups, attribution = {}, {}
    items = []
    roots = [r.replace(os.sep, "/") + "/" for r in MEDIA_ROOTS]
    for rel, t, name in files:
        stem = os.path.splitext(name)[0]
        # the folder inside the media root, not the root itself: .gds/screenshots/x.png has none
        root = next(r for r in roots if rel.startswith(r))
        parts = rel[len(root):].split("/")
        nested = parts[0] if len(parts) > 1 else None
        prefix = nested or re.split(r"[-_.]", stem)[0] or stem
        rest = stem if nested else stem[len(prefix):].lstrip("-_.") or stem
        task = None
        literal = re.search(r"TASK-([A-Za-z0-9-]+?)(?:[_.]|$)", stem)
        if literal and literal.group(1) in task_ids:
            task = literal.group(1)
        else:
            if prefix not in attribution:
                attribution[prefix] = doc_task(prefix, docs)
            task = attribution[prefix]
        items.append({"p": rel, "name": name, "caption": rest.replace("-", " ").replace("_", " "), "group": prefix, "task": task,
                      "kind": kind_of(rel), "t": t, "time": when(t), "day": day(t), "key": rest.lower()})
        g = groups.setdefault(prefix, {"name": prefix, "task": task, "count": 0, "t": 0})
        g["count"] += 1
        g["t"] = max(g["t"], t)
    items.sort(key=lambda i: (-i["t"], i["name"]))
    for g in groups.values():
        g["time"] = when(g["t"])
    return {"items": items[:MEDIA_LIMIT], "total": len(items), "groups": sorted(groups.values(), key=lambda g: -g["t"])}


def doc_task(prefix, docs):
    """The task whose newest progress note names this file prefix ("wpn-..."); inferred, the page says so."""
    if len(prefix) < 3:
        return None
    needle = prefix + "-"
    pattern = re.compile(r"(?<![\w-])" + re.escape(prefix) + r"-")
    for text, _, task in docs:  # newest first
        if needle in text and pattern.search(text):
            return task
    return None


# ---------------------------------------------------------------- performance

def target_fps(project):
    for name in ("GDD.md", "GAME_CONTEXT.md"):
        m = re.search(r"targetFps\D{0,5}(\d{2,3})|target\s+(\d{2,3})\s*fps", read(os.path.join(project, name)), re.I)
        if m:
            return int(m.group(1) or m.group(2)), name
    return None, None


def performance(project):
    points = []
    for folder in ("gates", "progress"):
        for name, path in gp.listing(project, folder):
            if not name.endswith(".md"):
                continue
            text = read(path)
            for m in re.finditer(r"GPU\s*([\d.]+)\s*ms\s*[/,]?\s*CPU\s*([\d.]+)\s*ms", text):
                build = re.search(r"build\s+`?([0-9a-f]{7,40})`?[^.\n]{0,20}$", text[max(0, m.start() - 60):m.start()])
                end = text.find("\n", m.start())
                head = text[text.rfind("\n", 0, m.start()) + 1:end if end >= 0 else len(text)]   # the whole line of the match
                fps = re.search(r"FPS\s*([\d.]+)", head)
                p95 = re.search(r"p95\s*([\d.]+)", head)
                p99 = re.search(r"p99\s*([\d.]+)", head)
                culprit = re.search(r'culprit\s*"([^"]{1,120})"', head)
                points.append({"gpu": float(m.group(1)), "cpu": float(m.group(2)), "build": build.group(1) if build else "",
                               "source": gp.display(project, path), "t": mtime(path), "text": text,
                               "vsyncOff": "vsync off" in head.lower(),
                               "fps":float(fps.group(1)) if fps else None, "p95": float(p95.group(1)) if p95 else None,
                               "p99": float(p99.group(1)) if p99 else None, "culprit": culprit.group(1) if culprit else ""})
    roots = [os.path.join(project, ".gds", d) for d in ("perf", "bench", "gates", "progress")] + [os.path.join(project, "docs")]
    for folder, _, names in (w for r in roots for w in os.walk(r)):
        for n in names:
            if n.endswith(".json") and re.search(r"bench|perf", n, re.I):
                p = os.path.join(folder, n)
                try:
                    data = json.loads(read(p))
                    split = data.get("split_ms") if isinstance(data.get("split_ms"), dict) else None
                    if split is not None:   # `ncli perf-gate --out` (nc_gate.py): means, not medians
                        gpu, cpu = split["gpu_mean"], split["cpu_frame_mean"]
                        tops = data.get("top_zones") or []
                        if tops and isinstance(tops[0], dict) and not data.get("culprit"):
                            data["culprit"] = "%s %s ms" % (tops[0].get("name"), tops[0].get("ms"))
                    else:
                        gpu, cpu = data["gpu_ms"]["p50"], data["cpu_ms"]["p50"]
                    if gpu is None or cpu is None:
                        continue
                except (ValueError, KeyError, TypeError, IndexError):
                    continue
                frame = data.get("frame_ms") if isinstance(data.get("frame_ms"), dict) else {}
                points.append({"gpu": float(gpu), "cpu": float(cpu), "build": data.get("build", ""), "t": mtime(p), "text": "",
                               "source": os.path.relpath(p, project).replace(os.sep, "/"), "vsyncOff": data.get("vsync") == "off",
                               # the profiler gate record (references/nucleon/perf.md): FPS, tails and the top culprit when present
                               "fps": data.get("fps_mean"), "p95": frame.get("p95"), "p99": frame.get("p99"),
                               "culprit": str(data.get("culprit") or "")[:120], "bound": str(data.get("bound") or "")})
    points.sort(key=lambda x: x["t"])  # stable: file order inside one document
    seen, unique = set(), []
    for p in points:
        if (p["gpu"], p["cpu"]) not in seen:
            seen.add((p["gpu"], p["cpu"]))
            unique.append(p)
    fps, fps_source = target_fps(project)
    out = {"points": [], "targetFps": fps, "targetSource": fps_source, "targetMs": round(1000.0 / fps, 2) if fps else None, "passes": []}
    if unique:
        last = unique[-1]
        out["passes"] = sorted(({"name": n, "now": float(a), "before": float(b)} for n, a, b in
                                re.findall(r"([A-Za-z][\w-]*) (\d+(?:\.\d+)?) \(was (\d+(?:\.\d+)?)\)", last["text"])),
                               key=lambda x: -x["now"])[:4]
        out["time"] = when(last["t"])
        out["source"] = last["source"]
        refresh = [1000.0 / hz for hz in (30, 60, 75, 90, 120, 144, 165, 240)]
        out["maybeVsync"] = not last.get("vsyncOff") and any(abs(last["cpu"] - r) < 0.25 for r in refresh)
        out["points"] = [{k: p.get(k) for k in ("gpu", "cpu", "build", "fps", "p95", "p99", "culprit")} for p in unique[-12:]]
    return out


# ---------------------------------------------------------------- lint, recent changes, git

LINT_FAMILY_COUNTS = ("missing", "placeholderMismatch", "duplicates", "overMaxChars", "errors", "orphans")
LINT_NOT_ISSUES = {"issues", "checkedObjects", "keys", "pieces", "props", "moving", "targets", "plates", "interact",
                   "staticColliders", "spawns", "literalsInUi"}


def lint_family(name, data):
    if "checkedObjects" in data:
        return "scene-lint"
    if "rules" in data:
        return "placement"
    return re.sub(r"^(checkpoint-\d+-|\d+[a-z]?-|fix\d*-)", "", name[:-5])


def lint_alerts(project):
    """Newest lint/audit JSON of each scene and root in docs/lint that still reports issues, or a JSON with status FAIL."""
    newest = {}
    for name, path in gp.listing(project, "lint"):
        if not name.endswith(".json"):
            continue
        try:
            if os.path.getsize(path) > LINT_MAX_BYTES:
                continue
            data = json.loads(read(path))
            if isinstance(data, str):  # some tools write the JSON as a quoted string
                data = json.loads(data)
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        key = (lint_family(name, data), str(data.get("scene", "")), str(data.get("root", "")))
        t = mtime(path)
        if key not in newest or t > newest[key][0]:
            newest[key] = (t, name, data)
    out = []
    for (family, scene, root), (t, name, data) in newest.items():
        issues = data.get("issues")
        counts = {k: v for k, v in data.items()
                  if k not in LINT_NOT_ISSUES and isinstance(v, int) and not isinstance(v, bool) and v > 0}
        if family not in ("scene-lint", "placement"):
            counts = {k: v for k, v in counts.items() if k in LINT_FAMILY_COUNTS}
        failed = str(data.get("status", "")).upper() == "FAIL"
        has_issues = isinstance(issues, int) and not isinstance(issues, bool) and issues > 0
        if not (has_issues or failed or (counts and family not in ("scene-lint", "placement"))):
            continue
        detail = ", ".join("%s %d" % kv for kv in sorted(counts.items(), key=lambda kv: -kv[1])[:3])
        out.append({"file": "docs/lint/" + name, "scene": scene, "root": root, "issues": issues if has_issues else sum(counts.values()),
                    "status": "FAIL" if failed else "", "detail": detail, "t": t, "time": when(t)})
    out.sort(key=lambda a: -a["t"])
    return out


def watched_files(project, media_items):
    """(relative path, area, mtime) of the files the panel reads: gates, progress, lint, registry, images."""
    found = []
    for folder in ("gates", "progress", "lint"):
        for n, p in gp.listing(project, folder):
            found.append((gp.display(project, p), folder, mtime(p)))
    for n in ("GAME_TASKS.md", "DECISIONI.md", "GDD.md"):
        path = gp.read_path(project, n)
        t = mtime(path)
        if t:
            found.append((gp.display(project, path), "registry", t))
    found.extend((i["p"], "media", i["t"]) for i in media_items)
    return found


def recent_changes(files, now=None):
    """Files changed in the last 24 hours. File times only: an edit is not a finished task."""
    now = now or time.time()
    fresh = sorted((f for f in files if f[2] and now - f[2] < DAY), key=lambda f: -f[2])
    counts = {}
    for _, area, _ in fresh:
        counts[area] = counts.get(area, 0) + 1
    return {"counts": counts, "total": len(fresh), "files": [{"file": f, "area": a, "time": when(t)} for f, a, t in fresh[:14]]}


def git_dir(project):
    path = os.path.join(project, ".git")
    if os.path.isfile(path):  # worktree or submodule: "gitdir: PATH"
        m = re.match(r"gitdir:\s*(.+)", read(path).strip())
        return os.path.join(project, m.group(1).strip()) if m else None
    return path if os.path.isdir(path) else None


def git_log(gd, size=65536):
    """HEAD moves from the end of .git/logs/HEAD, oldest first: {hash, author, t, message, commit}. Git itself is never run."""
    try:
        with open(os.path.join(gd, "logs", "HEAD"), "rb") as f:
            f.seek(0, os.SEEK_END)
            start = max(0, f.tell() - size)
            f.seek(start)
            lines = f.read().decode("utf-8", "replace").splitlines()[1 if start else 0:]  # the first line may be cut
    except OSError:
        return []
    out = []
    for line in lines:
        m = re.match(r"^[0-9a-f]+ ([0-9a-f]{7,64}) (.*?) <[^>]*> (\d+) [+-]\d{4}\t(.*)$", line)
        if m:
            out.append({"hash": m.group(1)[:7], "author": m.group(2), "t": int(m.group(3)), "commit": m.group(4).startswith("commit"),
                        "message": clip(re.sub(r"^commit(?: \([^)]*\))?: ", "", m.group(4)), 110)})
    return out


def git_info(project, files, log=None):
    """Last HEAD move from .git/logs/HEAD (git itself is never run) and the watched files changed after it."""
    gd = git_dir(project)
    if not gd:
        return None
    head = read(os.path.join(gd, "HEAD")).strip()
    branch = head[16:] if head.startswith("ref: refs/heads/") else ""
    log = git_log(gd) if log is None else log
    if not log:
        return {"branch": branch, "hash": "", "message": "", "author": "", "time": "", "changedAfter": None, "changedFiles": []}
    last = log[-1]
    after = sorted((f for f in files if f[2] > last["t"]), key=lambda f: -f[2])
    return {"branch": branch, "hash": last["hash"], "author": last["author"], "message": last["message"], "time": when(last["t"]),
            "changedAfter": len(after), "changedFiles": [f[0] for f in after[:6]]}


# ---------------------------------------------------------------- today

def midnight(now=None):
    a = time.localtime(now or time.time())
    return time.mktime((a.tm_year, a.tm_mon, a.tm_mday, 0, 0, 0, 0, 0, -1))


def timeline(task_rows, gate_list, media_items, log, now=None):
    """Today's events, newest first: tasks done (evidence file changed), gates, images grouped by prefix, commits."""
    start = midnight(now)
    ev = []
    for r in task_rows:
        if r["state"] == "done" and r["t"] >= start:
            ev.append({"t": r["t"], "kind": "task", "text": r["title"], "ref": r["id"], "label": "file changed"})
    for g in gate_list:
        if g["t"] >= start:
            ev.append({"t": g["t"], "kind": "gate", "text": g["title"], "ref": g["name"], "verdict": g["verdict"], "status": g["status"],
                       "supersededBy": g["supersededBy"], "label": "file changed"})
    shots = {}
    for i in media_items:
        if i["t"] >= start:
            s = shots.setdefault(i["group"], {"t": 0, "n": 0, "p": i["p"], "pt": i["t"]})
            s["n"] += 1
            if i["t"] > s["t"]:
                s["t"], s["p"], s["pt"] = i["t"], i["p"], i["t"]
    for prefix, s in shots.items():
        ev.append({"t": s["t"], "kind": "media", "text": prefix, "ref": s["p"], "n": s["n"], "pt": s["pt"], "label": "file changed"})
    for c in log:
        if c["t"] >= start:
            ev.append({"t": c["t"], "kind": "commit" if c["commit"] else "git", "text": c["message"], "ref": c["hash"], "label": ""})
    ev.sort(key=lambda e: -e["t"])
    for e in ev:
        e["time"] = time.strftime("%H:%M", time.localtime(e["t"]))
    return ev[:80]


# ---------------------------------------------------------------- final game (GDD + later decisions)

def front_matter(text):
    meta, body = {}, text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end > 0:
            for line in text[3:end].splitlines():
                m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.+)$", line.strip())
                if m:
                    meta[m.group(1).lower()] = m.group(2).strip().strip('"')
            body = text[end + 4:]
    return meta, body


def norm_key(key):
    return re.sub(r"\s+", " ", re.sub(r"\(.*?\)|[*`_]", "", key)).strip().lower()


def md_outline(text, max_items=60):
    """Sections (## and ###) of a markdown file with their bullet or `key: value` lines, as written (clipped, never rewritten)."""
    meta, body = front_matter(text)
    title, top, sections, cur = "", [], [], None
    for line in body.splitlines():
        if line.startswith("# ") and not title:
            title = line[2:].strip()
            continue
        h = re.match(r"^(#{2,3})\s+(.+)$", line)
        if h:
            cur = {"title": h.group(2).strip(), "level": len(h.group(1)), "items": []}
            sections.append(cur)
            continue
        item = None
        b = re.match(r"^[-*]\s+(.+)$", line)
        kv = re.match(r"^([A-Za-z][\w .+/-]{0,30}):\s+(.+)$", line)
        if b:
            raw = b.group(1).strip()
            m = re.match(r"^\*\*(.+?)\*\*\s*:?\s*(.*)$", raw) or re.match(r"^([A-Za-z][\w .+/-]{0,30}):\s+(.+)$", raw)
            item = {"key": m.group(1).strip().rstrip(":"), "text": clip(m.group(2).strip(), 420)} if m else {"key": "", "text": clip(raw, 420)}
        elif kv and not line.startswith("|"):
            item = {"key": kv.group(1).strip(), "text": clip(kv.group(2).strip(), 420)}
        if item:
            item["text"] = item["text"].replace("**", "")  # bold markers only; the words stay as written
            target = cur["items"] if cur else top
            if len(target) < max_items:
                target.append(item)
    return {"meta": meta, "title": title, "top": top, "sections": sections}


def decision_key(text):
    """The label before the first colon ("Timer: ..."), when it is short enough to be a label and not a sentence."""
    m = re.match(r"^([^:=;,]{1,40}):\s", text)
    if not m or re.search(r"https?$", m.group(1)):
        return ""
    key = norm_key(m.group(1))
    return key if 0 < len(key.split()) <= 4 else ""


def final_game(project, task_rows, dec_rows):
    gdd_text = read(os.path.join(project, "GDD.md"))
    gdd = md_outline(gdd_text) if gdd_text else None
    locked = ""
    if gdd:
        m = DATE.search(gdd["meta"].get("locked", "")) or DATE.search(gdd["title"])
        locked = m.group(0) if m else ""
    later = [d for d in dec_rows if d["date"] and (not locked or d["date"] > locked)]
    keys = {}
    if gdd:
        for sec in [{"items": gdd["top"]}] + gdd["sections"]:
            for it in sec["items"]:
                if it["key"]:
                    keys.setdefault(norm_key(it["key"]), []).append(it)
    themes, linked = {}, 0
    for d in later:  # newest first
        k = decision_key(d["text"])
        if k and k in keys:
            linked += 1
            for it in keys[k]:
                it.setdefault("supersededBy", []).append(d)
            continue
        theme = k.split(" ")[0].capitalize() if k else ""
        themes.setdefault(theme, []).append(d)
    groups = sorted(([t, ds] for t, ds in themes.items() if t), key=lambda g: (-len(g[1]), g[0]))
    groups = [{"theme": t, "items": ds} for t, ds in groups if len(ds) > 1]
    grouped = {id(d) for g in groups for d in g["items"]}
    rest = [d for d in later if id(d) not in grouped and not (decision_key(d["text"]) in keys)]
    ctx_text = read(gp.read_path(project, "GAME_CONTEXT.md"))
    designs = []
    for name, path in gp.listing(project, "design"):
        if name.endswith(".md"):
            lines = [l.strip() for l in read(path).splitlines() if l.strip()]
            head = next((l[2:].strip() for l in lines if l.startswith("# ")), name)
            first = next((l for l in lines if not l.startswith("#")), "")
            designs.append({"file": gp.display(project, path), "title": clip(head, 140), "first": clip(first, 260), "time": when(mtime(path))})
    open_rows = [{"id": r["id"], "title": r["title"], "track": r["track"], "state": r["state"]} for r in task_rows if r["state"] != "done"]
    return {"gdd": gdd, "locked": locked, "later": len(later), "linked": linked, "groups": groups, "rest": rest,
            "context": md_outline(ctx_text, 12) if ctx_text else None, "designs": designs, "openTasks": open_rows}


# ---------------------------------------------------------------- change signature (cheap poll)

SIG_FILES = ("GAME_TASKS.md", "DECISIONI.md", "GDD.md", "GAME_CONTEXT.md")


def direction_view(project):
    """Who decides, what is still open, how far the brief is. None: a project from before direction.json. A damaged file is shown as such."""
    try:
        state = dr.load(project)
        if state is None:
            return None
        o, names = dr.overview(state), dr.TOPICS.get(state.get("kind"), {})
        b, label = o["brief"], lambda t: names.get(t, t)
        return {"mode": o["mode"], "delegated": ["tutto il gioco" if t == "all" else label(t) for t in o["delegated"]], "reserved": [label(t) for t in o["reserved"]],
                "open": [{"id": q["id"], "text": q["question"], "topics": [label(t) for t in q["topics"]]} for q in o["open"]],
                "missing": [label(t) for t in o["missing"]], "trials": [label(t) for t in o["trials"]], "settled": o["settled"], "of": o["of"],
                "brief": b["status"], "changed": [label(t) for t in b.get("changed", [])], "simulated": bool(b.get("simulated"))}
    except dr.Refused as e:
        return {"error": str(e)}
    except (KeyError, TypeError, AttributeError) as e:
        return {"error": "%s: campo mancante o sbagliato (%s)" % (dr.REL, e)}


def signature(project):
    """A hash of (path, mtime, size) of everything the state reads, plus the listening flag and the date.
    Only stats, no file is opened: the page polls this and asks for the full state only when it changes."""
    h = hashlib.sha1(time.strftime("%Y-%m-%d").encode())
    h.update(b"L1" if listening(project) else b"L0")
    real_project = os.path.realpath(project)

    def add(path):
        try:
            st = os.stat(path)
            h.update(("%s|%d|%d\n" % (path, st.st_mtime_ns, st.st_size)).encode("utf-8", "replace"))
        except OSError:
            pass

    for n in SIG_FILES:
        add(gp.read_path(project, n))
    for n in (QUEUE, QUESTIONS, JOURNAL, sc.FILE, dr.REL, os.path.join(".gds", "tasks-stamp.json")):
        add(os.path.join(project, n))
    gd = git_dir(project)
    if gd:
        add(os.path.join(gd, "logs", "HEAD"))
    work = [os.path.join(".gds", d) for d in ("gates", "progress", "lint", "design", "design-review", "perf", "screens", "screenshots", "captures")]
    for root in ["docs", "launch", "screenshots", "captures"] + work:
        stack = [os.path.join(project, root)]
        while stack:
            try:
                it = os.scandir(stack.pop())
            except OSError:
                continue
            with it:
                for e in sorted(it, key=lambda e: e.name):
                    try:
                        if e.is_dir():
                            if inside(e.path, real_project):
                                stack.append(e.path)
                        else:
                            st = e.stat()
                            h.update(("%s|%d|%d\n" % (e.path, st.st_mtime_ns, st.st_size)).encode("utf-8", "replace"))
                    except OSError:
                        continue
    return h.hexdigest()[:20]


# ---------------------------------------------------------------- source files (read only, allow-list)

SOURCE_TOP = ("GDD.md", "DECISIONI.md", "GAME_CONTEXT.md", "GAME_TASKS.md", ".gds/GAME_CONTEXT.md", ".gds/GAME_TASKS.md")
SOURCE_DIRS = {"docs/gates": (".md",), "docs/progress": (".md",), "docs/design": (".md",), "docs/lint": (".json",),
               ".gds/gates": (".md",), ".gds/progress": (".md",), ".gds/design": (".md",), ".gds/lint": (".json",)}


def source_path(project, rel):
    """The file behind a source link, or None: a top-level registry file, or a .md/.json directly inside an allowed docs folder."""
    if not isinstance(rel, str) or "\\" in rel or rel.startswith("/") or ".." in rel.split("/"):
        return None
    folder, _, name = rel.rpartition("/")
    if not ((rel in SOURCE_TOP) or (folder in SOURCE_DIRS and name.lower().endswith(SOURCE_DIRS[folder]))):
        return None
    path = os.path.join(project, *rel.split("/"))
    real = os.path.realpath(project)
    return path if os.path.isfile(path) and inside(path, real) else None


# ---------------------------------------------------------------- launch

def launch_skill_installed():
    home = os.path.expanduser("~")
    for root in ((".agents", "skills"), (".claude", "skills"), (".config", "opencode", "skills"), (".config", "kilo", "skills")):
        if os.path.isfile(os.path.join(home, *root, LAUNCH_SKILL, "SKILL.md")):
            return True
    return False


def gdd_review_state(base):
    """launch/_raw/gdd_review.json (game-launch-strategist, gdd_review.py): how many proposals and the owner's answers."""
    try:
        data = json.loads(read(os.path.join(base, "_raw", "gdd_review.json")) or "null")
    except ValueError:
        return "File not readable"
    if not isinstance(data, dict):
        return "Not started"
    props = [p for p in data.get("proposals") or [] if isinstance(p, dict)]
    count = lambda st: sum(1 for p in props if p.get("status") == st)
    verdict = (data.get("verdict") or {}).get("idea", "") if isinstance(data.get("verdict"), dict) else ""
    head = "%d proposals" % len(props) + (", idea: %s" % clip(str(verdict), 30) if verdict else "")
    return "%s (%d accepted, %d refused, %d to decide)" % (head, count("accettata"), count("rifiutata"), count("da_decidere"))


def launch(project):
    base = os.path.join(project, "launch")
    out = {"exists": os.path.isdir(base), "skillInstalled": launch_skill_installed(), "steps": [], "pages": [], "headline": "", "decisions": []}
    out["decisions"] = [d for d in decisions(project) if re.search(r"\b(launch|lancio|store|steam|itch|private)\b", d, re.I)][:2]  # newest first
    if not out["exists"]:
        return out
    status = read(os.path.join(base, "STATUS.md")).splitlines()
    out["headline"] = next((l.strip() for l in status[1:] if l.strip() and not l.startswith("#")), "")
    raw = os.path.isdir(os.path.join(base, "_raw")) or any(n.startswith("02-platform") for n, _ in listing(base))
    waves = [n for n, _ in listing(os.path.join(base, "fg", "waves")) if re.search(r"sintesi", n)]
    timeline = os.path.join(base, "fg", "timeline.md")
    fg = "Not started"
    if waves:
        fg = "%d wave%s" % (len(waves), "" if len(waves) == 1 else "s")
    elif os.path.isdir(os.path.join(base, "fg")):
        fg = "Started"
    todo = read(os.path.join(base, "TODO.md"))
    open_todo = len(re.findall(r"^\s*- \[ \]", todo, re.M))
    done_todo = len(re.findall(r"^\s*- \[x\]", todo, re.M | re.I))
    out["steps"] = [
        {"name": "Idea and GDD review", "state": gdd_review_state(base)},
        {"name": "Market check", "state": "Data on disk" if raw else "Not started"},
        {"name": "Focus group", "state": fg},
        {"name": "Launch todo", "state": "%d open, %d done" % (open_todo, done_todo) if todo else "Not started"},
    ]
    if os.path.isfile(timeline):
        rows = [l.strip() for l in read(timeline).splitlines() if l.strip().startswith(("-", "|")) and "---" not in l]
        if rows:
            out["latestWave"] = clip(re.sub(r"\s*\|\s*", ", ", rows[-1].strip("-| ")), 140)
    out["pages"] = [p for p in LAUNCH_PAGES if os.path.isfile(os.path.join(base, p))]
    out["verdict"] = launch_verdict(project)
    out["openRobot"] = len(re.findall(r"^\s*(?:[-*]\s*)?\[ \].*🤖", todo, re.M))
    out["openOwner"] = len(re.findall(r"^\s*(?:[-*]\s*)?\[ \].*👤", todo, re.M))
    return out


# ---------------------------------------------------------------- pace: estimate and timeline

def minutes_of(text):
    m = re.search(r"\d+", text or "")
    return int(m.group()) if m else 0


def gdd_parallel(project):
    """GDD `parallel:` (workers at once), the cap the scheduler uses; 3 when the GDD does not say."""
    m = re.search(r"^\s*\**parallel\**\s*:\s*(\d+)", read(os.path.join(project, "GDD.md")), re.M | re.I)
    return max(1, int(m.group(1))) if m else 3


def median(values):
    v = sorted(values)
    n = len(v)
    return 0 if not n else (v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2)


def estimate(project, rows):
    """When the open tasks may be done, from the Durata of the finished ones: [STIMA], never a promise.
    Each open task costs the median of its track (the overall median when its track has fewer than 3 durations),
    the total is divided by the workers that can run at once (GDD `parallel`). Blocked tasks are left out and counted."""
    durs = [(r["track"], minutes_of(r.get("dur"))) for r in rows if state_of(r["status"]) == "done" and minutes_of(r.get("dur"))]
    if len(durs) < 3:
        return {"ok": False, "reason": "fewer than 3 finished tasks with a Durata", "basis": len(durs)}
    overall = median([d for _, d in durs])
    per = {}
    for t, d in durs:
        per.setdefault(t, []).append(d)
    open_rows = [r for r in rows if state_of(r["status"]) in ("open", "active")]
    blocked = sum(1 for r in rows if state_of(r["status"]) == "blocked")
    tracks, total = {}, 0.0
    for r in open_rows:
        m = median(per[r["track"]]) if len(per.get(r["track"], [])) >= 3 else overall
        if state_of(r["status"]) == "active":
            m = max(m / 2, 1)                                  # already started: about half left [STIMA]
        total += m
        t = tracks.setdefault(r["track"] or "(no track)", {"name": r["track"] or "(no track)", "open": 0, "minutes": 0})
        t["open"] += 1
        t["minutes"] += m
    par = gdd_parallel(project)
    left = total / par
    for t in tracks.values():
        t["minutes"] = round(t["minutes"])
    # no clock time here: the state must not change while the files do not (ETag); the page adds wallMinutes to its own clock
    return {"ok": True, "basis": len(durs), "median": round(overall), "open": len(open_rows), "blocked": blocked, "parallel": par,
            "workMinutes": round(total), "wallMinutes": round(left),
            "tracks": sorted(tracks.values(), key=lambda t: -t["minutes"])}


JOURNAL = os.path.join(".gds", "tasks-journal.jsonl")


def _ts(value):
    """ISO time (with or without offset, "Z", "+0100" or "+01:00") or epoch seconds -> epoch seconds; 0 when unreadable."""
    import datetime as _dt
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value or "").strip().replace("Z", "+00:00")
    s = re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", s)
    try:
        return _dt.datetime.fromisoformat(s).timestamp()
    except ValueError:
        return 0.0


def timeline_bars(project, rows, now=None, hours=24):
    """Bars of the last `hours`: one per run of a task, from .gds/tasks-journal.jsonl (written by tasks.py) when it exists,
    else from Inizio + Durata of today's rows (registry changed today). Running bars have no end (b: None)."""
    now = now or time.time()
    start_cut = now - hours * 3600
    titles = {r["id"]: (r["title"], r["track"]) for r in rows}
    bars, open_runs, source = [], {}, ""
    lines = read(os.path.join(project, JOURNAL)).splitlines()
    if lines:
        source = "journal"
        for line in lines:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            tid = str(e.get("id", "")).upper().replace("TASK-", "")
            t = _ts(e.get("ts"))
            to = str(e.get("to", ""))
            if not tid or not t:
                continue
            if to.startswith(("[/]", "[~]")):
                open_runs[tid] = t
            elif tid in open_runs and to.startswith(("[x]", "[X]", "[!]", "[ ]")):
                a = open_runs.pop(tid)
                bars.append({"id": tid, "a": a, "b": t, "end": "done" if to.lower().startswith("[x]") else "blocked" if to.startswith("[!]") else "reopened"})
        for tid, a in open_runs.items():
            if any(r["id"] == tid and state_of(r["status"]) == "active" for r in rows):
                bars.append({"id": tid, "a": a, "b": None, "end": "running"})
    else:
        reg = mtime(gp.read_path(project, "GAME_TASKS.md"))
        if reg and day(reg) == day(now):
            source = "registry"
            base = midnight(now)
            for r in rows:
                m = re.match(r"(\d{1,2}):(\d{2})", r.get("start") or "")
                if not m:
                    continue
                a = base + int(m.group(1)) * 3600 + int(m.group(2)) * 60
                st = state_of(r["status"])
                if st == "active":
                    bars.append({"id": r["id"], "a": a, "b": None, "end": "running"})
                elif st in ("done", "blocked") and minutes_of(r.get("dur")):
                    bars.append({"id": r["id"], "a": a, "b": a + minutes_of(r["dur"]) * 60, "end": "done" if st == "done" else "blocked"})
    bars = [b for b in bars if (b["b"] is None or b["b"] >= start_cut) and b["a"] <= now + 60]
    for b in bars:
        b["title"], b["track"] = titles.get(b["id"], ("", ""))
        b["from"] = when(b["a"])
        b["to"] = when(b["b"]) if b["b"] else ""
        b["min"] = max(1, round((b["b"] - b["a"]) / 60)) if b["b"] else None   # running: the page measures it with its own clock
    bars.sort(key=lambda b: b["a"])
    return {"source": source, "bars": bars[-200:]}


# ---------------------------------------------------------------- waiting for the owner: questions, proposals, reruns

QUESTIONS = os.path.join(".gds", "questions.json")


def questions(project):
    """Questions the parent put on the panel with --ask; answered ones stay until the parent drains the answer."""
    try:
        data = json.loads(read(os.path.join(project, QUESTIONS)) or "[]")
    except ValueError:
        return []
    return [q for q in data if isinstance(q, dict) and q.get("id") and q.get("question") and not q.get("answered")]


def ask(project, question, options=None, qid=None, task=None, images=None):
    path = os.path.join(project, QUESTIONS)
    try:
        data = json.loads(read(path) or "[]")
    except ValueError:
        data = []
    qid = qid or "Q-" + uuid.uuid4().hex[:6]
    data = [q for q in data if q.get("id") != qid]
    options = [o.strip() for o in options or [] if o.strip()]
    images = [sc.image(project, i.strip()) for i in images or [] if i.strip()]
    if images and len(images) != len(options):
        raise ValueError("--images needs one picture for each option")
    data.append({"id": qid, "question": question.strip(), "options": options, "images": images,
                 "task": task or "", "asked": time.strftime("%Y-%m-%d %H:%M")})
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return qid


def mark_answered(project, ids):
    path = os.path.join(project, QUESTIONS)
    try:
        data = json.loads(read(path) or "[]")
    except ValueError:
        return
    changed = False
    for q in data:
        if q.get("id") in ids and not q.get("answered"):
            q["answered"] = time.strftime("%Y-%m-%d %H:%M")
            changed = True
    if changed:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- showcase: the first screen

def picture(project, rel):
    """{p, t, time} of an image the panel may serve, or None."""
    if not isinstance(rel, str) or ".." in rel.split("/") or not rel.lower().endswith(IMAGE_EXT):
        return None
    path = os.path.join(project, *rel.split("/"))
    t = mtime(path) if any(media_root(project, m) and inside(path, media_root(project, m)) for m in MEDIA_ROOTS) else 0
    return {"p": rel, "t": t, "time": when(t)} if t else None


def show_assets(project):
    return [{"id": k, "name": str(a.get("name") or k), "status": a.get("status", "working"), "note": str(a.get("note") or ""),
             "picture": picture(project, a.get("image"))}
            for k, a in sc.load(project)["assets"].items() if isinstance(a, dict)]


def journey(project, record, t):
    """The five stages. What was recorded wins; an old project with no record gets them from its registry, and `inferred` says so."""
    recorded = record["stages"]
    all_done = t["total"] > 0 and not t["open"]
    guess = {"idea": "done" if t["exists"] else "active", "prototype": "skipped" if t["exists"] else "todo",
             "slice": ("done" if all_done else "active") if t["exists"] else "todo"}
    out = []
    for name in sc.STAGES:
        s = recorded.get(name) if isinstance(recorded.get(name), dict) else {}
        out.append({"id": name, "status": s.get("status") or (guess.get(name, "todo") if not recorded else "todo"), "text": str(s.get("text") or ""),
                    "at": str(s.get("at") or "")[:10], "picture": picture(project, s.get("image")), "inferred": not s})
    return out


def show(project, t, m):
    """Shot, before, journey and models. No recorded shot: the newest image that is not a menu or a test, else the newest one."""
    record = sc.load(project)
    shot, before = picture(project, record["shot"].get("image")), picture(project, record["shot"].get("before"))
    caption = str(record["shot"].get("caption") or "") if shot else ""
    if not shot and m["items"]:
        i = next((x for x in m["items"] if x["kind"] not in ("UI", "Tests")), m["items"][0])
        shot = {"p": i["p"], "t": i["t"], "time": i["time"]}
    if shot and not before:
        key = next((x["key"] for x in m["items"] if x["p"] == shot["p"]), None)
        older = [x for x in m["items"] if x["key"] == key and x["t"] < shot["t"]]
        if key and older:
            before = {k: older[-1][k] for k in ("p", "t", "time")}
    title = md_outline(read(os.path.join(project, "GDD.md")))["title"]
    return {"title": re.sub(r"^GDD\s*[:\-\u2013\u2014]?\s*", "", title), "shot": shot, "before": before, "caption": caption,
            "map": record.get("map") if record.get("map") in sc.MAPS else "island", "stages": journey(project, record, t),
            "assets": show_assets(project)}


def apply_drained(project, command):
    """An approve or redo from the panel is written in the showcase when the parent reads it, so the picture leaves the queue."""
    if command.get("type") == "asset" and command.get("asset") in sc.load(project)["assets"]:
        sc.set_asset(project, command["asset"], "approved" if command.get("decision") == "approve" else "redo", note=command.get("note") or None)


TODO_ITEM = re.compile(r"^\s*(?:[-*]\s*)?\[( |x|X|-)\]\s*(.+)$")
PROPOSAL = re.compile(r"\bP-w\d{2,}-\d+\b")


def launch_proposals(project):
    """Open 🤖 lines of launch/TODO.md that carry a wave proposal P-wNN-n and no "ok del proprietario" yet (dev-link §5.2)."""
    out, seen = [], set()
    for line in read(os.path.join(project, "launch", "TODO.md")).splitlines():
        m = TODO_ITEM.match(line)
        if not m or m.group(1) != " ":
            continue
        body = m.group(2)
        p = PROPOSAL.search(body)
        if not p or "ok del proprietario" in body or p.group() in seen:
            continue
        seen.add(p.group())
        text = re.sub(r"\*\*", "", body.split(" — ")[0]).replace("🤖", "").strip()
        out.append({"id": p.group(), "text": clip(text, 200), "line": clip(body, 300)})
    return out


def gdd_proposals(project):
    try:
        data = json.loads(read(os.path.join(project, "launch", "_raw", "gdd_review.json")) or "null")
    except ValueError:
        return []
    if not isinstance(data, dict):
        return []
    level = (data.get("dial") or {}).get("level") if isinstance(data.get("dial"), dict) else None
    return [{"id": p["id"], "title": clip(str(p.get("title", "")), 140), "level": p.get("level"), "section": clip(str(p.get("gdd_section", "")), 60),
             "why": clip(str(p.get("why", "")), 240), "cost": str(p.get("cost_hours", "")), "aboveDial": bool(level and (p.get("level") or 0) > level)}
            for p in data.get("proposals") or [] if isinstance(p, dict) and p.get("id") and p.get("status", "da_decidere") == "da_decidere"]


def waiting(project, t, g):
    """Everything that waits for the owner, in one list: registry questions, panel questions, wave proposals, GDD proposals."""
    items = [{"kind": "task", "id": n["task"], "text": n["question"], "title": n["title"]} for n in t["needs"]]
    items += [{"kind": "question", "id": q["id"], "text": q["question"], "options": q.get("options") or [], "images": [picture(project, i) for i in q.get("images") or []],
               "task": q.get("task", ""), "asked": q.get("asked", "")}
              for q in questions(project)]
    items += [{"kind": "asset", "id": a["id"], "text": a["name"], "note": a["note"], "picture": a["picture"]}
              for a in show_assets(project) if a["status"] == "review"]
    items += [dict(kind="proposal", **p) for p in launch_proposals(project)]
    items += [dict(kind="gdd", **p) for p in gdd_proposals(project)]
    reruns = [{"kind": "task", "id": r["id"], "title": r["title"], "reason": r["reason"]} for r in t["blocked"]]
    reruns += [{"kind": "gate", "id": x["name"], "title": x["title"], "reason": "status " + (x.get("status") or "FAIL")}
               for x in g if x["verdict"] == "FAIL" and not x["supersededBy"]]
    return {"items": items, "reruns": reruns}


def launch_verdict(project):
    try:
        st = json.loads(read(os.path.join(project, "launch", "status.json")) or "null")
    except ValueError:
        return None
    v = st.get("verdict") if isinstance(st, dict) else None
    if not isinstance(v, dict) or not v.get("color"):
        return None
    text = next((str(v[k]) for k in ("headline", "summary", "text", "one_line", "why") if v.get(k)), "")
    return {"color": str(v["color"]), "provisional": bool(v.get("provisional")), "text": clip(text, 240)}


# ---------------------------------------------------------------- listening and the queue

def listening(project):
    t = mtime(os.path.join(project, HEARTBEAT))
    return bool(t) and abs(time.time() - t) < STALE_SECONDS


def touch_heartbeat(project):
    path = os.path.join(project, HEARTBEAT)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8"):
        pass
    os.utime(path, None)


def pending(project):
    out = []
    for line in read(os.path.join(project, QUEUE)).splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def enqueue(project, command, lock=threading.Lock()):
    path = os.path.join(project, QUEUE)
    command = dict(command, id=uuid.uuid4().hex, ts=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with lock, open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(command, ensure_ascii=False) + "\n")
    return command["id"]


def drain(project):
    """Move the queue aside first, so a command sent meanwhile lands in a new file and is not lost."""
    path = os.path.join(project, QUEUE)
    work = path + ".draining"
    if os.path.exists(path) and not os.path.exists(work):
        for attempt in range(5):
            try:
                os.replace(path, work)
                break
            except PermissionError:
                time.sleep(0.1 * (attempt + 1))
    lines = [l for l in read(work).splitlines() if l.strip()]
    if os.path.exists(work):
        os.remove(work)
    return lines


def validate_command(project, body):
    """The server looks the request up in the live project: a client can only pick from what the page offers."""
    if not listening(project):
        return None, "Claude is not listening"
    kind = body.get("type")
    if kind == "answer":
        text = body.get("text")
        need = next((n for n in tasks(project)["needs"] if n["task"] == body.get("task")), None)
        if need is None or not isinstance(text, str) or not text.strip() or len(text) > 2000:
            return None, "unknown question or empty answer"
        return {"type": "answer", "task": need["task"], "question": need["question"], "text": text.strip()}, None
    if kind == "ask_answer":
        q = next((x for x in questions(project) if x["id"] == body.get("id")), None)
        text = body.get("text")
        if q is None or not isinstance(text, str) or not text.strip() or len(text) > 2000:
            return None, "unknown question or empty answer"
        return {"type": "ask_answer", "question_id": q["id"], "question": q["question"], "task": q.get("task", ""), "text": text.strip()}, None
    note = body.get("note") if isinstance(body.get("note"), str) else ""
    if len(note) > 2000:
        return None, "note too long"
    if kind == "asset":
        a = next((x for x in show_assets(project) if x["id"] == body.get("id") and x["status"] == "review"), None)
        if a is None or body.get("decision") not in ("approve", "redo"):
            return None, "unknown model or decision"
        return {"type": "asset", "asset": a["id"], "name": a["name"], "decision": body["decision"], "note": note.strip()}, None
    if kind == "approve":
        p = next((x for x in launch_proposals(project) if x["id"] == body.get("id")), None)
        if p is None or body.get("decision") not in ("yes", "no"):
            return None, "unknown proposal or decision"
        return {"type": "approve", "proposal": p["id"], "decision": body["decision"], "text": p["text"], "note": note.strip()}, None
    if kind == "gdd_decide":
        p = next((x for x in gdd_proposals(project) if x["id"] == body.get("id")), None)
        if p is None or body.get("status") not in ("accettata", "rifiutata"):
            return None, "unknown GDD proposal or status"
        if body["status"] == "accettata" and p["aboveDial"]:
            return None, "this proposal is above the level you chose"
        return {"type": "gdd_decide", "proposal": p["id"], "status": body["status"], "title": p["title"], "note": note.strip()}, None
    if kind == "rerun":
        g = gates(project)
        r = next((x for x in waiting(project, tasks(project), g)["reruns"] if x["kind"] == body.get("kind") and x["id"] == body.get("id")), None)
        if r is None:
            return None, "nothing to run again with that name"
        return {"type": "rerun", "kind": r["kind"], "ref": r["id"], "title": r["title"], "note": note.strip()}, None
    if kind == "market_check":
        info = launch(project)
        if info["exists"] or not info["skillInstalled"]:
            return None, "market check is not available"
        return {"type": "market_check"}, None
    return None, "unknown command"


# ---------------------------------------------------------------- state and server

def build_state(project):
    t = tasks(project)
    m = media(project, set(t["ids"]))
    files = watched_files(project, m["items"])
    recent = [(f[2], os.path.basename(f[0])) for f in files if f[1] in ("progress", "gates") or f[0].endswith("GAME_TASKS.md")]
    recent.extend((i["t"], i["name"]) for i in m["items"][:1])
    last = max(recent, default=(0, ""))
    g = gates(project)
    # a FAIL replaced by a newer PASS is counted apart, not among the FAIL
    verdicts = {v: sum(1 for x in g if x["verdict"] == v and not x["supersededBy"]) for v in VERDICTS + ("other",)}
    summary = {"total": t["total"], "done": len(t["done"]), "running": len(t["active"]), "inferred": len(t["inferred"]),
               "blocked": len(t["blocked"]), "needs": len(t["needs"]), "built": len(t["built"]), "open": t["open"],
               "gates": len(g), "verdicts": verdicts, "superseded": sum(1 for x in g if x["supersededBy"])}
    dec = decision_rows(project)
    rows = parse_rows(read(gp.read_path(project, "GAME_TASKS.md")))
    gd = git_dir(project)
    log = git_log(gd) if gd else []
    return {"project": os.path.basename(os.path.abspath(project)), "tasks": t, "gates": g, "decisions": [d["text"] for d in dec],
            "decisionRows": dec, "summary": summary, "lint": lint_alerts(project), "changes": recent_changes(files),
            "git": git_info(project, files, log), "today": timeline(t["rows"], g, m["items"], log),
            "finalGame": final_game(project, t["rows"], dec), "show": show(project, t, m), "signature": signature(project),
            "engineGaps": engine_gaps(project), "media": m, "performance": performance(project), "launch": launch(project),
            "listening": listening(project), "pending": pending(project),
            "estimate": estimate(project, rows), "timeline": timeline_bars(project, rows), "waiting": waiting(project, t, g),
            "manual": manual_rows(project), "direction": direction_view(project), "lan": LAN.get(os.path.abspath(project), ""),
            "lastActivity": {"time": when(last[0]), "file": last[1]} if last[0] else None}


class Handler(BaseHTTPRequestHandler):
    project = "."
    token = ""
    port = 0
    access = ""   # --lan only: the secret of the phone link; empty = this computer only

    def log_message(self, *args):
        pass

    def host_ok(self):
        # A foreign site cannot reach the panel through DNS rebinding: only our own address is accepted.
        local = self.headers.get("Host") in ("127.0.0.1:%d" % self.port, "localhost:%d" % self.port)
        if local and self.client_address[0] in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
            return True
        # --lan: another device of the home network gets in only with the secret of the phone link (cookie set on first visit)
        return bool(self.access) and secrets.compare_digest(self.key_seen(), self.access)

    def key_seen(self):
        m = re.search(r"(?:^|;\s*)panel_k=([\w-]+)", self.headers.get("Cookie") or "")
        return m.group(1) if m else ""

    def lan_login(self):
        """First visit from the phone link: ?k=SECRET becomes an HttpOnly cookie, then the URL loses the secret."""
        if not self.access:
            return False
        url = urlparse(self.path)
        k = parse_qs(url.query).get("k", [""])[0]
        if not k or not secrets.compare_digest(k, self.access):
            return False
        self.send_response(303)
        self.send_header("Location", url.path or "/")
        self.send_header("Set-Cookie", "panel_k=%s; HttpOnly; SameSite=Strict; Path=/; Max-Age=2592000" % self.access)
        self.send_header("Content-Length", "0")
        self.end_headers()
        return True

    def send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", (extra or {}).pop("Cache-Control", "no-store"))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def fail(self, code, message):
        self.send(code, json.dumps({"error": message}).encode())

    def do_GET(self):
        if self.lan_login():
            return
        if not self.host_ok():
            return self.fail(403, "bad host")
        url = urlparse(self.path)
        if url.path == "/favicon.ico":
            return self.send(204, b"", "image/x-icon")
        if url.path == "/":
            page = read(PAGE).replace("__TOKEN__", self.token).encode()
            csp = "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'"
            return self.send(200, page, "text/html; charset=utf-8", {"Content-Security-Policy": csp})
        if url.path == "/api/state":
            # Polled every few seconds: an unchanged state answers 304 with no body (the browser revalidates by ETag).
            body = json.dumps(build_state(self.project)).encode()
            tag = '"%s"' % hashlib.sha1(body).hexdigest()[:20]
            if self.headers.get("If-None-Match") == tag:
                return self.send(304, b"", extra={"ETag": tag, "Cache-Control": "no-cache"})
            return self.send(200, body, extra={"ETag": tag, "Cache-Control": "no-cache"})
        if url.path == "/api/sig":
            # The cheap poll: file times and sizes only. The page asks for /api/state when this changes.
            return self.send(200, json.dumps({"signature": signature(self.project)}).encode(),
                             extra={"X-Panel-Project": project_id(self.project)})
        if url.path == "/img":
            return self.image(parse_qs(url.query).get("p", [""])[0])
        if url.path == "/file":
            path = source_path(self.project, parse_qs(url.query).get("p", [""])[0])
            if path:
                # Read only, shown as plain text in a sandbox: a file cannot run anything in the panel's origin.
                with open(path, "rb") as f:
                    return self.send(200, f.read(), "text/plain; charset=utf-8", {"Content-Security-Policy": "sandbox"})
        if url.path.startswith("/launch/") and url.path[8:] in LAUNCH_PAGES:
            path = os.path.join(self.project, "launch", url.path[8:])
            if inside(path, os.path.realpath(os.path.join(self.project, "launch"))) and os.path.isfile(path):
                # Sandboxed: a generated page runs without our origin, so it cannot read the token.
                with open(path, "rb") as f:
                    return self.send(200, f.read(), "text/html; charset=utf-8", {"Content-Security-Policy": "sandbox allow-scripts"})
        self.fail(404, "not found")

    def image(self, rel):
        path = os.path.join(self.project, *rel.split("/"))
        allowed = any(media_root(self.project, r) and inside(path, media_root(self.project, r)) for r in MEDIA_ROOTS)
        if not rel or ".." in rel.split("/") or os.path.isabs(rel) or not rel.lower().endswith(IMAGE_EXT) or not allowed or not os.path.isfile(path):
            return self.fail(404, "not found")
        with open(path, "rb") as f:
            # The page adds ?v=<file time> to each image URL, so a cached copy is never shown after the file changes.
            self.send(200, f.read(), mimetypes.guess_type(path)[0] or "application/octet-stream", {"Cache-Control": "private, max-age=3600"})

    def do_POST(self):
        if not self.host_ok() or self.headers.get("X-Panel-Token") != self.token:
            return self.fail(403, "forbidden")
        if urlparse(self.path).path != "/api/command":
            return self.fail(404, "not found")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size > 8192:
                return self.fail(413, "too large")
            body = json.loads(self.rfile.read(size))
        except ValueError:
            return self.fail(400, "bad request")
        command, error = validate_command(self.project, body if isinstance(body, dict) else {})
        if error:
            return self.fail(409, error)
        self.send(200, json.dumps({"id": enqueue(self.project, command)}).encode())


def make_server(project, port, lan=False):
    """Binds 127.0.0.1 only; with lan=True every address, but other devices need the secret of the phone link.
    Without an explicit port it takes the first free one from 8765."""
    token = secrets.token_urlsafe(24)
    last = None
    for candidate in ([port] if port else range(8765, 8785)):
        try:
            server = ThreadingHTTPServer(("0.0.0.0" if lan else "127.0.0.1", candidate), type("PanelHandler", (Handler,), {}))
        except OSError as e:
            last = e
            continue
        h = server.RequestHandlerClass
        h.project, h.token, h.port = os.path.abspath(project), token, server.server_address[1]
        if lan:
            h.access = secrets.token_urlsafe(18)
            LAN[h.project] = "http://%s:%d/?k=%s" % (lan_ip(), h.port, h.access)
        return server
    raise SystemExit("no free port: %s" % last)


LAN = {}   # project -> phone link, only inside the server process started with --lan


def lan_ip():
    """This computer's address on the home network (a UDP socket is connected, nothing is sent)."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def manual_rows(project):
    """Task rows whose Stato changed outside tasks.py (tasks.manual_changes); [] when tasks.py is older or missing."""
    try:
        import tasks as _tasks
        fn = getattr(_tasks, "manual_changes", None)
        return list(fn(project))[:50] if fn else []
    except Exception:
        return []


# ---------------------------------------------------------------- background start (--ensure)

def project_id(project):
    """Which project a running panel serves, without putting its path on the wire."""
    return hashlib.sha1(os.path.normcase(os.path.abspath(project)).encode("utf-8")).hexdigest()[:16]


def running(project):
    """The URL of this project's panel when one answers on the port it recorded, else None."""
    try:
        with open(os.path.join(project, RUNNING), encoding="utf-8") as f:
            info = json.load(f)
        url = "http://127.0.0.1:%d/" % int(info["port"])
        with urlopen(url + "api/sig", timeout=2) as r:
            return url if r.headers.get("X-Panel-Project") == project_id(project) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def record_running(project, server):
    path = os.path.join(project, RUNNING)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    port = server.server_address[1]
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"pid": os.getpid(), "port": port, "url": "http://127.0.0.1:%d/" % port,
                   "phone": LAN.get(os.path.abspath(project), ""), "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, f)


def forget_running(project):
    path = os.path.join(project, RUNNING)
    try:
        with open(path, encoding="utf-8") as f:
            mine = json.load(f).get("pid") == os.getpid()
        if mine:
            os.remove(path)
    except (OSError, ValueError):
        pass


def phone_link(project):
    try:
        with open(os.path.join(project, RUNNING), encoding="utf-8") as f:
            return json.load(f).get("phone", "")
    except (OSError, ValueError):
        return ""


def ensure(project, port=0, open_browser=False, wait=15.0, lan=False):
    """Idempotent: the parent calls it at every start and resume; a second call finds the first panel and only prints it."""
    url = running(project)
    if url:
        return url, False
    os.makedirs(os.path.join(project, ".gds"), exist_ok=True)
    cmd = [sys.executable, os.path.abspath(__file__), "--project", os.path.abspath(project)] + (["--port", str(port)] if port else [])         + (["--lan"] if lan else [])
    kw = {"stdin": subprocess.DEVNULL, "close_fds": True, "env": dict(os.environ, PYTHONDONTWRITEBYTECODE="1")}   # no __pycache__ inside the skill
    if os.name == "nt":   # survives the shell that started it, no console window
        kw["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000   # DETACHED_PROCESS | NEW_PROCESS_GROUP | NO_WINDOW
    else:
        kw["start_new_session"] = True
    with open(os.path.join(project, ".gds", "panel.log"), "ab") as log:
        subprocess.Popen(cmd, stdout=log, stderr=log, **kw)
    end = time.time() + wait
    while time.time() < end:
        url = running(project)
        if url:
            if open_browser:
                import webbrowser
                webbrowser.open(url)
            return url, True
        time.sleep(0.2)
    raise SystemExit("the panel did not start: see %s" % os.path.join(project, ".gds", "panel.log"))


def stop(project):
    """Stops this project's panel only: the pid is trusted only while its port still answers for this project."""
    path = os.path.join(project, RUNNING)
    try:
        with open(path, encoding="utf-8") as f:
            pid = int(json.load(f)["pid"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    alive = running(project)
    try:
        os.remove(path)
    except OSError:
        pass
    if not alive:
        return False
    import signal
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        return False
    return True


def main():
    ap = argparse.ArgumentParser(description="Local web panel of a game project (127.0.0.1 only).")
    ap.add_argument("--project", default=".", help="game project folder (default: current folder)")
    ap.add_argument("--port", type=int, default=0, help="port (default: first free from 8765)")
    ap.add_argument("--heartbeat", nargs="?", const=0, type=int, metavar="SECONDS",
                    help="mark Claude as listening: once, or every 30 s for SECONDS, then exit")
    ap.add_argument("--drain", action="store_true", help="print and empty the command queue")
    ap.add_argument("--ensure", action="store_true", help="start in the background unless already running; print the URL")
    ap.add_argument("--open", action="store_true", help="with --ensure: open the browser when the panel is started")
    ap.add_argument("--stop", action="store_true", help="stop the background panel of this project")
    ap.add_argument("--lan", action="store_true", help="also reachable from the phone on the home network, with a secret link")
    ap.add_argument("--ask", metavar="QUESTION", help="put a question for the owner on the panel (answer arrives with --drain)")
    ap.add_argument("--options", default="", help="with --ask: choices separated by |")
    ap.add_argument("--images", default="", help="with --ask: one picture per choice, separated by | (inside .gds/screenshots)")
    ap.add_argument("--id", default="", help="with --ask: a stable id (default: a new one)")
    ap.add_argument("--task", default="", help="with --ask: the task the question belongs to")
    args = ap.parse_args()
    if not os.path.isdir(args.project):
        raise SystemExit("not a folder: %s" % args.project)
    if args.ensure:
        url, started = ensure(args.project, args.port, args.open, lan=args.lan)
        touch_heartbeat(args.project)
        print(url + ("  (started)" if started else "  (already running)"), flush=True)
        phone = phone_link(args.project)
        if phone:
            print("phone (same Wi-Fi, keep it private): " + phone, flush=True)
        elif args.lan and not started:
            print("already running without --lan: --stop, then --ensure --lan", flush=True)
        return
    if args.ask:
        try:
            print(ask(args.project, args.ask, args.options.split("|") if args.options else [], args.id or None, args.task or None,
                      args.images.split("|") if args.images else []))
        except ValueError as e:
            ap.error(str(e))
        return
    if args.stop:
        print("stopped" if stop(args.project) else "not running")
        return
    if args.drain:
        answered = []
        for line in drain(args.project):
            print(line)
            try:
                c = json.loads(line)
                apply_drained(args.project, c)
                if c.get("type") == "ask_answer":
                    answered.append(c.get("question_id"))
            except ValueError:
                pass
        mark_answered(args.project, answered)
        return
    if args.heartbeat is not None:
        end = time.time() + args.heartbeat
        touch_heartbeat(args.project)
        while time.time() + 30 < end:
            time.sleep(30)
            touch_heartbeat(args.project)
        return
    server = make_server(args.project, args.port, args.lan)
    record_running(args.project, server)
    print("http://127.0.0.1:%d/" % server.server_address[1], flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        forget_running(args.project)


if __name__ == "__main__":
    main()
