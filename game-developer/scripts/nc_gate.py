#!/usr/bin/env python3
"""nc_gate: the profiler gate for ncli (standard library only; the editor is reached through an object with .call(tool, args), so it runs
against a fake in the tests).

perf_gate(ed, ...)      ncli perf-gate: Play for N seconds at NATIVE resolution (graphics.upscaling = native, restored afterwards), an .ncprof
                        recorded over it, read back with profile_read, plus stats_get (the threads) and perf_check (the performance advisor
                        of the level, run after Play stops). One JSON for the gate: fps mean, frame ms mean / p95 / p99, the CPU / GPU split,
                        the top GPU passes, the conditions it was measured under (settings, switches that differ from their defaults) and the
                        verdict against --target-fps, which gives two limits (median and p95; --median-ms / --p95-ms change one).

(`ncli engine-issue` is in ncli.py: it fills scripts/engine_inbox.py, which owns the format of the engine inbox.)

What is measured and what is not (read before trusting a number): the frame times come from the editor's own profile_read (the time
between frame starts); the main / render / GPU split is the CPU ms of the frame and the GPU ms from the capture, plus the thread rows of
stats_get when the registry has them (their ids are not verified, they are matched by label); the CPU zones of the main thread are not in
profile_read, only the GPU passes are ("top zones" = gpu_top; nested scopes overlap: do not add them).
"""
import json
import os
import re
import time

import nc_bench      # the two frame limits, one definition for every tool

OFF = ("off", "0", "false", "none", "disabled")
NATIVE = "native"          # graphics.upscaling: full size, anti-aliasing only (Scalability::upscalingName; "off" is the preset's resolution, NOT native)
THREAD_LABELS = re.compile(r"game|main|render|rhi|gpu|frame|worker|job", re.I)


def _get(d, *path):
    for p in path:
        if not isinstance(d, dict):
            return None
        d = d.get(p)
    return d


def _stat(d, key):
    v = _get(d, key)
    return v if isinstance(v, dict) else {}


# --------------------------------------------------------------------------------------------------------------- the gate
def read_setting(ed, path):
    try:
        res = ed.call("property", {"action": "get", "scope": "project", "path": path})
    except Exception:   # noqa: BLE001  (a setting that cannot be read is reported, not fatal)
        return None
    if isinstance(res, dict):
        for k in ("value", "effective", "current"):
            if k in res:
                return res[k]
    return res


def write_setting(ed, path, value):
    return ed.call("property", {"action": "set", "scope": "project", "path": path, "value": value})


def thread_rows(stats):
    """The rows of stats_get that look like the thread or GPU frame times: [{label, group, unit, value, avg, peak}]."""
    rows = (stats or {}).get("rows") or (stats or {}).get("stats") or []
    out = []
    for r in rows if isinstance(rows, list) else []:
        text = "%s %s" % (r.get("group", ""), r.get("label", ""))
        if r.get("unit") in ("ms", "percent") and THREAD_LABELS.search(text) and r.get("measured", True):
            out.append({k: r.get(k) for k in ("id", "group", "label", "unit", "value", "avg", "peak")})
    return out[:24]


def advisor_digest(res):
    findings = (res or {}).get("findings") or []
    by_rule, by_sev = {}, {}
    for f in findings:
        by_rule[f.get("rule", "?")] = by_rule.get(f.get("rule", "?"), 0) + 1
        by_sev[f.get("severity", "?")] = by_sev.get(f.get("severity", "?"), 0) + 1
    return {"findings": len(findings), "by_severity": by_sev, "by_rule": by_rule,
            "est_ms": round(sum(float(f.get("est_ms") or 0) for f in findings), 2),
            "top": [{"id": f.get("id"), "rule": f.get("rule"), "message": (f.get("message") or "")[:160], "est_ms": f.get("est_ms")} for f in findings[:5]]}


