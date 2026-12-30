#!/usr/bin/env python3
"""tasks.py: the only way the parent changes GAME_TASKS.md, so the registry, the panel and the client's todo list never lag.

  python tasks.py --project DIR list   [--json]             every row with its state
  python tasks.py --project DIR ready  [--json]             open rows whose dependencies are all done and whose decisions are taken
  python tasks.py --project DIR held   [--json]             rows that would be ready but wait for the designer, and for what
  python tasks.py --project DIR start  ID [ID ...]          -> [/] + Inizio HH:MM (when a worker is launched)
  python tasks.py --project DIR done   ID [ID ...] [--min N] -> [x] + Durata in minutes (when its gate is verified)
  python tasks.py --project DIR block  ID --reason TEXT     -> [!] + reason in Note (after 2 retries)
  python tasks.py --project DIR reopen ID [ID ...]          -> [ ] (Inizio and Durata cleared)
  python tasks.py --project DIR sync   [--json]             recompute "Stato Globale" only
  python tasks.py --project DIR todo   [--json] [--done N]  the client's todo list: running, ready, last N done (default 10)
  python tasks.py --project DIR verify [--json] [--quiet]   rows whose Stato changed outside tasks.py (exit 2 when any)
  python tasks.py --project DIR adopt                       accept those changes as the truth (journal: manual-adopted)
  python tasks.py --project DIR install-guard               git pre-commit hook in the game repo that runs verify (chains a foreign hook)
  python tasks.py --project DIR summary [--since ISO]       .gds/progress/SESSION-AAAA-MM-GG-HHMM.md: what happened, what is next, what is needed
  python tasks.py self-test

IDs may be written TASK-021 or 021. Every change rewrites "Stato Globale" (totale, fatti, %, in corso, bloccati, tempo totale)
and prints one progress line, e.g. "✓ TASK-021 fatto (12 min) · 23/68 (34%) · in corso 3 · pronti: TASK-030, TASK-031".
Only the Stato, Inizio, Durata and Note cells of the named rows are touched; every other line of the file stays as it is.
Standard library only. Writes are atomic (temp file + replace, retried while the panel is reading the file).

Guard (any AI host): every write also records .gds/tasks-stamp.json (Stato of every row + sha of the file) and appends
.gds/tasks-journal.jsonl ({ts, id, from, to, by, cmd}). A Stato that differs from the stamp was edited by hand (or by a worker):
`verify` lists it, every other command warns about it, the panel shows it, the git pre-commit hook and the Claude Code hook
(scripts/tasks_guard.py) stop on it. A hand edit stays flagged until `adopt` or a tasks.py command on that row.

Decisions (direction.py, .gds/direction.json): until the brief is approved only rows with `pre:brief` in Note go out (research, tool
checks, comparisons, the prototypes the designer chose). `needs:camera,characters.fur` in Note names the decisions a row depends on:
while one is open the row is held for every host, worker, serial run and resume. `start` and `done` refuse it (exit 2, nothing written).
A row the designer answers (`owner:ask`) can start, and closes only when its `needs:` are answered.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import direction as dr  # noqa: E402  (who decides what, and whether production may start)
import gds_paths as gp  # noqa: E402  (.gds/ working folder, old root files still read)
import time

MARK = {"open": "[ ]", "active": "[/]", "done": "[x]", "blocked": "[!]"}
ICON = {"done": "✓", "active": "◐", "blocked": "⚠", "open": "○"}
STAMP = os.path.join(".gds", "tasks-stamp.json")
JOURNAL = os.path.join(".gds", "tasks-journal.jsonl")
HOOK_MARK = "# gds-tasks-guard"
CHAINED = "pre-commit.gds-chained"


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
                                       ("note", ("note",)), ("track", ("fase", "track", "phase")), ("ed", ("ed",))):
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

    @property
    def project(self) -> str:
        """The game's folder: the registry sits in PROJECT/.gds/ (old projects: in PROJECT)."""
        d = os.path.dirname(os.path.abspath(self.path))
        return os.path.dirname(d) if os.path.basename(d) == gp.WORK else d

    def unblocked(self) -> list[str]:
        """Open rows whose dependencies are done, whatever the designer still has to say."""
        return [t for t in self.rows if self.state(t) == "open"
                and all(self.state(d) == "done" for d in self.deps(t))]

    def hold(self, tid: str, closing: bool = False) -> str:
        """Why this row waits for a decision of the designer; "" when it does not. A damaged direction file holds everything."""
        note = self.get(tid, "note")
        needs = [t for m in re.findall(r"\bneeds:([\w.,-]+)", note) for t in dr.split(m)]
        asks = bool(re.search(r"\bowner:ask\b", note))
        if asks and not closing:
            return ""                                                   # asking is how the decision gets taken
        try:
            g = dr.gate(self.project, needs, before_brief=asks or bool(re.search(r"\bpre:brief\b", note)))
        except dr.Refused as e:
            return str(e)
        return "" if g["ok"] else g["reason"]

    def ready(self) -> list[str]:
        return [t for t in self.unblocked() if not self.hold(t)]

    def held(self) -> dict[str, str]:
        return {t: why for t in self.unblocked() for why in [self.hold(t)] if why}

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


