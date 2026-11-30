#!/usr/bin/env python3
"""nc_lock: per-level locks and editor slots for parallel Nucleon editors (standard library only, no editor needed).

The old `ncli lock` was one file per project (Saved/gds-nucleon.lock): two workers on two different levels of one project queued
behind each other. Now the unit is what the editor's own lock service uses (docs/editor/LOCKS.md): a project relative FILE (a level, a
sublevel file, a material ...) with an optional PART (an entity id of that level). The whole file conflicts with every part of it;
two parts conflict only when they are equal; two different files never conflict.

  ncli lock acquire --level Content/Levels/Town.nclevel [--entity 42] --owner worker-a [--wait 60] [--max-hold 1800] [--pid N]
  ncli lock release --level ... --owner worker-a      ncli lock status [--level ...]      ncli lock renew --level ... --owner worker-a
  ncli lock acquire --max-parallel auto               one EDITOR slot out of N (N from this machine: CPU, RAM, VRAM; `ncli lock slots`)

Files: PROJECT/Saved/ncli-locks/<hash>-<name>.lock (one JSON record each: owner, since, renewed, pid, max_hold, level, entity, cmd).
Stale recovery, whoever finds it: a holder pid that is dead, a hold time (since the last renew) that ran out, a record that cannot be
read for a minute (a crash half-way through writing it). The next acquirer takes it over and says so on stderr. Every lock a process
takes is released on any exit (nc_proc.install_exit_hooks); a lock taken by `ncli lock acquire` has no process left to watch (pid 0 unless
--pid): only --max-hold ends it, so a worker that dies without releasing blocks others for at most that long. `lock renew` extends it.

Editor slots: ~/.game-developer/slots/editor-<i>.lock, machine wide. `--max-parallel N|auto` bounds how many editors the workers of this
machine keep open at once; auto = machine_caps() below. The GPU lock (ncli lock status) still serializes the engine RUNS; slots bound
the editors that are merely open.
"""
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nc_proc  # noqa: E402

DEFAULT_HOLD = 1800
CORRUPT_AFTER = 60.0


# ------------------------------------------------------------------------------------------------------------------- keys
def norm_level(level):
    """Project relative, forward slashes, lower case: the engine compares paths case-insensitively with `/`."""
    p = (level or "").replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.lower()


def make_key(level, entity=None):
    return (norm_level(level), str(entity) if entity not in (None, "") else None)


def conflicts(a, b):
    """a, b = (file, part|None). The whole file conflicts with every part; parts conflict when equal; other files never."""
    if a[0] != b[0]:
        return False
    return a[1] is None or b[1] is None or a[1] == b[1]


def lock_dir(project):
    return os.path.join(os.path.abspath(project or os.getcwd()), "Saved", "ncli-locks")


def lock_file(project, key):
    name = re.sub(r"[^a-z0-9]+", "-", key[0]).strip("-")[-48:] or "level"
    h = hashlib.sha1(("%s#%s" % key).encode()).hexdigest()[:10]
    return os.path.join(lock_dir(project), "%s-%s%s.lock" % (h, name, "-e" + key[1] if key[1] else ""))


# ------------------------------------------------------------------------------------------------------------------ records
def read_record(path):
    try:
        with open(path, encoding="utf-8") as f:
            info = json.load(f)
        return info if isinstance(info, dict) else None
    except (OSError, ValueError):
        return None


def stale_reason(info, path=None, now=None):
    """Why the record may be broken, or None."""
    now = now or time.time()
    if info is None:   # unreadable: a lock being written takes milliseconds, so a minute-old one is a corpse
        try:
            if path and now - os.path.getmtime(path) > CORRUPT_AFTER:
                return "record unreadable for over %ds (a crash while writing it)" % CORRUPT_AFTER
        except OSError:
            pass
        return None
    if info.get("pid") and nc_proc.pid_alive(info["pid"]) is False:
        return "holder pid %s is dead" % info["pid"]
    mh = info.get("max_hold")
    start = info.get("renewed") or info.get("since") or now
    if mh and now - start > mh:
        return "held %ds since its last renew, over its maximum of %ds" % (now - start, mh)
    return None


def public(info, path=None, now=None):
    now = now or time.time()
    info = info or {}
    out = {"level": info.get("level"), "entity": info.get("entity"), "owner": info.get("owner"), "pid": info.get("pid"),
           "ageS": round(now - (info.get("since") or now)), "maxHoldS": info.get("max_hold"), "cmd": info.get("cmd")}
    why = stale_reason(info if info else None, path, now)
    out["stale"] = why
    return out


def scan(project):
    """[(path, info|None, key|None)] of every lock file of the project."""
    out = []
    d = lock_dir(project)
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return out
    for n in names:
        if not n.endswith(".lock"):
            continue
        path = os.path.join(d, n)
        info = read_record(path)
        key = make_key(info.get("level"), info.get("entity")) if info and info.get("level") is not None else None
        out.append((path, info, key))
    return out


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


