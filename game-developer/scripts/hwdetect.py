#!/usr/bin/env python3
"""Detect the machine's GPU and VRAM once (Windows / Linux), never by asking the user.

Used silently where the hardware matters: local gen3d eligibility (gen3d.md) and the look/quality
defaults (styles.md "Hardware gate"). Measuring the frame time of a game is a separate job (ncli play-test).

  python hwdetect.py              JSON on stdout (reads the cache, detects on the first run)
  python hwdetect.py --refresh    detect again and rewrite the cache
  python hwdetect.py --text       one human line (doctor.ps1 prints this)
  python hwdetect.py --gdd GDD.md an old GDD with `gpu:` / `vram:` keeps working: they override the detection
  python hwdetect.py --editors    how many headless Nucleon editors may run at once on this machine (references/nucleon/core.md §11):
                                  min of the CPU, free RAM and VRAM shares, config.json parallel.nucleon (maxEditors, costs, reserves)

Cache: ~/.game-developer/hardware.json (outside the skill folder, so an update never touches it). The free RAM is read live, never cached.
Standard library only. Exit code is always 0: an unknown machine reports tier "unknown", it is not an error.
"""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys

CACHE = os.path.join(os.path.expanduser("~"), ".game-developer", "hardware.json")


def _run(cmd, timeout=15):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return out.stdout if out.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def parse_nvidia_smi(text):
    """`nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits` -> [(name, GB)] (largest first)."""
    gpus = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 2 and parts[0]:
            try:
                gpus.append((parts[0], round(float(parts[1]) / 1024.0, 1)))
            except ValueError:
                gpus.append((parts[0], None))
    gpus.sort(key=lambda g: g[1] or 0, reverse=True)
    return gpus


def parse_windows_json(text):
    """Output of the PowerShell query below -> [(name, GB or None)]."""
    try:
        data = json.loads(text) if text.strip() else []
    except ValueError:
        return []
    if isinstance(data, dict):
        data = [data]
    gpus = []
    for d in data:
        name = (d.get("Name") or "").strip()
        if not name:
            continue
        q = d.get("QwMem")
        legacy = d.get("AdapterRAM")
        gb = None
        if isinstance(q, (int, float)) and q > 0:
            gb = round(q / 2**30, 1)
        elif isinstance(legacy, (int, float)) and legacy > 0:
            gb = round(legacy / 2**30, 1)  # 32-bit field: caps at 4 GB, only a lower bound
            if gb >= 3.9:
                gb = None
        gpus.append((name, gb))
    return gpus


WIN_QUERY = (
    "$k='HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}';"
    "$q=@{};Get-ChildItem $k -ErrorAction SilentlyContinue | ForEach-Object {"
    "$p=Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue;"
    "if($p.DriverDesc -and $p.'HardwareInformation.qwMemorySize'){$q[$p.DriverDesc]=[int64]$p.'HardwareInformation.qwMemorySize'}};"
    "@(Get-CimInstance Win32_VideoController | ForEach-Object {[pscustomobject]@{Name=$_.Name;AdapterRAM=$_.AdapterRAM;QwMem=$q[$_.Name]}})"
    " | ConvertTo-Json -Compress"
)


def parse_lspci(text):
    gpus = []
    for line in text.splitlines():
        if re.search(r"VGA|3D controller|Display controller", line):
            name = line.split(": ", 1)[-1].strip()
            gpus.append((name, None))
    return gpus


def linux_vram_gb():
    best = None
    base = "/sys/class/drm"
    try:
        for card in os.listdir(base):
            p = os.path.join(base, card, "device", "mem_info_vram_total")
            if os.path.isfile(p):
                gb = round(int(open(p).read().strip()) / 2**30, 1)
                best = max(best or 0, gb)
    except (OSError, ValueError):
        pass
    return best