# ---------------------------------------------------------------------------------------------------- guard
def file_sha(path: str) -> str:
    try:
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()
    except OSError:
        return ""


def statuses(reg: Registry) -> dict:
    return {tid: reg.get(tid, "status").strip() for tid in reg.rows}


def read_stamp(project: str) -> dict | None:
    try:
        with open(os.path.join(project, STAMP), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) and isinstance(data.get("rows"), dict) else None
    except (OSError, ValueError):
        return None


def diff_rows(stamp_rows: dict, now_rows: dict) -> list[dict]:
    """Rows whose Stato is not the one tasks.py last wrote. A new row is fine while it is still open ([ ]):
    task-decomposition and the gate plans add rows; a row born done, running or blocked, or a row that disappeared, is not."""
    out = []
    for tid, now in now_rows.items():
        if tid in stamp_rows:
            if stamp_rows[tid] != now:
                out.append({"id": tid, "stamp": stamp_rows[tid], "now": now})
        elif state_of(now) != "open":
            out.append({"id": tid, "stamp": None, "now": now})
    for tid, was in stamp_rows.items():
        if tid not in now_rows:
            out.append({"id": tid, "stamp": was, "now": None})
    return out


def manual_changes(project: str) -> list[dict]:
    """[{"id", "stamp", "now"}] for every row whose Stato was changed outside tasks.py. Read only and cheap:
    no stamp yet (tasks.py never ran) or an unchanged file (same sha) returns [] without parsing the table."""
    stamp = read_stamp(project)
    path = tasks_path(project)
    if stamp is None or not os.path.exists(path) or file_sha(path) == stamp.get("sha"):
        return []
    try:
        reg = Registry(path)
    except SystemExit:
        return []
    return diff_rows(stamp["rows"], statuses(reg))


def write_stamp(reg: Registry, rows: dict, flagged: bool = False) -> None:
    """flagged: some hand edits are still open, so the sha is left empty and every check parses the table."""
    path = os.path.join(reg.project, STAMP)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"sha": "" if flagged else file_sha(reg.path), "written": dt.datetime.now().isoformat(timespec="seconds"), "rows": rows}, f, ensure_ascii=False)
    os.replace(tmp, path)


