#!/usr/bin/env python3
"""Engine bugs found by game workers -> the engine inbox, one markdown file per bug (references/nucleon/core.md §12).

  python engine_inbox.py new --game G --title T --severity S1 --area physics --build REV [options]   write one bug (or update its duplicate)
  python engine_inbox.py list [--game G] [--status open]                                             the inbox as JSON
  python engine_inbox.py check FILE...                                                               validate files (exit 1 on an error)
  python engine_inbox.py where [--project P]                                                         the folder it would use

`new` options: --project P (the game folder: relative paths are read from it), --gate docs/gates/NN.md, --found-by "gd-qa-performance TASK-042",
--what "what happens", --expected "what should happen", --step "one repro step" (repeat) or --steps-file F, --log FILE (errors and the tail are
quoted, the file is copied when under 5 MB), --log-lines 40, --shot PNG (copied next to the file), --repro-test PATH (a test that FAILS today),
--workaround TEXT, --signature TEXT (one line that identifies the bug; default: the title), --engine-exe PATH, --build auto (runs
`<engine-exe> -version --json`, a pure command: no window), --inbox DIR, --dry-run.

The inbox folder: --inbox, env NC_ENGINE_INBOX, config.json engines.nucleon.engineInbox, D:\\NucleonTests\\engine-inbox when D:\\NucleonTests
exists, else PROJECT/.gds/engine-inbox (local fallback, said in the answer). A bug whose signature matches an open or taken file is not filed
twice: the existing file gets an "Also seen" line. Workers write `status: open` only; the engine session moves it to taken / fixed / wontfix /
duplicate and fills "Resolution". One JSON object on stdout. Standard library only.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SHARED = r"D:\NucleonTests\engine-inbox"
SEVERITIES = {"S0": "crash, hang, data loss or corrupted files",
              "S1": "blocks a game feature, no workaround",
              "S2": "wrong behaviour with a workaround",
              "S3": "cosmetic, docs, small papercut"}
AREAS = ["rendering", "physics", "animation", "audio", "ui", "lua-api", "mcp", "cli", "editor", "streaming", "world", "packaging",
         "input", "networking", "ai", "profiler", "other"]
STATUSES = ["open", "taken", "fixed", "wontfix", "duplicate"]
REQUIRED = ["inbox", "id", "title", "status", "severity", "area", "game", "date", "build", "signature"]
SECTIONS = ["## What happens", "## Repro steps", "## Logs", "## Screenshot"]
MAX_LOG_COPY = 5 * 1024 * 1024


def slug(text, n=40):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return (s[:n].rstrip("-")) or "x"


def norm_sig(text):
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def config_inbox():
    for name in ("config.json", os.path.join("config", "defaults.json")):
        try:
            cfg = json.load(open(os.path.join(SKILL, name), encoding="utf-8"))
            p = ((cfg.get("engines") or {}).get("nucleon") or {}).get("engineInbox")
            if p:
                return p
        except (OSError, ValueError, AttributeError):
            pass
    return ""


def inbox_dir(explicit=None, project=None):
    """(folder, how) with how = arg | env | config | shared | local."""
    if explicit:
        return os.path.abspath(explicit), "arg"
    env = os.environ.get("NC_ENGINE_INBOX") or os.environ.get("NCLI_ENGINE_INBOX")
    if env:
        return os.path.abspath(env), "env"
    c = config_inbox()
    if c and os.path.isdir(os.path.dirname(os.path.abspath(c))):
        return os.path.abspath(c), "config"
    if os.path.isdir(os.path.dirname(DEFAULT_SHARED)):
        return DEFAULT_SHARED, "shared"
    return os.path.join(os.path.abspath(project or os.getcwd()), ".gds", "engine-inbox"), "local"


def q(v):
    return json.dumps(v if v is not None else "", ensure_ascii=False)


def parse(path):
    """(header dict, body text) of an inbox file; ({}, text) when there is no header."""
    text = open(path, encoding="utf-8").read()
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n?(.*)", text, re.S)
    if not m:
        return {}, text
    head = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        if not sep or not k.strip() or k.startswith((" ", "#")):
            continue
        v = v.split(" #", 1)[0].strip() if not v.strip().startswith('"') else v.strip()
        try:
            head[k.strip()] = json.loads(v) if v.startswith(('"', "[", "{")) else v
        except ValueError:
            head[k.strip()] = v
    return head, m.group(2)


def log_excerpt(path, n):
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except OSError as e:
        return ["(log not readable: %s)" % e]
    errs = [l for l in lines if re.search(r"\b(error|fatal|assert|exception|traceback|crash)\b|\[E\]|\bE\s", l, re.I)]
    tail = lines[-max(5, n // 3):]
    pick, seen = [], set()
    for l in errs[: n - len(tail)] + tail:
        if l not in seen:
            seen.add(l)
            pick.append(l[:400])
    return pick[:n]


def build_auto(exe):
    if not exe or not os.path.exists(exe):
        return "unknown (no --engine-exe)"
    try:
        r = subprocess.run([exe, "-version", "--json"], capture_output=True, text=True, timeout=30)
        d = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
        return d.get("version") or d.get("build") or r.stdout.strip()[:120] or "unknown"
    except (OSError, ValueError, subprocess.SubprocessError, IndexError) as e:
        return "unknown (%s)" % e.__class__.__name__


def existing(folder, signature):
    want = norm_sig(signature)
    if not os.path.isdir(folder):
        return None
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md"):
            continue
        p = os.path.join(folder, name)
        try:
            h, _ = parse(p)
        except OSError:
            continue
        if norm_sig(h.get("signature")) == want and h.get("status", "open") in ("open", "taken"):
            return p
    return None


SEVERITY_WORDS = {"crash": "S0", "hang": "S0", "dataloss": "S0", "blocker": "S1", "major": "S2", "minor": "S3", "cosmetic": "S3", "docs": "S3"}
NEW_DEFAULTS = dict(project=None, gate=None, found_by=None, what=None, expected=None, steps_file=None, log=None, shot=None, repro_test=None,
                    workaround=None, signature=None, engine_exe=None, inbox=None, notes=None, step=None, log_lines=40, dry_run=False, build=None)


def severity_code(text):
    """S0..S3, or a word (crash, blocker, major, minor, cosmetic: the words ncli's engine-issue uses) mapped to it; None when unknown."""
    t = str(text or "").strip()
    if t.upper() in SEVERITIES:
        return t.upper()
    return SEVERITY_WORDS.get(t.lower().replace(" ", "").replace("-", ""))


def new_bug(game, title, severity, area, **kw):
    """The writer every tool shares (ncli engine-issue imports it): files one bug or updates its duplicate; returns the JSON dict."""
    a = argparse.Namespace(**dict(NEW_DEFAULTS, **kw, game=game, title=title, severity=severity, area=area))
    return _new(a)


def cmd_new(a):
    out = _new(a)
    print(json.dumps(out))
    return 0


def _new(a):
    code = severity_code(a.severity)
    if not code:
        raise SystemExit("--severity: one of %s (or %s)" % (", ".join(SEVERITIES), ", ".join(SEVERITY_WORDS)))
    a.severity = code
    proj = os.path.abspath(a.project) if a.project else None
    rel = lambda p: p if (not p or os.path.isabs(p) or not proj) else os.path.join(proj, p)
    folder, how = inbox_dir(a.inbox, proj)
    now = datetime.datetime.now()
    build = build_auto(a.engine_exe) if a.build == "auto" else (a.build or "unknown (pass --build)")
    signature = a.signature or a.title
    out = {"ok": True, "inbox": folder, "inboxSource": how}
    if how == "local":
        out["note"] = "the shared engine inbox was not found: filed in the game project; tell the parent so it reaches the engine session"
    dup = existing(folder, signature)
    if dup:
        line = "- %s: %s, build %s, %s%s\n" % (now.strftime("%Y-%m-%d %H:%M"), a.game, build, a.found_by or "a game worker",
                                              (", gate " + a.gate) if a.gate else "")
        if not a.dry_run:
            text = open(dup, encoding="utf-8").read()
            text = text.rstrip("\n") + ("\n" if "## Also seen" in text else "\n\n## Also seen\n") + line
            with open(dup, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        out.update(duplicate=True, path=dup)
        return out
    bug_id = "%s-%s-%s" % (now.strftime("%Y%m%d-%H%M"), slug(a.game, 24), slug(a.title, 40))
    steps = list(a.step or [])
    if a.steps_file:
        steps += [l.strip() for l in open(rel(a.steps_file), encoding="utf-8") if l.strip()]
    shot_line = "none"
    copies = []
    if a.shot:
        src = rel(a.shot)
        if os.path.isfile(src):
            dst = os.path.join(folder, bug_id + os.path.splitext(src)[1].lower())
            copies.append((src, dst))
            shot_line = "`%s` (copy of `%s`)" % (os.path.basename(dst), src)
        else:
            shot_line = "`%s` (not found when filed)" % src
    log_block, log_line = ["(no log given)"], "none"
    if a.log:
        src = rel(a.log)
        log_block = log_excerpt(src, a.log_lines)
        log_line = "`%s`" % src
        if os.path.isfile(src) and os.path.getsize(src) <= MAX_LOG_COPY:
            dst = os.path.join(folder, bug_id + ".log")
            copies.append((src, dst))
            log_line += " (copied as `%s`)" % os.path.basename(dst)
    head = [("inbox", "nucleon-engine-bug v1"), ("id", bug_id), ("title", a.title), ("status", "open"), ("severity", a.severity),
            ("area", a.area), ("game", a.game), ("game_path", proj or ""), ("date", now.strftime("%Y-%m-%dT%H:%M")), ("build", build),
            ("engine_exe", a.engine_exe or ""), ("found_by", a.found_by or ""), ("gate", a.gate or ""), ("repro_test", a.repro_test or ""),
            ("workaround", a.workaround or "none"), ("signature", signature)]
    body = ["---"] + ["%s: %s" % (k, q(v)) for k, v in head] + ["---", "# %s" % a.title, "",
            "Severity %s: %s." % (a.severity, SEVERITIES[a.severity]), "",
            "## What happens", a.what or "(say what the player or the tool sees)", "",
            "## Expected", a.expected or "(what should happen)", "",
            "## Repro steps"] + (["%d. %s" % (i + 1, s) for i, s in enumerate(steps)] or ["1. (minimal steps, from a fresh `exe new-project` when possible)"]) + [
            "", "Repro test (fails today): %s" % ("`%s`" % a.repro_test if a.repro_test else "none"), "",
            "## Logs", "Full log: %s" % log_line, "", "```"] + log_block + ["```", "",
            "## Screenshot", shot_line, "",
            "## Notes for the engine session", a.notes or "(suspected file:line, what was ruled out)", "",
            "## Resolution", "(the engine session fills this: commit, build, how to verify)", ""]
    path = os.path.join(folder, bug_id + ".md")
    if not a.dry_run:
        os.makedirs(folder, exist_ok=True)
        for src, dst in copies:
            shutil.copyfile(src, dst)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(body))
    out.update(duplicate=False, path=path, id=bug_id)
    if a.dry_run:
        out["text"] = "\n".join(body)
    return out


def check_file(path):
    errs, warns = [], []
    try:
        h, body = parse(path)
    except OSError as e:
        return [str(e)], []
    if not h:
        return ["no header (--- ... ---)"], []
    for k in REQUIRED:
        if not str(h.get(k, "")).strip():
            errs.append("missing %s" % k)
    if h.get("severity") and h["severity"] not in SEVERITIES:
        errs.append("severity %s: one of %s" % (h["severity"], ", ".join(SEVERITIES)))
    if h.get("status") and h["status"] not in STATUSES:
        errs.append("status %s: one of %s" % (h["status"], ", ".join(STATUSES)))
    if h.get("area") and h["area"] not in AREAS:
        warns.append("area %s is not one of %s" % (h["area"], ", ".join(AREAS)))
    if str(h.get("build", "")).startswith("unknown"):
        warns.append("build unknown: the engine session cannot tell which revision")
    for s in SECTIONS:
        if s not in body:
            errs.append("missing section '%s'" % s)
    if h.get("status") == "fixed" and "(the engine session fills this" in body:
        warns.append("status fixed but Resolution is empty")
    return errs, warns


def cmd_check(a):
    res, bad = [], False
    for p in a.files:
        e, w = check_file(p)
        bad = bad or bool(e)
        res.append({"file": p, "errors": e, "warnings": w})
    print(json.dumps({"ok": not bad, "files": res}))
    return 1 if bad else 0


def cmd_list(a):
    folder, how = inbox_dir(a.inbox, a.project)
    rows = []
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if name.endswith(".md"):
                h, _ = parse(os.path.join(folder, name))
                if a.game and h.get("game") != a.game:
                    continue
                if a.status and h.get("status") != a.status:
                    continue
                rows.append({k: h.get(k, "") for k in ("id", "status", "severity", "area", "game", "date", "build", "title")} |
                            {"path": os.path.join(folder, name)})
    print(json.dumps({"ok": True, "inbox": folder, "inboxSource": how, "bugs": rows}))
    return 0


def cmd_where(a):
    folder, how = inbox_dir(a.inbox, a.project)
    print(json.dumps({"ok": True, "inbox": folder, "inboxSource": how, "exists": os.path.isdir(folder)}))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new")
    n.add_argument("--game", required=True)
    n.add_argument("--title", required=True)
    n.add_argument("--severity", required=True, help="S0 crash/data loss, S1 blocks a feature, S2 workaround exists, S3 cosmetic")
    n.add_argument("--area", required=True, help=", ".join(AREAS))
    n.add_argument("--build", help="the engine build (version string or git revision); auto = <engine-exe> -version --json")
    for k in ("project", "gate", "found-by", "what", "expected", "steps-file", "log", "shot", "repro-test", "workaround", "signature",
              "engine-exe", "inbox", "notes"):
        n.add_argument("--" + k)
    n.add_argument("--step", action="append")
    n.add_argument("--log-lines", type=int, default=40)
    n.add_argument("--dry-run", action="store_true")
    l = sub.add_parser("list")
    l.add_argument("--game")
    l.add_argument("--status")
    l.add_argument("--inbox")
    l.add_argument("--project")
    c = sub.add_parser("check")
    c.add_argument("files", nargs="+")
    w = sub.add_parser("where")
    w.add_argument("--inbox")
    w.add_argument("--project")
    a = ap.parse_args(argv)
    return {"new": cmd_new, "list": cmd_list, "check": cmd_check, "where": cmd_where}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