def perf_gate(ed, seconds=30.0, warmup=3.0, native=True, target_fps=None, median_ms=None, p95_ms=None, frames=None, out=None, project=None,
              sleep=time.sleep, now=time.time, say=None):
    """Run the gate through `ed` (an Editor, or anything with .call(tool, args)). Returns the result dict (also written to `out`)."""
    say = say or (lambda m: None)
    warnings, changed = [], []
    result = {"gate": "perf", "started": time.strftime("%Y-%m-%d %H:%M:%S"), "seconds_requested": seconds, "warmup_s": warmup}
    state = ed.call("editor_state")
    result["project"], result["level"] = state.get("project"), state.get("scene_file")
    if state.get("play_state") not in (None, "editing"):
        raise RuntimeError("the editor is in Play (%s): stop it first, the gate starts Play itself" % state.get("play_state"))
    cond = {"upscaling": read_setting(ed, "graphics.upscaling"), "upscaler": read_setting(ed, "graphics.upscaler"), "quality": read_setting(ed, "graphics.quality")}
    result["conditions"] = cond
    try:
        toggles = ed.call("feature_toggles", {"action": "list", "differs": True, "limit": 200})
        rows = (toggles or {}).get("features") or []
        result["toggles_differing"] = [r.get("key") for r in rows if isinstance(r, dict)]
    except Exception as e:   # noqa: BLE001
        result["toggles_differing"] = None
        warnings.append("feature_toggles not readable: %s" % e)
    capture_path = None
    playing = False
    try:
        if native and cond["upscaling"] not in (NATIVE, "Native AA"):
            write_setting(ed, "graphics.upscaling", NATIVE)
            changed.append(("graphics.upscaling", cond["upscaling"]))
            warnings.append("graphics.upscaling was %r: set to %r for the gate and restored afterwards" % (cond["upscaling"], NATIVE))
        elif not native:
            warnings.append("measured WITHOUT forcing native resolution (--keep-settings): graphics.upscaling = %r" % cond["upscaling"])
        ed.call("play_control", {"action": "start"})
        playing = True
        say("Play started, warming up %.0fs" % warmup)
        sleep(warmup)
        start_args = {"action": "start"}
        if frames is not None:
            start_args["frames"] = frames
        ed.call("profile_capture", start_args)
        t0 = now()
        say("recording %.0fs" % seconds)
        sleep(seconds * 0.8)
        stats = None
        try:
            stats = ed.call("stats_get", {"action": "stats"})
            if isinstance(stats, dict) and stats.get("warming"):   # the first call turns the registry on for 120 frames
                sleep(max(0.0, seconds * 0.2))
                stats = ed.call("stats_get", {"action": "stats"})
        except Exception as e:   # noqa: BLE001
            warnings.append("stats_get failed: %s" % e)
        sleep(max(0.0, seconds - (now() - t0)))
        saved = ed.call("profile_capture", {"action": "save"})
        saved = saved if isinstance(saved, dict) else {}
        capture_path = saved.get("saved") or saved.get("path")
        result["capture"] = capture_path
        result["saving_in_background"] = bool(saved.get("saving_in_background"))
        ed.call("play_control", {"action": "stop"})
        playing = False
    finally:
        if playing:
            try:
                ed.call("play_control", {"action": "stop"})
            except Exception:   # noqa: BLE001
                pass
        for path, old in changed:
            try:
                if old is None:
                    ed.call("property", {"action": "unset", "scope": "project", "path": path})
                else:
                    write_setting(ed, path, old)
            except Exception as e:   # noqa: BLE001
                warnings.append("could not restore %s to %r: %s (restore it by hand)" % (path, old, e))
    args = {"action": "summary"}
    if capture_path:
        args["path"] = capture_path
    summary, last = None, None
    for attempt in range(15):   # a save may finish in the background: the file is read back as soon as it exists
        try:
            summary = ed.call("profile_read", args)
            break
        except Exception as e:   # noqa: BLE001
            last = e
            sleep(2.0)
    if summary is None:
        raise RuntimeError("profile_read could not read %s: %s" % (capture_path or "the newest capture", last))
    result["summary_source"] = capture_path or "newest capture"
    fm, cpu, gpu = _stat(summary, "frame_ms"), _stat(summary, "cpu_ms"), _stat(summary, "gpu_ms")
    result["fps_mean"] = summary.get("fps_mean")
    result["fps_1pct_low"] = summary.get("fps_1pct_low")
    result["frame_ms"] = {k: fm.get(k) for k in ("mean", "p50", "p95", "p99", "max")}
    result["split_ms"] = {"cpu_frame_mean": cpu.get("mean"), "cpu_frame_p95": cpu.get("p95"), "gpu_mean": gpu.get("mean"), "gpu_p95": gpu.get("p95"),
                          "threads": thread_rows(stats),
                          "note": "cpu = the CPU time of the frame, gpu = the GPU passes (profile_read); `threads` are the stats_get rows by label (main / game / render / RHI) when the registry has them"}
    result["top_zones"] = (summary.get("gpu_top") or [])[:10]
    result["draws_mean"], result["triangles_mean"] = summary.get("draws_mean"), summary.get("triangles_mean")
    result["render_size"], result["vsync"] = summary.get("render_size"), summary.get("vsync")
    result["frames"], result["seconds_recorded"] = summary.get("frames"), summary.get("seconds")
    result["dred"] = summary.get("gpu_diagnostics_dred")
    result["hitches"] = {"over_33ms": summary.get("frames_over_33ms"), "over_50ms": summary.get("frames_over_50ms")}
    if summary.get("seconds") is not None and summary["seconds"] < seconds * 0.9:
        warnings.append("the capture holds %.1fs of the %.0fs asked: the Profiler ring was full (pass --frames up to 10000; it is a persistent preference)" % (summary["seconds"], seconds))
    if str(summary.get("vsync", "")).lower() not in OFF:
        warnings.append("vsync is %r: the frame time is capped by the display, not the engine" % summary.get("vsync"))
    if result["toggles_differing"]:
        warnings.append("%d Feature Toggles differ from their defaults (listed in toggles_differing)" % len(result["toggles_differing"]))
    try:
        adv = ed.call("perf_check", {"action": "run"})
        result["advisor"] = advisor_digest(adv)
    except Exception as e:   # noqa: BLE001
        result["advisor"] = None
        warnings.append("perf_check failed: %s" % e)
    verdict = {"pass": True, "checks": []}
    if target_fps is not None and result["fps_mean"] is not None:
        ok = result["fps_mean"] >= target_fps
        verdict["checks"].append({"name": "fps_mean >= %s" % target_fps, "value": result["fps_mean"], "ok": ok})
        verdict["pass"] &= ok
    lim = nc_bench.limits(target_fps) if target_fps else {}
    result["limits_ms"] = lim = {"median": median_ms if median_ms is not None else lim.get("median_ms"), "p95": p95_ms if p95_ms is not None else lim.get("p95_ms")}
    for name, key in (("median", "p50"), ("p95", "p95")):
        if lim[name] is not None:
            value = result["frame_ms"].get(key)
            ok = value is not None and value <= lim[name]          # a number the capture did not give is not a pass
            verdict["checks"].append({"name": "frame_ms %s <= %s" % (name, lim[name]), "value": value, "ok": ok})
            verdict["pass"] &= ok
    result["verdict"] = verdict
    result["untrusted"] = [why for why, bad in (("vsync on", str(summary.get("vsync", "")).lower() not in OFF),
                                                ("capture shorter than asked", summary.get("seconds") is not None and summary["seconds"] < seconds * 0.9),
                                                ("not native resolution", not native and cond["upscaling"] not in (NATIVE, "Native AA")),
                                                ("DRED on", str(summary.get("gpu_diagnostics_dred", "off")).lower() not in OFF)) if bad]
    result["warnings"] = warnings
    result["settings_changed_and_restored"] = [c[0] for c in changed]
    result["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
    return result


def gate_line(result):
    """The compact answer ncli prints: the numbers of the gate in one object (the file has the rest)."""
    fm, sp = result.get("frame_ms") or {}, result.get("split_ms") or {}
    return {"ok": (result.get("verdict") or {}).get("pass", True), "fps_mean": result.get("fps_mean"), "fps_1pct_low": result.get("fps_1pct_low"),
            "frame_ms": {k: fm.get(k) for k in ("mean", "p50", "p95", "p99", "max")}, "limits_ms": result.get("limits_ms"),
            "hitches": result.get("hitches"), "untrusted": result.get("untrusted"),
            "cpu_ms_mean": sp.get("cpu_frame_mean"), "gpu_ms_mean": sp.get("gpu_mean"), "threads": [(t["label"], t.get("avg", t.get("value"))) for t in sp.get("threads", [])][:8],
            "top_zones": [(z.get("name"), z.get("ms")) for z in (result.get("top_zones") or [])[:6]],
            "advisor": {k: (result.get("advisor") or {}).get(k) for k in ("findings", "by_severity", "est_ms")} if result.get("advisor") else None,
            "render_size": result.get("render_size"), "vsync": result.get("vsync"), "capture": result.get("capture"),
            "warnings": result.get("warnings"), "file": result.get("file")}
