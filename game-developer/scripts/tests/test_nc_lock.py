#!/usr/bin/env python3
"""Tests of the per-level locks and editor slots (nc_lock.py and `ncli lock`): no editor, no engine.   python scripts/tests/test_nc_lock.py [-v]"""
import argparse
import contextlib
import io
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
import hwdetect  # noqa: E402
import nc_lock  # noqa: E402
import nc_proc  # noqa: E402
import ncli  # noqa: E402

TOWN = "Content/Levels/Town.nclevel"
CAVE = "Content/Levels/Cave.nclevel"
QUIET = lambda m: None  # noqa: E731


def dead_pid():
    """The pid of a process that has just ended."""
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


class Keys(unittest.TestCase):
    def test_normalisation(self):
        self.assertEqual(nc_lock.make_key("Content\\Levels\\Town.nclevel"), ("content/levels/town.nclevel", None))
        self.assertEqual(nc_lock.make_key("./Content/Levels/TOWN.nclevel", 42), ("content/levels/town.nclevel", "42"))

    def test_conflict_matrix(self):
        town, part1, part2, cave = nc_lock.make_key(TOWN), nc_lock.make_key(TOWN, 1), nc_lock.make_key(TOWN, 2), nc_lock.make_key(CAVE)
        self.assertTrue(nc_lock.conflicts(town, town))
        self.assertTrue(nc_lock.conflicts(town, part1))        # the whole file conflicts with every part
        self.assertTrue(nc_lock.conflicts(part1, town))
        self.assertTrue(nc_lock.conflicts(part1, part1))
        self.assertFalse(nc_lock.conflicts(part1, part2))      # two parts conflict only when equal
        self.assertFalse(nc_lock.conflicts(town, cave))        # two files never
        self.assertFalse(nc_lock.conflicts(part1, nc_lock.make_key(CAVE, 1)))


