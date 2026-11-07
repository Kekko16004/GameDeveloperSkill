#!/usr/bin/env python3
"""tasks.py: the only way the parent changes GAME_TASKS.md, so the registry, the panel and the client's todo list never lag.

  python tasks.py --project DIR list   [--json]             every row with its state
  python tasks.py --project DIR ready  [--json]             open rows whose dependencies are all done
  python tasks.py --project DIR start  ID [ID ...]          -> [/] + Inizio HH:MM (when a worker is launched)
  python tasks.py --project DIR done   ID [ID ...] [--min N] -> [x] + Durata in minutes (when its gate is verified)
  python tasks.py --project DIR block  ID --reason TEXT     -> [!] + reason in Note (after 2 retries)
  python tasks.py --project DIR reopen ID [ID ...]          -> [ ] (Inizio and Durata cleared)
  python tasks.py --project DIR sync   [--json]             recompute "Stato Globale" only
  python tasks.py --project DIR todo   [--json] [--done N]  the client's todo list: running, ready, last N done (default 10)
  python tasks.py self-test

IDs may be written TASK-021 or 021. Every change rewrites "Stato Globale" (totale, fatti, %, in corso, bloccati, tempo totale)
and prints one progress line, e.g. "✓ TASK-021 fatto (12 min) · 23/68 (34%) · in corso 3 · pronti: TASK-030, TASK-031".
Only the Stato, Inizio, Durata and Note cells of the named rows are touched; every other line of the file stays as it is.
Standard library only. Writes are atomic (temp file + replace, retried while the panel is reading the file).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time

MARK = {"open": "[ ]", "active": "[/]", "done": "[x]", "blocked": "[!]"}
ICON = {"done": "✓", "active": "◐", "blocked": "⚠", "open": "○"}


# ---------------------------------------------------------------------------------------------------- parsing
def split_row(line: str) -> list[str]:
    """Cells of a table row. A pipe splits only outside `code` and when not escaped with a backslash."""
    text, cells, cur, code, i = line.strip()[1:], [], [], False, 0
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text) and text[i + 1] == "|":
            cur.append("\\|")
            i += 2
            continue
        if ch == "`":
            code = not code
        if ch == "|" and not code:
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    return cells


def join_row(cells: list[str]) -> str:
    # the last split cell is the empty one after the closing pipe
    body = cells[:-1] if cells and cells[-1] == "" else cells
    return "|" + "|".join(f" {c} " if c else " " for c in body) + "|"


def state_of(status: str) -> str:
    s = status.lower()
    if s.startswith("[x]"):
        return "done"
    if s.startswith(("[/]", "[~]")):
        return "active"
    if s.startswith("[!]"):
        return "blocked"
    return "open"


def norm_id(token: str) -> str:
    t = token.strip().upper()
    return t if t.startswith("TASK-") else "TASK-" + t


class Registry:
    def __init__(self, path: str):
        self.path = path
        with open(path, encoding="utf-8", newline="") as f:
            raw = f.read()
        self.newline = "\r\n" if "\r\n" in raw else "\n"             # kept as found: a CRLF file stays CRLF
        self.lines = raw.replace("\r\n", "\n").split("\n")
        self.cols, self.rows = {}, {}          # rows: id -> line index
        for i, line in enumerate(self.lines):
            if not line.startswith("|"):
                continue
            cells = split_row(line)
            low = [c.lower() for c in cells]
            if low and low[0] == "id" and any(c in ("stato", "status") for c in low):
                self.cols = {}
                for j, c in enumerate(low):
                    for key, names in (("name", ("descri", "task", "name")), ("evidence", ("evidenz", "evidence")),
                                       ("deps", ("dipend", "depend")), ("status", ("stato", "status")),
                                       ("start", ("inizio", "start")), ("dur", ("durata", "duration")),
                                       ("note", ("note",)), ("track", ("fase", "track", "phase"))):
                        if key not in self.cols and any(c.startswith(n) for n in names):
                            self.cols[key] = j
                continue
            if self.cols and cells and cells[0].upper().startswith("TASK-") and len(cells) > self.cols["status"]:
                self.rows[cells[0].upper()] = i
        if not self.rows:
            raise SystemExit(f"nessuna riga TASK- con colonna Stato in {path}")

    def cells(self, tid: str) -> list[str]:
        return split_row(self.lines[self.rows[tid]])

    def get(self, tid: str, key: str) -> str:
        c = self.cells(tid)
        k = self.cols.get(key)
        return c[k] if k is not None and k < len(c) else ""

    def set(self, tid: str, **values):
        c = self.cells(tid)
        for key, val in values.items():
            k = self.cols.get(key)
            if k is None:
                continue
            while len(c) <= k:
                c.append("")
            c[k] = val.replace("|", "/")
        self.lines[self.rows[tid]] = join_row(c)

    def resolve(self, token: str) -> str | None:
        """TASK-021, task-021, 021 and 21 all name the same row."""
        tid = norm_id(token)
        if tid in self.rows:
            return tid
        num = tid[5:]
        if num.isdigit():
            return next((r for r in self.rows if r[5:].isdigit() and int(r[5:]) == int(num)), None)
        return None

    def find(self, token: str) -> str:
        tid = self.resolve(token)
        if tid is None:
            raise SystemExit(f"{norm_id(token)} non è nel registro")
        return tid

    def deps(self, tid: str) -> list[str]:
        out = []
        for t in re.split(r"[,;\s]+", self.get(tid, "deps")):
            t = t.strip().strip("`")
            if not t or t in ("-", "—"):
                continue
            if t.lower() in ("tutti", "all"):
                return [r for r in self.rows if r != tid and not self._after(r, tid)]
            cand = self.resolve(t)
            if cand:
                out.append(cand)
        return out

    def _after(self, a: str, b: str) -> bool:
        return self.rows[a] > self.rows[b]

    def state(self, tid: str) -> str:
        return state_of(self.get(tid, "status"))

    def table(self) -> list[dict]:
        out = []
        for tid in self.rows:
            out.append({"id": tid, "title": short(self.get(tid, "name")), "track": self.get(tid, "track"),
                        "state": self.state(tid), "status": self.get(tid, "status"), "start": self.get(tid, "start"),
                        "minutes": minutes(self.get(tid, "dur")), "deps": self.deps(tid), "evidence": self.get(tid, "evidence")})
        return out

    def ready(self) -> list[str]:
        return [t for t in self.rows if self.state(t) == "open"
                and all(self.state(d) == "done" for d in self.deps(t))]

    def save(self):
        self.lines = refresh_summary(self.lines, self.table())
        text = self.newline.join(self.lines)
        d = os.path.dirname(os.path.abspath(self.path))
        fd, tmp = tempfile.mkstemp(prefix=".tasks-", suffix=".md", dir=d)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        for attempt in range(20):           # the panel may hold the file open for a moment (Windows)
            try:
                os.replace(tmp, self.path)
                return
            except PermissionError:
                time.sleep(0.05 * (attempt + 1))
        os.remove(tmp)
        raise SystemExit(f"impossibile scrivere {self.path}: file bloccato")


def short(text: str) -> str:
    text = re.sub(r"^\[[A-Z-]+\]\s*", "", text).strip()
    head = re.split(r":\s|\s—\s", text, maxsplit=1)[0]
    return head if len(head) <= 70 else head[:69] + "…"


def minutes(text: str) -> int:
    m = re.search(r"\d+", text or "")
    return int(m.group()) if m else 0


def refresh_summary(lines: list[str], rows: list[dict]) -> list[str]:
    total = len(rows)
    done = sum(r["state"] == "done" for r in rows)
    active = sum(r["state"] == "active" for r in rows)
    blocked = sum(r["state"] == "blocked" for r in rows)
    pct = round(100 * done / total) if total else 0
    spent = sum(r["minutes"] for r in rows)
    head = f"- **Totale:** {total} · **Fatti:** {done} ({pct}%) · **In corso:** {active} · **Bloccati:** {blocked}"
    tot = f"- **Tempo totale:** {spent} min" + (f" ({spent // 60} h {spent % 60:02d} min)" if spent >= 60 else "")
    out = list(lines)
    for i, line in enumerate(out):
        if line.startswith("- **Totale:**"):
            out[i] = head
        elif line.startswith("- **Tempo totale:**"):
            out[i] = tot
    return out


# ---------------------------------------------------------------------------------------------------- report
def progress_line(reg: Registry, changed: list[str]) -> str:
    rows = reg.table()
    done = sum(r["state"] == "done" for r in rows)
    pct = round(100 * done / len(rows)) if rows else 0
    active = [r["id"] for r in rows if r["state"] == "active"]
    ready = reg.ready()
    parts = []
    for tid in changed:
        st = reg.state(tid)
        word = {"done": "fatto", "active": "avviato", "blocked": "bloccato", "open": "riaperto"}[st]
        extra = f" ({minutes(reg.get(tid, 'dur'))} min)" if st == "done" and reg.get(tid, "dur") else ""
        parts.append(f"{ICON[st]} {tid} {word}{extra}")
    tail = f"{done}/{len(rows)} ({pct}%) · in corso {len(active)}"
    if ready:
        tail += " · pronti: " + ", ".join(ready[:6]) + (" …" if len(ready) > 6 else "")
    elif not active and done < len(rows):
        tail += " · nessun task pronto"
    return " · ".join(parts + [tail])


def todo_items(reg: Registry, last_done: int = 10) -> list[dict]:
    """The list the parent mirrors into the client's todo tool: running first, then ready, then the last done
    (registry order), plus one summary line so the total stays visible when older done rows are left out."""
    rows = {r["id"]: r for r in reg.table()}
    items = [dict(id=t, content=f"{t} {rows[t]['title']}", status="in_progress") for t in rows if rows[t]["state"] == "active"]
    items += [dict(id=t, content=f"{t} {rows[t]['title']}", status="pending") for t in reg.ready()]
    done = [t for t in rows if rows[t]["state"] == "done"]
    if len(done) > last_done:
        items.append(dict(id="DONE", content=f"{len(done) - last_done} task fatti prima (totale {len(done)}/{len(rows)})", status="completed"))
        done = done[len(done) - last_done:] if last_done else []
    items += [dict(id=t, content=f"{t} {rows[t]['title']}", status="completed") for t in done]
    return items


def now_hm() -> str:
    return time.strftime("%H:%M")


def elapsed(start: str, end: str) -> int | None:
    m1, m2 = re.match(r"(\d{1,2}):(\d{2})", start or ""), re.match(r"(\d{1,2}):(\d{2})", end)
    if not (m1 and m2):
        return None
    a = int(m1.group(1)) * 60 + int(m1.group(2))
    b = int(m2.group(1)) * 60 + int(m2.group(2))
    return (b - a) % (24 * 60) or 1


# ---------------------------------------------------------------------------------------------------- commands
def registry(project: str) -> Registry:
    path = os.path.join(project, "GAME_TASKS.md")
    if not os.path.exists(path):
        raise SystemExit(f"GAME_TASKS.md non trovato in {os.path.abspath(project)}")
    return Registry(path)


def cmd_list(a):
    reg = registry(a.project)
    rows = reg.table()
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(f"{ICON[r['state']]} {r['id']}  {r['status']:<4}  {r['title']}")
        print(progress_line(reg, []))
    return 0


def cmd_ready(a):
    reg = registry(a.project)
    ids = reg.ready()
    if a.json:
        print(json.dumps([dict(id=t, title=short(reg.get(t, "name")), track=reg.get(t, "track")) for t in ids], ensure_ascii=False))
    else:
        for t in ids:
            print(f"{t}  {short(reg.get(t, 'name'))}")
        if not ids:
            print("nessun task pronto")
    return 0


def change(a, fn):
    reg = registry(a.project)
    ids = [reg.find(t) for t in a.ids]
    warns = []
    for tid in ids:
        w = fn(reg, tid)
        if w:
            warns.append(w)
    reg.save()
    for w in warns:
        print("attenzione: " + w, file=sys.stderr)
    print(progress_line(reg, ids))
    return 0


def cmd_start(a):
    def fn(reg, tid):
        if reg.state(tid) == "done":
            return f"{tid} era già [x]: riaperto e avviato"
        waiting = [d for d in reg.deps(tid) if reg.state(d) != "done"]
        reg.set(tid, status=MARK["active"], start=now_hm(), dur="")
        return f"{tid} avviato prima di {', '.join(waiting)}" if waiting else None
    return change(a, fn)


def cmd_done(a):
    def fn(reg, tid):
        mins = a.min if a.min is not None else elapsed(reg.get(tid, "start"), now_hm())
        reg.set(tid, status=MARK["done"], dur=str(mins) if mins is not None else reg.get(tid, "dur"))
        missing = [p for p in re.findall(r"docs/[\w./-]+\.\w+", reg.get(tid, "evidence"))
                   if not os.path.exists(os.path.join(a.project, *p.split("/")))]
        return f"{tid}: evidenza non trovata su disco: {', '.join(missing)}" if missing else None
    return change(a, fn)


def cmd_block(a):
    def fn(reg, tid):
        mins = elapsed(reg.get(tid, "start"), now_hm())
        note = reg.get(tid, "note")
        reason = "bloccato: " + a.reason.strip()
        reg.set(tid, status=MARK["blocked"], note=(note + " · " if note else "") + reason,
                dur=str(mins) if mins is not None else reg.get(tid, "dur"))
    return change(a, fn)


def cmd_reopen(a):
    return change(a, lambda reg, tid: reg.set(tid, status=MARK["open"], start="", dur=""))


def cmd_sync(a):
    reg = registry(a.project)
    reg.save()
    if a.json:
        rows = reg.table()
        print(json.dumps({s: sum(r["state"] == s for r in rows) for s in MARK} | {"total": len(rows)}))
    else:
        print(progress_line(reg, []))
    return 0


def cmd_todo(a):
    reg = registry(a.project)
    items = todo_items(reg, a.done if a.done is not None else 10)
    if a.json:
        print(json.dumps(items, ensure_ascii=False))
    else:
        mark = {"in_progress": "◐", "pending": "○", "completed": "✓"}
        for it in items:
            print(f"{mark[it['status']]} {it['content']}")
    return 0


# ---------------------------------------------------------------------------------------------------- self-test
SAMPLE = """# GAME_TASKS — Registro Task

