#!/usr/bin/env python3
"""Tests of `ncli perf-gate` (nc_gate.py) and `ncli engine-issue` (the front of engine_inbox.py): a fake editor, no engine.   python scripts/tests/test_nc_gate.py [-v]"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, HERE)
import nc_gate  # noqa: E402
from fake_editor import FakeEditor  # noqa: E402

SUMMARY = {"frames": 1800, "seconds": 30.0, "fps_mean": 60.0, "fps_1pct_low": 48.0,
           "frame_ms": {"mean": 16.6, "p50": 16.4, "p95": 19.0, "p99": 24.5, "min": 12.0, "max": 40.0},
           "cpu_ms": {"mean": 9.1, "p95": 11.0}, "gpu_ms": {"mean": 14.2, "p95": 16.0}, "draws_mean": 2100, "triangles_mean": 3.1e6,
           "gpu_top": [{"name": "Opaque", "ms": 4.1}, {"name": "Shadows", "ms": 3.3}, {"name": "GI", "ms": 2.0}],
           "vsync": "off", "render_size": [2560, 1440], "frames_over_33ms": 3, "frames_over_50ms": 0, "gpu_diagnostics_dred": "off"}
FINDINGS = {"findings": [{"id": "heavy_no_lod:A", "rule": "heavy_no_lod", "severity": "warning", "message": "no LOD", "est_ms": 0.8},
                         {"id": "dense_collision:B", "rule": "dense_collision", "severity": "info", "message": "dense", "est_ms": 0.1}]}
STATS = {"warming": False, "rows": [{"id": "threads.game", "group": "Threads", "label": "Game thread", "unit": "ms", "value": 8.0, "avg": 7.5, "peak": 12, "measured": True},
                                    {"id": "threads.render", "group": "Threads", "label": "Render thread", "unit": "ms", "value": 5.0, "avg": 5.1, "peak": 9, "measured": True},
                                    {"id": "mem.x", "group": "Memory", "label": "Textures", "unit": "bytes", "value": 1}]}


def handlers(upscaling="auto", state="editing", **over):
    h = {"editor_state": lambda a: {"project": "P", "scene_file": "L.nclevel", "play_state": state},
         "property": lambda a: {"value": upscaling} if a["action"] == "get" else {"ok": True},
         "feature_toggles": {"features": [{"key": "NC_X"}], "changed": 1},
         "play_control": {"play_state": "playing"},
         "profile_capture": lambda a: {"saved": ".nucleon/logs/profiling/gate.ncprof", "saving_in_background": False} if a["action"] == "save" else {"recording": True},
         "stats_get": STATS, "profile_read": SUMMARY, "perf_check": FINDINGS}
    h.update(over)
    return h


class FakeEd:
    def __init__(self, h):
        self.h, self.calls = h, []

    def call(self, tool, args=None, raw=False):
        self.calls.append((tool, args or {}))
        v = self.h[tool]
        v = v(args or {}) if callable(v) else v
        if isinstance(v, Exception):
            raise v
        return v


NOSLEEP = lambda s: None  # noqa: E731


class PerfGate(unittest.TestCase):
    def run_gate(self, ed, **kw):
        return nc_gate.perf_gate(ed, seconds=30, warmup=3, sleep=NOSLEEP, **kw)

    def test_numbers_and_split(self):
        ed = FakeEd(handlers(upscaling="native"))
        r = self.run_gate(ed)
        self.assertEqual(r["fps_mean"], 60.0)
        self.assertEqual(r["frame_ms"], {"mean": 16.6, "p50": 16.4, "p95": 19.0, "p99": 24.5, "max": 40.0})
        self.assertEqual(r["split_ms"]["cpu_frame_mean"], 9.1)
        self.assertEqual(r["split_ms"]["gpu_mean"], 14.2)
        self.assertEqual([t["label"] for t in r["split_ms"]["threads"]], ["Game thread", "Render thread"])    # the memory row is not a thread
        self.assertEqual(r["top_zones"][0]["name"], "Opaque")
        self.assertEqual(r["advisor"]["findings"], 2)
        self.assertEqual(r["advisor"]["by_severity"], {"warning": 1, "info": 1})
        self.assertEqual(r["toggles_differing"], ["NC_X"])
        self.assertEqual(r["capture"], ".nucleon/logs/profiling/gate.ncprof")
        self.assertEqual(r["render_size"], [2560, 1440])
        self.assertEqual(r["settings_changed_and_restored"], [])

    def test_order_play_record_save_stop_then_advisor(self):
        ed = FakeEd(handlers(upscaling="native"))
        self.run_gate(ed)
        names = [(t, a.get("action")) for t, a in ed.calls]
        order = [n for n in names if n[0] in ("play_control", "profile_capture", "stats_get", "profile_read", "perf_check")]
        self.assertEqual(order, [("play_control", "start"), ("profile_capture", "start"), ("stats_get", "stats"), ("profile_capture", "save"),
                                 ("play_control", "stop"), ("profile_read", "summary"), ("perf_check", "run")])   # perf_check needs Play stopped
        pr = [a for t, a in ed.calls if t == "profile_read"][0]
        self.assertEqual(pr["path"], ".nucleon/logs/profiling/gate.ncprof")

    def test_native_is_forced_and_restored(self):
        ed = FakeEd(handlers(upscaling="quality"))
        r = self.run_gate(ed)
        sets = [a for t, a in ed.calls if t == "property" and a["action"] == "set"]
        self.assertEqual([(s["path"], s["value"]) for s in sets], [("graphics.upscaling", "native"), ("graphics.upscaling", "quality")])
        self.assertEqual(r["settings_changed_and_restored"], ["graphics.upscaling"])
        self.assertTrue(any("quality" in w and "restored" in w for w in r["warnings"]))

    def test_settings_restored_even_when_the_run_fails(self):
        def boom(a):
            if a["action"] == "save":
                raise RuntimeError("editor went away")
            return {"recording": True}
        ed = FakeEd(handlers(upscaling="quality", profile_capture=boom))
        with self.assertRaises(RuntimeError):
            self.run_gate(ed)
        sets = [a for t, a in ed.calls if t == "property" and a["action"] == "set"]
        self.assertEqual(sets[-1]["value"], "quality")                                   # put back
        self.assertEqual([a["action"] for t, a in ed.calls if t == "play_control"], ["start", "stop"])   # Play does not stay on

    def test_keep_settings_does_not_touch_and_says_so(self):
        ed = FakeEd(handlers(upscaling="quality"))
        r = self.run_gate(ed, native=False)
        self.assertEqual([a for t, a in ed.calls if t == "property" and a["action"] == "set"], [])
        self.assertTrue(any("NOT" in w or "WITHOUT" in w for w in r["warnings"]))

    def test_verdict(self):
        r = self.run_gate(FakeEd(handlers(upscaling="native")), target_fps=60, median_ms=17, p95_ms=20)
        self.assertTrue(r["verdict"]["pass"])
        r = self.run_gate(FakeEd(handlers(upscaling="native")), target_fps=90, p95_ms=10)
        self.assertFalse(r["verdict"]["pass"])
        self.assertEqual([c["ok"] for c in r["verdict"]["checks"]], [False, False, False])

    def test_the_target_gives_two_limits_and_either_one_fails_the_gate(self):
        def gate(p50, p95):
            s = dict(SUMMARY, fps_mean=70.0, frame_ms=dict(SUMMARY["frame_ms"], p50=p50, p95=p95))
            r = self.run_gate(FakeEd(handlers(upscaling="native", profile_read=s)), target_fps=60)
            self.assertEqual(r["limits_ms"], {"median": 14.17, "p95": 16.67})
            return r["verdict"]["pass"], [c["name"].split()[1] for c in r["verdict"]["checks"][1:] if not c["ok"]]
        self.assertEqual(gate(13.0, 16.0), (True, []))
        self.assertEqual(gate(13.0, 24.0), (False, ["p95"]))         # smooth on average, and it stutters
        self.assertEqual(gate(15.5, 16.0), (False, ["median"]))      # inside the frame, with no room left
        self.assertEqual(gate(None, 16.0), (False, ["median"]))      # a number nobody measured is not a pass

    def test_the_conditions_that_void_a_measure_are_named(self):
        self.assertEqual(self.run_gate(FakeEd(handlers(upscaling="native")))["untrusted"], [])
        r = self.run_gate(FakeEd(handlers(upscaling="quality", profile_read=dict(SUMMARY, vsync="on", seconds=9.0, gpu_diagnostics_dred="on"))), native=False)
        self.assertEqual(r["untrusted"], ["vsync on", "capture shorter than asked", "not native resolution", "DRED on"])

    def test_warnings_short_capture_vsync_and_advisor_failure(self):
        short = dict(SUMMARY, seconds=10.0, vsync="on")
        ed = FakeEd(handlers(upscaling="native", profile_read=short, perf_check=RuntimeError("Play still running")))
        r = self.run_gate(ed)
        w = " | ".join(r["warnings"])
        self.assertIn("ring was full", w)
        self.assertIn("vsync", w)
        self.assertIn("perf_check failed", w)
        self.assertIsNone(r["advisor"])

    def test_refuses_to_start_while_in_play(self):
        with self.assertRaises(RuntimeError):
            self.run_gate(FakeEd(handlers(state="playing")))

    def test_stats_warming_is_asked_again(self):
        n = {"i": 0}

        def stats(a):
            n["i"] += 1
            return {"warming": True, "rows": []} if n["i"] == 1 else STATS
        r = self.run_gate(FakeEd(handlers(upscaling="native", stats_get=stats)))
        self.assertEqual(n["i"], 2)
        self.assertEqual(len(r["split_ms"]["threads"]), 2)

    def test_background_save_is_read_when_it_appears(self):
        n = {"i": 0}

        def read(a):
            n["i"] += 1
            if n["i"] < 3:
                raise RuntimeError("not there yet")
            return SUMMARY
        r = self.run_gate(FakeEd(handlers(upscaling="native", profile_read=read)))
        self.assertEqual(n["i"], 3)
        self.assertEqual(r["fps_mean"], 60.0)

    def test_output_file_and_compact_line(self):
        d = tempfile.mkdtemp()
        try:
            out = os.path.join(d, "sub", "gate.json")
            r = self.run_gate(FakeEd(handlers(upscaling="native")), out=out)
            data = json.load(open(out, encoding="utf-8"))
            self.assertEqual(data["fps_mean"], r["fps_mean"])
            line = nc_gate.gate_line({**r, "file": out})
            self.assertEqual(line["frame_ms"], {"mean": 16.6, "p50": 16.4, "p95": 19.0, "p99": 24.5, "max": 40.0})
            self.assertEqual(line["top_zones"][0], ("Opaque", 4.1))
            self.assertLess(len(json.dumps(line)), 1500)                                  # a few hundred tokens, like every ncli answer
        finally:
            shutil.rmtree(d, ignore_errors=True)


class EndToEnd(unittest.TestCase):
    """The real command line against the fake editor."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.srv = FakeEditor(handlers=handlers(upscaling="native"), token="t").start()

    def tearDown(self):
        self.srv.stop()
        shutil.rmtree(self.d, ignore_errors=True)

    def ncli(self, *args, expect=0):
        env = dict(os.environ, NCLI_CACHE=os.path.join(self.d, "cache"), NC_EDITOR_PREF_DIR=self.d, NCLI_SLOTS=os.path.join(self.d, "slots"))
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "ncli.py"), "--project", self.d, "--port", str(self.srv.port), "--token", "t",
                            "--gpu-lock", os.path.join(self.d, "gpu.lock")] + list(args), capture_output=True, text=True, env=env, timeout=120)
        self.assertEqual(r.returncode, expect, r.stdout + r.stderr)
        return r

    def test_perf_gate_command(self):
        out = os.path.join(self.d, "gate.json")
        r = self.ncli("perf-gate", "--seconds", "1", "--warmup", "0", "--out", out, "--target-fps", "50")
        line = json.loads(r.stdout)
        self.assertEqual(line["fps_mean"], 60.0)
        self.assertEqual(line["file"], out)
        data = json.load(open(out, encoding="utf-8"))
        self.assertEqual(data["verdict"]["pass"], True)
        self.assertEqual(data["advisor"]["findings"], 2)
        # the run lock was taken and released
        self.assertFalse(os.path.exists(os.path.join(self.d, "gpu.lock")))

    def test_perf_gate_exit_code_on_a_missed_target(self):
        self.ncli("perf-gate", "--seconds", "1", "--warmup", "0", "--out", os.path.join(self.d, "g.json"), "--target-fps", "144", expect=1)

    def test_engine_issue_command_fills_the_engine_inbox_format(self):
        import engine_inbox
        inbox = os.path.join(self.d, "inbox")
        rp = os.path.join(self.d, "repro.txt")
        with open(rp, "w") as f:
            f.write("open Town\npress Play\ncrash")
        log = os.path.join(self.d, "editor.log")
        with open(log, "w") as f:
            f.write("ok line\nERROR: boom in Water\n")
        shot = os.path.join(self.d, "s.png")
        with open(shot, "wb") as f:
            f.write(b"PNG")
        r = self.ncli("engine-issue", "--title", "Water pops", "--severity", "crash", "--repro", "@" + rp, "--inbox", inbox, "--build", "b1", "--game", "G",
                      "--area", "rendering", "--log", log, "--shot", shot, "--what", "pops", "--expected", "smooth")
        out = json.loads(r.stdout)
        self.assertTrue(out["ok"] and not out["duplicate"])
        errs, _ = engine_inbox.check_file(out["path"])
        self.assertEqual(errs, [])                                       # valid in the format the engine session reads
        with open(out["path"], encoding="utf-8") as f:
            text = f.read()
        self.assertIn('severity: "S0"', text)                           # crash -> S0
        self.assertIn('game: "G"', text)
        self.assertIn('build: "b1"', text)
        self.assertIn("1. open Town", text)
        self.assertIn("ERROR: boom in Water", text)
        self.assertEqual(len([n for n in os.listdir(inbox) if n.endswith(".md")]), 1)
        self.assertTrue(any(n.endswith(".png") for n in os.listdir(inbox)))   # the screenshot sits next to the report

    def test_engine_issue_repeat_is_not_filed_twice_and_bad_severity_fails(self):
        inbox = os.path.join(self.d, "inbox")
        common = ("engine-issue", "--title", "Same bug", "--severity", "S2", "--repro", "a\nb", "--inbox", inbox, "--build", "b1", "--game", "G")
        self.assertFalse(json.loads(self.ncli(*common).stdout)["duplicate"])
        self.assertTrue(json.loads(self.ncli(*common).stdout)["duplicate"])
        self.assertEqual(len(os.listdir(inbox)), 1)
        self.ncli("engine-issue", "--title", "x", "--severity", "catastrophic", "--repro", "r", "--inbox", inbox, expect=2)


if __name__ == "__main__":
    unittest.main()