class Levels(unittest.TestCase):
    def setUp(self):
        self.p = tempfile.mkdtemp()

    def tearDown(self):
        nc_proc.HELD[:] = [h for h in nc_proc.HELD if not h[1].startswith(self.p)]
        shutil.rmtree(self.p, ignore_errors=True)

    def acq(self, level, owner, entity=None, **kw):
        kw.setdefault("say", QUIET)
        return nc_lock.acquire(self.p, level, entity, owner, pid=kw.pop("pid", 0), **kw)

    def test_two_levels_do_not_block_each_other(self):
        self.assertTrue(self.acq(TOWN, "a")["locked"])
        self.assertTrue(self.acq(CAVE, "b")["locked"])         # the point of this module: one project, two workers, no queue
        self.assertEqual(sorted(r["level"] for r in nc_lock.status(self.p)), [nc_lock.norm_level(CAVE), nc_lock.norm_level(TOWN)])

    def test_same_level_is_busy_and_names_the_holder(self):
        self.acq(TOWN, "a", max_hold=100, cmd="building the town")
        r = self.acq(TOWN, "b")
        self.assertFalse(r["locked"])
        self.assertEqual(r["busy"][0]["owner"], "a")
        self.assertEqual(r["busy"][0]["cmd"], "building the town")

    def test_waits_until_released(self):
        self.acq(TOWN, "a")
        t0 = time.time()
        r = self.acq(TOWN, "b", wait=0.6, poll=0.1)
        self.assertFalse(r["locked"])
        self.assertGreaterEqual(time.time() - t0, 0.5)
        nc_lock.release(self.p, TOWN, None, "a")
        self.assertTrue(self.acq(TOWN, "b", wait=1, poll=0.1)["locked"])

    def test_whole_level_vs_entity_parts(self):
        self.assertTrue(self.acq(TOWN, "a", entity=1)["locked"])
        self.assertTrue(self.acq(TOWN, "b", entity=2)["locked"])        # another entity of the same level is free
        self.assertFalse(self.acq(TOWN, "b", entity=1)["locked"])
        self.assertFalse(self.acq(TOWN, "c")["locked"])                 # the whole level conflicts with held parts
        nc_lock.release(self.p, TOWN, 1, "a")
        nc_lock.release(self.p, TOWN, 2, "b")
        self.assertTrue(self.acq(TOWN, "c")["locked"])
        self.assertFalse(self.acq(TOWN, "a", entity=1)["locked"])       # and a held whole level blocks every part

    def test_owner_is_reentrant_and_whole_covers_parts(self):
        self.acq(TOWN, "a")
        r = self.acq(TOWN, "a")
        self.assertTrue(r["locked"] and r.get("reentrant"))
        r = self.acq(TOWN, "a", entity=5)
        self.assertTrue(r["locked"] and r.get("reentrant"))

    def test_release_rules(self):
        self.acq(TOWN, "a")
        r = nc_lock.release(self.p, TOWN, None, "b")
        self.assertFalse(r["released"])
        self.assertTrue(nc_lock.release(self.p, TOWN, None, "b", force=True)["released"])
        self.assertTrue(nc_lock.release(self.p, TOWN, None, "a")["released"])      # already free
        self.acq(TOWN, "a")
        self.acq(CAVE, "a")
        self.assertEqual(nc_lock.release_all(self.p, "a"), {"released": 2})
        self.assertEqual(nc_lock.status(self.p), [])

    # --- stale recovery
    def test_dead_holder_pid_is_taken_over(self):
        self.acq(TOWN, "a", pid=dead_pid())
        seen = []
        r = self.acq(TOWN, "b", say=seen.append)
        self.assertTrue(r["locked"])
        self.assertTrue(any("is dead" in m for m in seen), seen)

    def test_live_holder_pid_is_respected(self):
        self.acq(TOWN, "a", pid=os.getpid())
        self.assertFalse(self.acq(TOWN, "b")["locked"])

    def test_hold_time_over_is_taken_over(self):
        self.acq(TOWN, "a", max_hold=30)
        path = nc_lock.lock_file(self.p, nc_lock.make_key(TOWN))
        info = nc_lock.read_record(path)
        info["since"] = info["renewed"] = time.time() - 120
        with open(path, "w") as f:
            json.dump(info, f)
        self.assertIn("over its maximum", nc_lock.stale_reason(info))
        self.assertTrue(self.acq(TOWN, "b")["locked"])

    def test_renew_extends_the_hold(self):
        self.acq(TOWN, "a", max_hold=30)
        path = nc_lock.lock_file(self.p, nc_lock.make_key(TOWN))
        info = nc_lock.read_record(path)
        info["since"] = info["renewed"] = time.time() - 25
        with open(path, "w") as f:
            json.dump(info, f)
        self.assertTrue(nc_lock.renew(self.p, TOWN, None, "a")["renewed"])
        self.assertIsNone(nc_lock.stale_reason(nc_lock.read_record(path)))          # 25 s ago, renewed now: not stale at 30 s
        self.assertFalse(nc_lock.renew(self.p, TOWN, None, "b")["renewed"])          # only the owner renews
        self.assertFalse(nc_lock.renew(self.p, CAVE, None, "a")["renewed"])

    def test_corrupt_record_is_a_corpse_only_after_a_minute(self):
        path = nc_lock.lock_file(self.p, nc_lock.make_key(TOWN))
        os.makedirs(os.path.dirname(path))
        with open(path, "w") as f:
            f.write("{half a rec")
        self.assertIsNone(nc_lock.stale_reason(None, path))                           # just written: it may still be being written
        old = time.time() - 120
        os.utime(path, (old, old))
        self.assertIn("unreadable", nc_lock.stale_reason(None, path))
        self.assertTrue(self.acq(TOWN, "b")["locked"])

    def test_claim_then_verify_the_older_record_wins(self):
        """A whole-level lock and an entity lock created at the same moment each saw the other absent: the older record keeps it."""
        now = time.time()
        os.makedirs(nc_lock.lock_dir(self.p))
        older = {"owner": "a", "since": now - 1, "renewed": now - 1, "pid": None, "max_hold": 100, "level": nc_lock.norm_level(TOWN), "entity": None, "cmd": None}
        with open(nc_lock.lock_file(self.p, nc_lock.make_key(TOWN)), "w") as f:
            json.dump(older, f)
        r = self.acq(TOWN, "b", entity=3)
        self.assertFalse(r["locked"])
        self.assertEqual(r["busy"][0]["owner"], "a")
        self.assertEqual([x["owner"] for x in nc_lock.status(self.p)], ["a"])         # b's file was removed again

    def test_exit_hook_registration_for_this_process(self):
        self.acq(TOWN, "me", pid=None)
        path = nc_lock.lock_file(self.p, nc_lock.make_key(TOWN))
        self.assertIn(("file", os.path.abspath(path), "me"), [(k, os.path.abspath(p), o) for k, p, o in nc_proc.HELD])
        nc_lock.release(self.p, TOWN, None, "me")
        self.assertNotIn("me", [o for k, p, o in nc_proc.HELD])