def cpu_counts():
    """(physical cores or None, logical processors)."""
    logical = os.cpu_count() or 1
    phys = None
    if platform.system() == "Windows":
        ps = shutil.which("powershell") or shutil.which("pwsh")
        if ps:
            out = _run([ps, "-NoProfile", "-NonInteractive", "-Command",
                        "(Get-CimInstance Win32_Processor | Measure-Object -Property NumberOfCores -Sum).Sum"], timeout=30)
            if out.strip().isdigit():
                phys = int(out.strip())
    elif platform.system() == "Linux":
        try:
            pairs = set()
            phys_id = core_id = None
            for line in open("/proc/cpuinfo"):
                if line.startswith("physical id"):
                    phys_id = line.split(":")[1].strip()
                elif line.startswith("core id"):
                    core_id = line.split(":")[1].strip()
                    pairs.add((phys_id, core_id))
            phys = len(pairs) or None
        except OSError:
            pass
    return phys, logical


def ram_gb():
    """(total GB, free GB) now; (None, None) when the platform does not say."""
    if platform.system() == "Windows":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MEMORYSTATUSEX()
            m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return round(m.ullTotalPhys / 2**30, 1), round(m.ullAvailPhys / 2**30, 1)
        except (OSError, AttributeError, ImportError):
            pass
        return None, None
    try:
        info = {}
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            info[k] = int(v.split()[0]) / 2**20
        return round(info["MemTotal"], 1), round(info.get("MemAvailable", info.get("MemFree", 0)), 1)
    except (OSError, KeyError, ValueError):
        return None, None


# The cost of one open headless editor with a level loaded. ESTIMATES, the same numbers as nc_lock.PER_EDITOR (ncli's editor slots), so
# `hwdetect.py --editors` and `ncli lock slots` agree; measure one editor on the game's level and put the real ones in config.json.
EDITOR_DEFAULTS = {
    "maxEditors": "auto",      # a number caps it; "auto" = the machine decides (never above cap)
    "cap": 6,
    "threads": 4,              # logical processors per editor (shader compile, jobs)
    "ramGb": 6.0,              # RAM per editor
    "vramGb": 3.0,             # VRAM per editor
    "reserveRamGb": 4.0,       # FREE RAM always left to the PC (the engine's own rule: never take the last 4 GB)
    "reserveVramGb": 1.0,      # the owner's display
}
ALIASES = {"hardCap": "cap", "coresPerEditor": "threads", "ramPerEditorGb": "ramGb", "vramPerEditorGb": "vramGb"}