def _create(path, record):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        os.write(fd, json.dumps(record).encode())
    finally:
        os.close(fd)


# ------------------------------------------------------------------------------------------------------------------ acquire
def acquire(project, level, entity, owner, wait=0, max_hold=DEFAULT_HOLD, pid=None, cmd=None, say=None, poll=0.5, notify=15):
    """Take the lock for (level, entity). Returns {locked: True, ...} or {locked: False, busy: [holders]}.
    pid=None: this process (released on exit); pid=0: no process to watch (only max_hold ends it); pid=N: tied to that process."""
    key = make_key(level, entity)
    if not key[0]:
        raise ValueError("a level (project relative file) is needed")
    say = say or (lambda m: sys.stderr.write(m + "\n"))
    me = os.path.abspath(lock_file(project, key))
    pid_rec = os.getpid() if pid is None else (pid or None)
    deadline, last_say = time.time() + wait, 0.0
    while True:
        busy, covered = [], False
        for path, info, k in scan(project):
            why = stale_reason(info, path)
            if why:
                say("lock %s: taking it over (%s; was %s)" % (os.path.basename(path), why, (info or {}).get("owner", "?")))
                _remove(path)
                continue
            if info is None or k is None or not conflicts(k, key):
                continue
            if info.get("owner") == owner:
                if os.path.abspath(path) == me or k[1] is None:   # already ours (this exact lock, or the whole file)
                    covered = True
                continue
            busy.append((path, info))
        if covered and not busy:
            return {"locked": True, "reentrant": True, "owner": owner, "level": key[0], "entity": key[1]}
        if not busy:
            now = time.time()
            record = {"owner": owner, "since": now, "renewed": now, "pid": pid_rec, "max_hold": max_hold, "level": key[0], "entity": key[1], "cmd": cmd}
            try:
                _create(me, record)
            except FileExistsError:
                continue   # another worker took this very lock between our scan and now: look again
            # claim, then verify: a whole-file lock and a part lock created at the same moment each saw the other absent. The older record
            # (then the lower owner name) wins, the other backs off; a conflict that is already older than ours was simply missed.
            loser = None
            for path, info, k in scan(project):
                if os.path.abspath(path) == me or info is None or k is None or not conflicts(k, key) or info.get("owner") == owner:
                    continue
                if (info.get("since", 0), str(info.get("owner"))) < (now, str(owner)):
                    loser = (path, info)
                    break
            if loser is None:
                if pid_rec == os.getpid():
                    nc_proc.HELD.append(("file", me, owner))
                    nc_proc.install_exit_hooks()
                return {"locked": True, "owner": owner, "level": key[0], "entity": key[1], "file": me}
            _remove(me)
            busy = [loser]
        if time.time() >= deadline:
            return {"locked": False, "busy": [public(i, p) for p, i in busy]}
        if time.time() - last_say >= notify:
            h = public(busy[0][1], busy[0][0])
            say("waiting for %s%s: held by %s (%ds ago, pid %s, %s)" % (key[0], "#" + key[1] if key[1] else "", h["owner"], h["ageS"], h["pid"], h["cmd"] or "no command recorded"))
            last_say = time.time()
        time.sleep(poll)


def release(project, level, entity, owner, force=False):
    key = make_key(level, entity)
    path = lock_file(project, key)
    info = read_record(path)
    if not os.path.exists(path):
        return {"released": True, "was": "free"}
    if info and info.get("owner") != owner and not force:
        return {"released": False, **public(info, path)}
    _remove(path)
    nc_proc.HELD[:] = [h for h in nc_proc.HELD if not (os.path.abspath(h[1]) == os.path.abspath(path) and h[2] == owner)]
    return {"released": True}


def release_all(project, owner):
    n = 0
    for path, info, k in scan(project):
        if info and info.get("owner") == owner:
            _remove(path)
            n += 1
    return {"released": n}


def renew(project, level, entity, owner):
    path = lock_file(project, make_key(level, entity))
    info = read_record(path)
    if not info:
        return {"renewed": False, "error": "no such lock"}
    if info.get("owner") != owner:
        return {"renewed": False, **public(info, path)}
    info["renewed"] = time.time()
    tmp = path + ".%d.tmp" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(info, f)
    os.replace(tmp, path)
    return {"renewed": True}


def status(project, level=None, entity=None):
    key = make_key(level, entity) if level else None
    out = []
    for path, info, k in scan(project):
        if key and (k is None or not conflicts(k, key)):
            continue
        out.append(public(info, path))
    return out


# ------------------------------------------------------------------------------------------------------------ machine slots
def slots_dir():
    return os.environ.get("NCLI_SLOTS") or os.path.join(os.path.expanduser("~"), ".game-developer", "slots")