def journal(project: str, entries: list[dict]) -> None:
    if not entries:
        return
    path = os.path.join(project, JOURNAL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ts = dt.datetime.now().isoformat(timespec="seconds")
    with open(path, "a", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(dict({"ts": ts}, **e), ensure_ascii=False) + "\n")


def read_journal(project: str) -> list[dict]:
    out = []
    try:
        with open(os.path.join(project, JOURNAL), encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def save_tracked(reg: Registry, before: dict, cmd: str, touched: list[str], manual: list[dict]) -> None:
    """Save the file, journal what this command changed, and re-stamp. Rows changed by hand and not touched by this
    command keep their old stamp, so they stay flagged until `adopt`: a later command never launders a hand edit."""
    reg.save()
    project = reg.project
    after = statuses(reg)
    journal(project, [{"id": t, "from": before.get(t), "to": after.get(t), "by": "tasks.py", "cmd": cmd}
                      for t in touched if before.get(t) != after.get(t)])
    old = (read_stamp(project) or {}).get("rows", {})
    keep = {m["id"] for m in manual} - set(touched)
    rows = {t: (old[t] if t in keep and t in old else s) for t, s in after.items()}
    for m in manual:                                   # a flagged new row stays flagged too
        if m["id"] in keep and m["id"] not in old:
            rows.pop(m["id"], None)
    write_stamp(reg, rows, flagged=bool(keep))


def warn_manual(project: str) -> list[dict]:
    found = manual_changes(project)
    if found:
        print("attenzione: Stato cambiato fuori da tasks.py: " + ", ".join(
            f"{m['id']} {m['stamp'] or '(nuova)'} → {m['now'] or '(tolta)'}" for m in found)
            + " · `tasks.py verify` per il dettaglio, `tasks.py adopt` se era voluto", file=sys.stderr)
    return found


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
        held = reg.held()
        tail += f" · {len(held)} task aspettano una scelta del designer: {next(iter(held.values()))}" if held else " · nessun task pronto"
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
def tasks_path(project: str) -> str:
    """GAME_TASKS.md: .gds/GAME_TASKS.md, or the old one at the project root (updated where it is)."""
    return gp.read_path(project, "GAME_TASKS.md")


def registry(project: str) -> Registry:
    path = tasks_path(project)
    if not os.path.exists(path):
        raise SystemExit(f"GAME_TASKS.md non trovato in {os.path.abspath(project)}")
    rescue_guard_files(project)
    return Registry(path)


def rescue_guard_files(project: str) -> None:
    """Before 5.3 a registry in .gds/ had its stamp and journal written in .gds/.gds/, where nothing read them. Bring them back once."""
    for rel in (STAMP, JOURNAL):
        lost, right = os.path.join(project, gp.WORK, rel), os.path.join(project, rel)
        if os.path.isfile(lost) and not os.path.exists(right):
            os.replace(lost, right)
    try:
        os.rmdir(os.path.join(project, gp.WORK, gp.WORK))               # only when empty
    except OSError:
        pass


def cmd_list(a):
    warn_manual(a.project)
    reg = registry(a.project)
    rows = reg.table()
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(f"{ICON[r['state']]} {r['id']}  {r['status']:<4}  {r['title']}")
        print(progress_line(reg, []))
    return 0


def routing(reg, tid: str) -> dict:
    """What the parent needs to dispatch a ready task (references/specialists.md): editor or not, the specialist, the level it locks."""
    note = reg.get(tid, "note")
    agent = re.search(r"\bagent:([\w.-]+)", note)
    level = re.search(r"\blvl:([^\s,;|]+)", note)
    ed = reg.get(tid, "ed").strip().lower()
    return {"ed": ed in ("sì", "si", "yes", "y", "x") or ed.startswith("s"),
            "agent": agent.group(1) if agent else "", "level": level.group(1).strip("`") if level else "",
            # a row the owner answers (references/workflow-modes.md): the parent asks and closes it, no worker is launched
            "owner": bool(re.search(r"\bowner:ask\b", note))}


def cmd_ready(a):
    warn_manual(a.project)
    reg = registry(a.project)
    ids = reg.ready()
    if a.json:
        print(json.dumps([dict(id=t, title=short(reg.get(t, "name")), track=reg.get(t, "track"), **routing(reg, t)) for t in ids],
                         ensure_ascii=False))
    else:
        for t in ids:
            print(f"{t}  {short(reg.get(t, 'name'))}")
        held = reg.held()
        if not ids:
            print("nessun task pronto")
        if held:
            print(f"{len(held)} in attesa del designer (tasks.py held): {next(iter(held.values()))}", file=sys.stderr)
    return 0


def cmd_held(a):
    warn_manual(a.project)
    reg = registry(a.project)
    held = reg.held()
    if a.json:
        print(json.dumps([{"id": t, "title": short(reg.get(t, "name")), "reason": why} for t, why in held.items()], ensure_ascii=False))
    else:
        print("\n".join(f"{t}  {short(reg.get(t, 'name'))}: {why}" for t, why in held.items()) or "nessun task aspetta il designer")
    return 0


def refuse_held(a, closing: bool = False) -> bool:
    """True when a named row waits for the designer: nothing is written, the reason is printed."""
    reg = registry(a.project)
    found = {t: why for t in (reg.find(x) for x in a.ids) for why in [reg.hold(t, closing)] if why}
    for t, why in found.items():
        fix = "" if ".gds/" in why or ".mm/" in why else ". Chiedi al designer (direction.py), poi riprova"
        print(f"{t} non {'si chiude' if closing else 'parte'}: {why}{fix}.", file=sys.stderr)
    return bool(found)


def change(a, fn):
    manual = warn_manual(a.project)
    reg = registry(a.project)
    ids = [reg.find(t) for t in a.ids]
    before = statuses(reg)
    warns = []
    for tid in ids:
        w = fn(reg, tid)
        if w:
            warns.append(w)
    save_tracked(reg, before, a.cmd, ids, manual)
    for w in warns:
        print("attenzione: " + w, file=sys.stderr)
    print(progress_line(reg, ids))
    return 0


def cmd_start(a):
    if refuse_held(a):
        return 2

    def fn(reg, tid):
        if reg.state(tid) == "done":
            return f"{tid} era già [x]: riaperto e avviato"
        waiting = [d for d in reg.deps(tid) if reg.state(d) != "done"]
        reg.set(tid, status=MARK["active"], start=now_hm(), dur="")
        return f"{tid} avviato prima di {', '.join(waiting)}" if waiting else None
    return change(a, fn)


def cmd_done(a):
    if refuse_held(a, closing=True):
        return 2

    def fn(reg, tid):
        mins = a.min if a.min is not None else elapsed(reg.get(tid, "start"), now_hm())
        reg.set(tid, status=MARK["done"], dur=str(mins) if mins is not None else reg.get(tid, "dur"))
        missing = [p for p in re.findall(r"(?:\.gds|docs)/[\w./-]+\.\w+", reg.get(tid, "evidence"))
                   if not os.path.exists(gp.read_path(a.project, p))]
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
    def fn(reg, tid):
        reg.set(tid, status=MARK["open"], start="", dur="")
        after = [r for r in reg.rows if tid in reg.deps(r) and reg.state(r) == "done"]
        return f"{', '.join(after)}: già chius{'o' if len(after) == 1 else 'i'}, ma dipende da {tid}: rivedi solo ciò che è cambiato" if after else None
    return change(a, fn)


def cmd_sync(a):
    manual = warn_manual(a.project)
    reg = registry(a.project)
    save_tracked(reg, statuses(reg), "sync", [], manual)
    if a.json:
        rows = reg.table()
        print(json.dumps({s: sum(r["state"] == s for r in rows) for s in MARK} | {"total": len(rows)}))
    else:
        print(progress_line(reg, []))
    return 0


def cmd_todo(a):
    warn_manual(a.project)
    reg = registry(a.project)
    items = todo_items(reg, a.done if a.done is not None else 10)
    if a.json:
        print(json.dumps(items, ensure_ascii=False))
    else:
        mark = {"in_progress": "◐", "pending": "○", "completed": "✓"}
        for it in items:
            print(f"{mark[it['status']]} {it['content']}")
    return 0


# ---------------------------------------------------------------------------------------------------- guard commands
def cmd_verify(a):
    registry(a.project)
    found = manual_changes(a.project)
    if a.json:
        print(json.dumps({"ok": not found, "stamp": read_stamp(a.project) is not None, "manual": found}, ensure_ascii=False))
    elif found:
        print("Stato di GAME_TASKS.md cambiato fuori da tasks.py:")
        for m in found:
            print(f"  {m['id']}: {m['stamp'] or '(riga nuova)'} → {m['now'] or '(riga tolta)'}")
        print("Lo Stato si cambia solo con tasks.py (start / done / block / reopen). Ripristina la riga, oppure, se il cambio "
              "era voluto e verificato, `tasks.py adopt`.")
    elif not a.quiet:
        print("ok: lo Stato di ogni riga è quello scritto da tasks.py" if read_stamp(a.project) else
              "ok: nessun riferimento ancora (si crea al primo comando di tasks.py)")
    return 2 if found else 0


def cmd_adopt(a):
    found = manual_changes(a.project)
    reg = registry(a.project)
    reg.save()
    journal(a.project, [{"id": m["id"], "from": m["stamp"], "to": m["now"], "by": "manual-adopted", "cmd": "adopt"} for m in found])
    write_stamp(reg, statuses(reg))
    print(f"adottate {len(found)} modifiche a mano: " + ", ".join(m["id"] for m in found) if found else "niente da adottare")
    print(progress_line(reg, []))
    return 0


def hooks_dir(project: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", project, "rev-parse", "--git-path", "hooks"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip():
            p = r.stdout.strip()
            return p if os.path.isabs(p) else os.path.join(project, p)
    except (OSError, subprocess.SubprocessError):
        pass
    d = os.path.join(project, ".git")
    return os.path.join(d, "hooks") if os.path.isdir(d) else None


def guard_hook_text() -> str:
    py = sys.executable.replace("\\", "/")
    me = os.path.abspath(__file__).replace("\\", "/")
    return f"""#!/bin/sh
{HOOK_MARK}: written by game-developer `tasks.py install-guard`. Stops a commit when the Stato of GAME_TASKS.md
# was changed outside tasks.py. Run again to update; a hook that was here before is kept as {CHAINED} and runs first.
HOOKS="$(dirname "$0")"
if [ -x "$HOOKS/{CHAINED}" ]; then "$HOOKS/{CHAINED}" "$@" || exit $?; fi
ROOT="$(git rev-parse --show-toplevel)"
[ -f "$ROOT/.gds/GAME_TASKS.md" ] || [ -f "$ROOT/GAME_TASKS.md" ] || exit 0
PY="{py}"
[ -x "$PY" ] || PY="$(command -v python3 || command -v python)"
[ -f "{me}" ] || exit 0
"$PY" "{me}" --project "$ROOT" verify --quiet || {{
  echo "commit fermato: lo Stato di GAME_TASKS.md è stato cambiato a mano (vedi sopra). tasks.py adopt se era voluto." >&2
  exit 1
}}
"""


def cmd_install_guard(a):
    hd = hooks_dir(a.project)
    if not hd:
        print(f"{os.path.abspath(a.project)} non è un repo git: niente hook (gli altri controlli restano attivi)")
        return 1
    os.makedirs(hd, exist_ok=True)
    hook = os.path.join(hd, "pre-commit")
    if os.path.exists(hook):
        with open(hook, encoding="utf-8", errors="replace") as f:
            current = f.read()
        if HOOK_MARK not in current:
            chained = os.path.join(hd, CHAINED)
            if os.path.exists(chained):
                print(f"c'è già {chained} e un pre-commit diverso: non tocco niente, unisci a mano")
                return 1
            os.replace(hook, chained)
            print(f"hook esistente conservato come {CHAINED} (gira per primo)")
    with open(hook, "w", encoding="utf-8", newline="\n") as f:
        f.write(guard_hook_text())
    os.chmod(hook, 0o755)
    print(f"guardia installata: {hook}")
    return 0


# ---------------------------------------------------------------------------------------------------- session summary
WAIT_USER = re.compile(r"\[WAIT-USER|\b(owner|user|utente|proprietario)\b.{0,30}\b(picks?|chooses?|decides?|answers?|sceglie|decide)\b", re.I)


def summary_text(project: str, since: str, now: dt.datetime, start: int = 0) -> str:
    """start = journal entries already covered by the previous summary (same-second events are not counted twice)."""
    reg = registry(project)
    rows = {r["id"]: r for r in reg.table()}
    events = [e for e in read_journal(project)[start:] if str(e.get("ts", "")) >= since]
    last = {}
    for e in events:
        last[e.get("id")] = e
    done = [t for t, e in last.items() if str(e.get("to") or "").lower().startswith("[x]") and t in rows]
    active = [t for t, r in rows.items() if r["state"] == "active"]
    blocked = [t for t, r in rows.items() if r["state"] == "blocked"]
    waiting = [t for t, r in rows.items() if r["state"] != "done"
               and (WAIT_USER.search(reg.get(t, "name")) or WAIT_USER.search(reg.get(t, "status")) or WAIT_USER.search(reg.get(t, "note")))]
    ready = reg.ready()
    manual = manual_changes(project)
    total_done = sum(r["state"] == "done" for r in rows.values())
    spent_now = sum(rows[t]["minutes"] for t in done)
    spent_all = sum(r["minutes"] for r in rows.values())
    pct = round(100 * total_done / len(rows)) if rows else 0
    title = lambda t: f"**{t}** {rows[t]['title']}"
    L = [f"# Sessione del {now:%Y-%m-%d %H:%M}", "",
         f"> Riassunto scritto da `tasks.py summary` (dal {since.replace('T', ' ')[:16] or 'primo comando'}). `/resumegame` lo legge per primo.", "",
         "## In breve", "",
         f"- **Fatti in questa sessione:** {len(done)} · **in corso:** {len(active)} · **bloccati:** {len(blocked)} · **pronti:** {len(ready)}",
         f"- **Avanzamento totale:** {total_done}/{len(rows)} ({pct}%) · **tempo dei task chiusi ora:** {spent_now} min · **tempo totale:** {spent_all} min", ""]
    L += ["## Fatto", ""] + ([f"- ✓ {title(t)}" + (f" ({rows[t]['minutes']} min)" if rows[t]["minutes"] else "") for t in done] or ["- niente di chiuso in questa sessione"]) + [""]
    L += ["## In corso", ""] + ([f"- ◐ {title(t)}" + (f" (dalle {rows[t]['start']})" if rows[t]["start"] else "") for t in active] or ["- nessuno"]) + [""]
    L += ["## Bloccati", ""] + ([f"- ⚠ {title(t)}: {reg.get(t, 'note') or 'motivo non scritto'}" for t in blocked] or ["- nessuno"]) + [""]
    L += ["## Prossimi pronti", ""] + ([f"- ○ {title(t)}" for t in ready[:10]] + ([f"- … e altri {len(ready) - 10}"] if len(ready) > 10 else []) or ["- nessuno"]) + [""]
    need = [f"- {title(t)}: {reg.get(t, 'note') or 'scelta tua'}" for t in waiting]
    need += [f"- {title(t)}: {why}" for t, why in reg.held().items() if t not in waiting]
    need += [f"- Stato cambiato a mano su **{m['id']}** ({m['stamp'] or 'riga nuova'} → {m['now'] or 'riga tolta'}): confermalo (`tasks.py adopt`) o va ripristinato" for m in manual]
    if blocked:
        need.append(f"- {len(blocked)} task bloccati: se uno dipende da una tua scelta o da un tuo file, dillo e riparte")
    L += ["## Cosa serve da te", ""] + (need or ["- Niente: il lavoro continua da solo."]) + [""]
    return "\n".join(L)


def cmd_summary(a):
    project = a.project
    state_path = os.path.join(project, ".gds", "tasks-summary.json")
    since, start = a.since or "", 0
    if not since:
        try:
            with open(state_path, encoding="utf-8") as f:
                prev = json.load(f)
            since, start = str(prev.get("last", "")), int(prev.get("journal", 0))
        except (OSError, ValueError, TypeError, AttributeError):
            since, start = "", 0
    now = dt.datetime.now()
    seen = len(read_journal(project))
    text = summary_text(project, since, now, start if start <= seen else 0)
    out_dir = gp.write_path(project, "progress")
    base = f"SESSION-{now:%Y-%m-%d-%H%M}"
    path, n = os.path.join(out_dir, base + ".md"), 2
    while os.path.exists(path):
        path, n = os.path.join(out_dir, f"{base}-{n}.md"), n + 1
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    os.makedirs(os.path.dirname(state_path), exist_ok=True)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump({"last": now.isoformat(timespec="seconds"), "journal": seen, "file": os.path.relpath(path, project).replace("\\", "/")}, f)
    print(path)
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
    ns = lambda **k: argparse.Namespace(project=d, json=False, min=None, reason="", cmd="test", **k)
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
    # guard: a hand edit of Stato is seen, survives other commands, and is cleared only by adopt
    assert manual_changes(d) == []
    reg = Registry(p)
    reg.set("TASK-003", status="[x]")
    reg.save()                                                              # a write that is not tracked = a hand edit
    assert manual_changes(d) == [{"id": "TASK-003", "stamp": "[ ]", "now": "[x]"}]
    cmd_start(ns(ids=["2"]))
    assert [m["id"] for m in manual_changes(d)] == ["TASK-003"]             # not laundered by another command
    assert any(e["id"] == "TASK-002" and e["to"] == "[/]" and e["by"] == "tasks.py" for e in read_journal(d))
    assert cmd_verify(ns(quiet=True)) == 2
    cmd_adopt(ns())
    assert manual_changes(d) == [] and cmd_verify(ns(quiet=True)) == 0
    assert any(e["by"] == "manual-adopted" and e["id"] == "TASK-003" for e in read_journal(d))
    print("self-test OK")
    return 0


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Update GAME_TASKS.md (state, times, Stato Globale) and print the progress.")
    ap.add_argument("--project", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("list", "ready", "held", "sync", "todo", "verify"):
        s = sub.add_parser(name)
        s.add_argument("--json", action="store_true")
        if name == "verify":
            s.add_argument("--quiet", action="store_true", help="print nothing when everything is fine")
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
    sub.add_parser("adopt")
    sub.add_parser("install-guard")
    sm = sub.add_parser("summary")
    sm.add_argument("--since", help="ISO date-time (default: the last summary)")
    sub.add_parser("self-test")
    a = ap.parse_args(argv)
    if a.cmd == "self-test":
        return self_test()
    for k in ("json", "min", "reason", "done", "quiet", "since"):
        if not hasattr(a, k):
            setattr(a, k, None)
    return {"list": cmd_list, "ready": cmd_ready, "held": cmd_held, "start": cmd_start, "done": cmd_done, "block": cmd_block,
            "reopen": cmd_reopen, "sync": cmd_sync, "todo": cmd_todo, "verify": cmd_verify, "adopt": cmd_adopt,
            "install-guard": cmd_install_guard, "summary": cmd_summary}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