def editors_cap(logical, free_ram, vram, cfg=None):
    """How many headless editors fit now: min of the CPU, FREE RAM and VRAM shares, at least 1, at most `cap` / `maxEditors`.
    Unknown free RAM or VRAM: never more than 2 (an unmeasured machine gets the careful answer). Returns (n, why dict)."""
    c = dict(EDITOR_DEFAULTS)
    c.update({ALIASES.get(k, k): v for k, v in (cfg or {}).items() if v is not None})
    why = {}
    why["cpu"] = max(1, int((logical or 1) // max(1, c["threads"])))
    if free_ram is not None:
        why["ram"] = max(1, int((free_ram - c["reserveRamGb"]) // max(0.5, c["ramGb"])))
    if vram is not None:
        why["vram"] = max(1, int((vram - c["reserveVramGb"]) // max(0.25, c["vramGb"])))
    if free_ram is None or vram is None:
        why["unknown"] = 2
    cap = c["cap"] if str(c["maxEditors"]).lower() == "auto" else min(int(c["maxEditors"]), c["cap"])
    why["cap"] = max(1, int(cap))
    n = min(why.values())
    return n, why


def skill_parallel_config():
    """config.json parallel.nucleon (the skill's key), else nucleon.perEditor (ncli's key); config/defaults.json last."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in ("config.json", os.path.join("config", "defaults.json")):
        try:
            cfg = json.load(open(os.path.join(here, name), encoding="utf-8"))
            p = (cfg.get("parallel") or {}).get("nucleon") or (cfg.get("nucleon") or {}).get("perEditor")
            if isinstance(p, dict):
                return p
        except (OSError, ValueError, AttributeError):
            pass
    return {}


def detect():
    system = platform.system()
    gpus = []
    smi = shutil.which("nvidia-smi")
    if smi:
        gpus = parse_nvidia_smi(_run([smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"]))
    if not gpus and system == "Windows":
        ps = shutil.which("powershell") or shutil.which("pwsh")
        if ps:
            gpus = parse_windows_json(_run([ps, "-NoProfile", "-NonInteractive", "-Command", WIN_QUERY], timeout=30))
    if not gpus and system == "Linux":
        gpus = parse_lspci(_run(["lspci"]))
        vram = linux_vram_gb()
        if gpus and vram:
            gpus = [(gpus[0][0], vram)] + gpus[1:]
    # real adapters first: the software ones are only a fallback
    real = [g for g in gpus if not re.search(r"Basic Render|llvmpipe|Microsoft Remote|Hyper-V|SwiftShader", g[0], re.I)]
    gpus = real or gpus
    gpus.sort(key=lambda g: g[1] or 0, reverse=True)
    name, vram = (gpus[0] if gpus else ("", None))
    info = build(name, vram, system)
    phys, logical = cpu_counts()
    total, _ = ram_gb()
    info.update(cpuCores=phys, cpuThreads=logical, ramGb=total)
    return info


def build(name, vram, system=""):
    nvidia = bool(re.search(r"nvidia|geforce|rtx|gtx|quadro", name or "", re.I))
    rtx = bool(re.search(r"\bRTX\b", name or "", re.I))
    if not name:
        tier = "unknown"
    elif vram is None:
        tier = "unknown"
    elif vram >= 8:
        tier = "high"
    elif vram >= 5:
        tier = "mid"
    else:
        tier = "low"
    return {
        "gpu": name,
        "vramGb": vram,
        "os": system or platform.system(),
        "tier": tier,  # high >= 8 GB | mid 5-8 GB | low < 5 GB | unknown
        "rtx": rtx,
        "gen3dLocalEligible": bool(nvidia and vram is not None and vram >= 8),  # Modly (gen3d.md)
    }


def read_gdd_override(path):
    """Old GDDs carry `gpu:` and `vram:`; they stay valid and win over the detection. Never asked for any more."""
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return None, None
    g = re.search(r"^gpu:\s*([^#\n]+)", text, re.M)
    v = re.search(r"^vram:\s*([\d.]+)", text, re.M)
    return (g.group(1).strip() if g else None), (float(v.group(1)) if v else None)


def load(refresh=False, gdd=None):
    info = None
    if not refresh:
        try:
            info = json.load(open(CACHE, encoding="utf-8"))
        except (OSError, ValueError):
            info = None
    if info is None:
        info = detect()
        try:
            os.makedirs(os.path.dirname(CACHE), exist_ok=True)
            json.dump(info, open(CACHE, "w", encoding="utf-8"), indent=2)
        except OSError:
            pass
    if gdd:
        g, v = read_gdd_override(gdd)
        if g or v:
            info = build(g or info["gpu"], v if v is not None else info["vramGb"], info["os"])
            info["source"] = "GDD override"
    return info


def text_line(info):
    vram = "%.1f GB" % info["vramGb"] if info.get("vramGb") else "VRAM unknown"
    return "%s, %s, tier %s, local gen3d %s" % (info.get("gpu") or "GPU not found", vram, info["tier"],
                                                 "yes" if info["gen3dLocalEligible"] else "no")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--text", action="store_true")
    ap.add_argument("--gdd")
    ap.add_argument("--editors", action="store_true", help="the number of headless Nucleon editors that may run at once, with the reason")
    a = ap.parse_args(argv)
    info = load(a.refresh, a.gdd)
    if a.editors:
        logical = info.get("cpuThreads") or os.cpu_count() or 1
        total, free = ram_gb()
        n, why = editors_cap(logical, free, info.get("vramGb"), skill_parallel_config())
        out = {"maxEditors": n, "limits": why, "cpuThreads": logical, "ramFreeGb": free, "ramGb": total, "vramGb": info.get("vramGb"),
               "note": "per-editor costs are estimates (config.json parallel.nucleon): tune them after the first parallel run"}
        print("%d editors (%s)" % (n, ", ".join("%s %s" % kv for kv in why.items())) if a.text else json.dumps(out))
        return 0
    print(text_line(info) if a.text else json.dumps(info))
    return 0


if __name__ == "__main__":
    sys.exit(main())