class Slots(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.old = os.environ.get("NCLI_SLOTS")
        os.environ["NCLI_SLOTS"] = self.d

    def tearDown(self):
        nc_proc.HELD[:] = [h for h in nc_proc.HELD if not h[1].startswith(self.d)]
        if self.old is None:
            os.environ.pop("NCLI_SLOTS", None)
        else:
            os.environ["NCLI_SLOTS"] = self.old
        shutil.rmtree(self.d, ignore_errors=True)

    def test_n_slots_then_busy_then_free(self):
        a = nc_lock.acquire_slot("a", 2, pid=0, say=QUIET)
        b = nc_lock.acquire_slot("b", 2, pid=0, say=QUIET)
        self.assertEqual((a["slot"], b["slot"]), (0, 1))
        c = nc_lock.acquire_slot("c", 2, pid=0, say=QUIET)
        self.assertFalse(c["locked"])
        self.assertEqual(sorted(h["owner"] for h in c["busy"]), ["a", "b"])
        nc_lock.release_slot("a")
        self.assertEqual(nc_lock.acquire_slot("c", 2, pid=0, say=QUIET)["slot"], 0)

    def test_same_owner_keeps_its_slot_and_dead_holders_are_recovered(self):
        self.assertEqual(nc_lock.acquire_slot("a", 1, pid=dead_pid(), say=QUIET)["slot"], 0)
        seen = []
        self.assertTrue(nc_lock.acquire_slot("b", 1, pid=0, say=seen.append)["locked"])       # a's pid is dead: its slot is taken over
        self.assertTrue(any("taking it over" in m for m in seen))
        self.assertTrue(nc_lock.acquire_slot("b", 1, pid=0, say=QUIET).get("reentrant"))

    def test_resolve_max_parallel(self):
        os.environ.pop("NCLI_MAX_PARALLEL", None)
        self.assertEqual(nc_lock.resolve_max_parallel(None), 0)
        self.assertEqual(nc_lock.resolve_max_parallel("3"), 3)
        self.assertEqual(nc_lock.resolve_max_parallel("0"), 0)
        self.assertGreaterEqual(nc_lock.resolve_max_parallel("auto"), 1)
        os.environ["NCLI_MAX_PARALLEL"] = "2"
        try:
            self.assertEqual(nc_lock.resolve_max_parallel(None), 2)
        finally:
            os.environ.pop("NCLI_MAX_PARALLEL")


class MaxParallel(unittest.TestCase):
    """One formula: hwdetect.editors_cap (CPU threads, FREE RAM, VRAM) for `ncli lock max-parallel` and `hwdetect.py --editors`."""
    COST = dict(hwdetect.EDITOR_DEFAULTS)

    def mp(self, **caps):
        return nc_lock.max_parallel({"threads": None, "ramFreeGb": None, "vramGb": None, **caps}, self.COST)

    def test_the_arithmetic(self):
        r = self.mp(threads=12, ramFreeGb=32, vramGb=6)       # RAM (32-4)/6=4, VRAM (6-1)/3=1, CPU 12/4=3 -> 1 (the GTX 1660 SUPER class)
        self.assertEqual(r["maxParallel"], 1)
        self.assertEqual(r["limits"]["vram"], 1)
        self.assertEqual(self.mp(threads=12, ramFreeGb=64, vramGb=24)["maxParallel"], 3)     # RAM 10, VRAM 7, CPU 3
        self.assertEqual(self.mp(threads=32, ramFreeGb=128, vramGb=48)["maxParallel"], 6)    # CPU 8 -> the cap

    def test_free_ram_not_total_ram_decides(self):
        self.assertEqual(self.mp(threads=32, ramFreeGb=16, vramGb=48)["limits"]["ram"], 2)   # (16-4)/6
        r = nc_lock.max_parallel({"threads": 32, "ramGb": 64, "vramGb": 48}, self.COST)      # caps without a free figure: the total is used
        self.assertEqual(r["limits"]["ram"], 10)

    def test_unknown_hardware_is_careful(self):
        self.assertEqual(self.mp()["maxParallel"], 1)
        r = self.mp(threads=64)
        self.assertEqual(r["maxParallel"], 2)
        self.assertIn("unknown", r["limits"])
        self.assertEqual(self.mp(threads=64, ramFreeGb=128)["maxParallel"], 2)               # VRAM unknown

    def test_never_below_one(self):
        self.assertEqual(self.mp(threads=2, ramFreeGb=8, vramGb=2)["maxParallel"], 1)

    def test_config_overrides_the_costs(self):
        cost = dict(self.COST, ramGb=3.0, vramGb=1.5, threads=2)
        self.assertEqual(nc_lock.max_parallel({"threads": 12, "ramFreeGb": 32, "vramGb": 6}, cost)["maxParallel"], 3)   # vram (6-1)/1.5

    def test_ncli_and_hwdetect_give_the_same_number(self):
        saved = (hwdetect.ram_gb, hwdetect.load)
        hwdetect.ram_gb = lambda: (32.0, 20.0)
        hwdetect.load = lambda *a, **k: {"cpuThreads": 12, "vramGb": 12.0, "gpu": "fake"}
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                hwdetect.main(["--editors"])
            mine = nc_lock.max_parallel()
            self.assertEqual(json.loads(buf.getvalue())["maxEditors"], mine["maxParallel"])
            self.assertEqual(mine["maxParallel"], 2)       # RAM (20-4)/6=2, VRAM (12-1)/3=3, CPU 3
            self.assertEqual(nc_lock.resolve_max_parallel("auto"), 2)
        finally:
            hwdetect.ram_gb, hwdetect.load = saved

    def test_this_machine_has_an_answer(self):
        r = nc_lock.max_parallel()
        self.assertGreaterEqual(r["maxParallel"], 1)
        self.assertTrue(r["estimates"])


class Command(unittest.TestCase):
    """ncli lock with --level, through cmd_lock / run_lock."""

    def setUp(self):
        self.p = tempfile.mkdtemp()
        self.gpu = os.path.join(self.p, "gpu.lock")
        self.slots = tempfile.mkdtemp()
        os.environ["NCLI_SLOTS"] = self.slots
        self.out = []
        self._emit = ncli.emit
        ncli.emit = self.out.append

    def tearDown(self):
        ncli.emit = self._emit
        os.environ.pop("NCLI_SLOTS", None)
        nc_proc.HELD[:] = []
        shutil.rmtree(self.p, ignore_errors=True)
        shutil.rmtree(self.slots, ignore_errors=True)

    def args(self, action, owner="w1", **kw):
        base = dict(cmd="lock", action=action, owner=owner, wait=0, force=False, no_gpu=False, max_hold=60, holder_cmd=None, project=self.p, gpu_lock=self.gpu)
        base.update(kw)
        return argparse.Namespace(**base)

    def test_two_workers_two_levels_share_the_gpu_lock_only(self):
        ncli.cmd_lock(self.args("acquire", "w1", level=TOWN, no_gpu=True))
        ncli.cmd_lock(self.args("acquire", "w2", level=CAVE, no_gpu=True))               # no queue behind w1
        self.assertEqual([o["locked"] for o in self.out], [True, True])
        with self.assertRaises(SystemExit):
            ncli.cmd_lock(self.args("acquire", "w3", level=TOWN, no_gpu=True))
        self.assertEqual(self.out[-1]["busy"], "level")
        self.assertEqual(self.out[-1]["heldBy"], "w1")

    def test_gpu_lock_is_still_one_at_a_time(self):
        ncli.cmd_lock(self.args("acquire", "w1", level=TOWN))
        with self.assertRaises(SystemExit):
            ncli.cmd_lock(self.args("acquire", "w2", level=CAVE))
        self.assertEqual(self.out[-1]["busy"], "gpu")
        self.assertEqual(nc_lock.status(self.p, CAVE), [])                               # w2 got no level lock either (taken back)

    def test_status_release_and_renew(self):
        ncli.cmd_lock(self.args("acquire", "w1", level=TOWN, entity="7"))
        ncli.cmd_lock(self.args("status", level=TOWN))
        st = self.out[-1]
        self.assertEqual(st["levels"][0]["owner"], "w1")
        self.assertEqual(st["levels"][0]["entity"], "7")
        self.assertTrue(st["gpu"]["locked"])
        ncli.cmd_lock(self.args("renew", "w1", level=TOWN, entity="7"))
        self.assertTrue(self.out[-1]["renewed"])
        with self.assertRaises(SystemExit):
            ncli.cmd_lock(self.args("release", "w2", level=TOWN, entity="7"))
        ncli.cmd_lock(self.args("release", "w1", level=TOWN, entity="7"))
        self.assertEqual(nc_lock.status(self.p), [])

    def test_max_parallel_slots_through_the_command(self):
        ncli.cmd_lock(self.args("acquire", "w1", level=TOWN, no_gpu=True, max_parallel="2"))
        ncli.cmd_lock(self.args("acquire", "w2", level=CAVE, no_gpu=True, max_parallel="2"))
        self.assertEqual([o["slot"] for o in self.out], [0, 1])
        with self.assertRaises(SystemExit):
            ncli.cmd_lock(self.args("acquire", "w3", level="Content/Levels/Third.nclevel", no_gpu=True, max_parallel="2"))
        self.assertEqual(self.out[-1]["busy"], "slot")
        ncli.cmd_lock(self.args("release", "w1", level=TOWN, no_gpu=True, max_parallel="2"))
        ncli.cmd_lock(self.args("slots", max_parallel="2"))
        self.assertEqual([s["free"] for s in self.out[-1]["slots"]], [True, False])

    def test_max_parallel_report(self):
        ncli.cmd_lock(self.args("max-parallel"))
        self.assertGreaterEqual(self.out[-1]["maxParallel"], 1)

    def test_old_behaviour_without_a_level_is_the_project_lock(self):
        ncli.cmd_lock(self.args("acquire", "w1"))
        self.assertEqual(self.out[-1]["locks"], ["gpu", "project"])
        self.assertTrue(os.path.isfile(os.path.join(self.p, "Saved", "gds-nucleon.lock")))

    def test_run_lock_takes_the_level_lock_with_the_global_option(self):
        a = argparse.Namespace(cmd="play-test", worker="w1", project=self.p, gpu_lock=self.gpu, wait_lock=0, max_seconds=1800, lock_level=TOWN, max_parallel="1")
        with ncli.run_lock(a, "play-test"):
            self.assertEqual(len(nc_lock.status(self.p)), 1)
            self.assertFalse(os.path.exists(os.path.join(self.p, "Saved", "gds-nucleon.lock")))
            self.assertFalse(nc_lock.acquire_slot("x", 1, pid=0, say=QUIET)["locked"])
        self.assertEqual(nc_lock.status(self.p), [])
        self.assertTrue(nc_lock.acquire_slot("x", 1, pid=0, say=QUIET)["locked"])         # released on exit


if __name__ == "__main__":
    unittest.main()