## Stato Globale
- **Totale:** 0 · **Fatti:** 0 (0%) · **In corso:** 0 · **Bloccati:** 0
- **Ultimo checkpoint:** nessuno
- **Tempo totale:** 0 min

| ID | Fase | Descrizione | Spec / File | Evidenza | Dipende | Ed | Stato | Inizio | Durata | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| TASK-001 | SETUP | Attach progetto: `a | b` resta | `x/` | docs/gates/04-project.md | | sì | [ ] | | | |
| TASK-002 | SETUP | Input actions | `y/` | console 0 | 001 | sì | [ ] | | | |
| TASK-003 | KIT | Fetch kit | `z` | gate | 001, 002 | no | [ ] | | | nota vecchia |
| TASK-090 | QA | Playtest | `q` | PNG | tutti | sì | [ ] | | | |
"""


LF, CRLF = chr(10), chr(13) + chr(10)


def _text(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def self_test() -> int:
    d = tempfile.mkdtemp()
    p = os.path.join(d, "GAME_TASKS.md")
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(SAMPLE.replace(LF, CRLF))
    ns = lambda **k: argparse.Namespace(project=d, json=False, min=None, reason="", **k)
    reg = Registry(p)
    assert list(reg.rows) == ["TASK-001", "TASK-002", "TASK-003", "TASK-090"], reg.rows
    assert reg.ready() == ["TASK-001"]
    assert reg.deps("TASK-090") == ["TASK-001", "TASK-002", "TASK-003"]
    cmd_start(ns(ids=["1"]))
    reg = Registry(p)
    assert reg.state("TASK-001") == "active" and re.match(r"\d\d:\d\d", reg.get("TASK-001", "start"))
    assert "`a | b` resta" in _text(p)            # a pipe inside backticks is not a column
    assert "**In corso:** 1" in _text(p)
    a = ns(ids=["TASK-001"]); a.min = 7
    cmd_done(a)
    reg = Registry(p)
    assert reg.state("TASK-001") == "done" and reg.get("TASK-001", "dur") == "7"
    assert reg.ready() == ["TASK-002"]
    text = _text(p)
    assert "**Totale:** 4 · **Fatti:** 1 (25%) · **In corso:** 0 · **Bloccati:** 0" in text and "**Tempo totale:** 7 min" in text
    a = ns(ids=["002"]); a.reason = "licenza mancante"
    cmd_block(a)
    reg = Registry(p)
    assert reg.state("TASK-002") == "blocked" and "bloccato: licenza mancante" in reg.get("TASK-002", "note")
    assert reg.ready() == []                                                # 003 waits on the blocked 002
    cmd_reopen(ns(ids=["2"]))
    assert Registry(p).state("TASK-002") == "open"
    items = todo_items(Registry(p))
    assert [i["status"] for i in items] == ["pending", "completed"] and items[0]["id"] == "TASK-002"
    assert [i["id"] for i in todo_items(Registry(p), 0)] == ["TASK-002", "DONE"]
    assert elapsed("23:50", "00:10") == 20 and elapsed("", "10:00") is None
    other = [l for l in SAMPLE.split("\n") if not l.startswith(("| TASK-", "- **Totale", "- **Tempo"))]
    now = _text(p).split("\n")
    assert all(l in now for l in other)                                     # nothing else in the file moved
    try:
        Registry(p).find("TASK-777")
        raise AssertionError("unknown id accepted")
    except SystemExit:
        pass
    with open(p, "rb") as f:
        assert f.read().count(CRLF.encode()) == SAMPLE.count(LF)                  # CRLF kept
    print("self-test OK")
    return 0


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Update GAME_TASKS.md (state, times, Stato Globale) and print the progress.")
    ap.add_argument("--project", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("list", "ready", "sync", "todo"):
        s = sub.add_parser(name)
        s.add_argument("--json", action="store_true")
        if name == "todo":
            s.add_argument("--done", type=int, help="how many done rows to list (default 10)")
    for name in ("start", "done", "reopen"):
        s = sub.add_parser(name)
        s.add_argument("ids", nargs="+")
        if name == "done":
            s.add_argument("--min", type=int, help="duration in minutes (default: now minus Inizio)")
    b = sub.add_parser("block")
    b.add_argument("ids", nargs="+")
    b.add_argument("--reason", required=True)
    sub.add_parser("self-test")
    a = ap.parse_args(argv)
    if a.cmd == "self-test":
        return self_test()
    for k in ("json", "min", "reason", "done"):
        if not hasattr(a, k):
            setattr(a, k, None)
    return {"list": cmd_list, "ready": cmd_ready, "start": cmd_start, "done": cmd_done, "block": cmd_block,
            "reopen": cmd_reopen, "sync": cmd_sync, "todo": cmd_todo}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