def machine_caps(refresh=False):
    """CPU threads, RAM (total and FREE now) and VRAM, all from hwdetect.py (the same source `hwdetect.py --editors` uses). None = unknown."""
    import hwdetect
    info = hwdetect.load(refresh=refresh)
    total, free = hwdetect.ram_gb()
    return {"threads": info.get("cpuThreads") or os.cpu_count(), "ramGb": total, "ramFreeGb": free, "vramGb": info.get("vramGb"), "gpu": info.get("gpu") or ""}


def per_editor():
    """The cost of one open editor: hwdetect.EDITOR_DEFAULTS (ESTIMATES: an editor with a level loaded, not measured), overridden by config.json
    parallel.nucleon (or nucleon.perEditor) when the owner measured his own."""
    import hwdetect
    out = dict(hwdetect.EDITOR_DEFAULTS)
    out.update({hwdetect.ALIASES.get(k, k): v for k, v in hwdetect.skill_parallel_config().items() if v is not None})
    return out


def max_parallel(caps=None, cost=None):
    """How many editors this machine keeps open. ONE formula for `ncli lock max-parallel`, `--max-parallel auto` and `hwdetect.py --editors`:
    hwdetect.editors_cap = min of CPU threads / threads per editor, (FREE RAM - reserve) / RAM per editor, (VRAM - reserve) / VRAM per editor,
    at least 1, at most `cap` / `maxEditors`; unknown free RAM or VRAM: at most 2. The per-editor numbers are estimates (per_editor())."""
    import hwdetect
    caps = caps or machine_caps()
    cost = cost or per_editor()
    free = caps["ramFreeGb"] if "ramFreeGb" in caps else caps.get("ramGb")
    n, why = hwdetect.editors_cap(caps.get("threads"), free, caps.get("vramGb"), cost)
    return {"maxParallel": n, "why": ", ".join("%s %s" % kv for kv in why.items()), "limits": why, "caps": caps, "perEditor": cost, "estimates": True}


def resolve_max_parallel(value):
    """--max-parallel: an integer, `auto` (machine_caps), or None / 0 = no limit. NCLI_MAX_PARALLEL is the default."""
    value = value if value not in (None, "") else os.environ.get("NCLI_MAX_PARALLEL")
    if value in (None, "", "0", 0, "off"):
        return 0
    if str(value).lower() == "auto":
        return max_parallel()["maxParallel"]
    return max(1, int(value))


def slot_path(i):
    return os.path.join(slots_dir(), "editor-%d.lock" % i)


def acquire_slot(owner, n, wait=0, max_hold=DEFAULT_HOLD, pid=None, cmd=None, say=None, poll=1.0, notify=15):
    """One of n editor slots, machine wide. Returns {locked, slot} or {locked: False, busy: [...]}."""
    say = say or (lambda m: sys.stderr.write(m + "\n"))
    pid_rec = os.getpid() if pid is None else (pid or None)
    deadline, last_say = time.time() + wait, 0.0
    while True:
        holders = []
        for i in range(n):
            path = slot_path(i)
            info = read_record(path) if os.path.exists(path) else None
            if os.path.exists(path):
                why = stale_reason(info, path)
                if why:
                    say("slot %d: taking it over (%s; was %s)" % (i, why, (info or {}).get("owner", "?")))
                    _remove(path)
                elif info and info.get("owner") == owner:
                    return {"locked": True, "slot": i, "of": n, "reentrant": True, "owner": owner}
                else:
                    holders.append({"slot": i, **public(info, path)})
                    continue
            now = time.time()
            try:
                _create(path, {"owner": owner, "since": now, "renewed": now, "pid": pid_rec, "max_hold": max_hold, "cmd": cmd, "level": None})
            except FileExistsError:
                continue
            if pid_rec == os.getpid():
                nc_proc.HELD.append(("file", path, owner))
                nc_proc.install_exit_hooks()
            return {"locked": True, "slot": i, "of": n, "owner": owner}
        if time.time() >= deadline:
            return {"locked": False, "of": n, "busy": holders}
        if time.time() - last_say >= notify:
            say("waiting for an editor slot (%d of %d taken: %s)" % (len(holders), n, ", ".join("%s" % h["owner"] for h in holders)))
            last_say = time.time()
        time.sleep(poll)


def release_slot(owner, n=64):
    for i in range(n):
        path = slot_path(i)
        info = read_record(path) if os.path.exists(path) else None
        if info and info.get("owner") == owner:
            _remove(path)
            nc_proc.HELD[:] = [h for h in nc_proc.HELD if os.path.abspath(h[1]) != os.path.abspath(path)]
            return {"released": True, "slot": i}
    return {"released": True, "was": "free"}


def slots_status(n=None):
    n = n or max_parallel()["maxParallel"]
    out = []
    for i in range(max(n, 1)):
        path = slot_path(i)
        info = read_record(path) if os.path.exists(path) else None
        out.append({"slot": i, "free": not os.path.exists(path), **(public(info, path) if info else {})})
    return out
