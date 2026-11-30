#!/usr/bin/env python3
"""Tests of the per-worker serve sessions, --sublevel and the engine lock through the worker's own editor (ncli.py): a fake editor, no engine.
python scripts/tests/test_nc_sessions.py [-v]"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, HERE)
import ncli  # noqa: E402
from fake_editor import FakeEditor  # noqa: E402

CAVE = "Content/Levels/Cave.nclevel"


def write_session(project, owner, srv, **extra):
    path = ncli.session_path(project, owner)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump({"port": srv.port, "token": "t", "pid": os.getpid(), "owner": owner, "stdio": "x", **extra}, f)
    return path


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.h = {"levels": {"ok": True}, "lock_acquire": {"granted": True}, "lock_release": {"released": True}, "save_scene": {"saved": "Main.nclevel"}}
        self.w1 = FakeEditor(handlers=dict(self.h), token="t").start()
        self.w2 = FakeEditor(handlers=dict(self.h), token="t").start()

    def tearDown(self):
        self.w1.stop()
        self.w2.stop()
        shutil.rmtree(self.d, ignore_errors=True)

    def ncli(self, *args, expect=0):
        env = dict(os.environ, NC_EDITOR_PREF_DIR=self.d, NCLI_CACHE=os.path.join(self.d, "cache"))
        env.pop("NCLI_WORKER", None)
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "ncli.py"), "--project", self.d] + list(args), capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(r.returncode, expect, r.stdout + r.stderr)
        return r

    def calls(self, srv, tool):
        return [a for t, a in srv.calls if t == tool]


class PerWorkerSessions(Base):
    def test_each_worker_finds_its_own(self):
        write_session(self.d, "w1", self.w1)
        write_session(self.d, "w2", self.w2)
        self.assertEqual(ncli.read_session(self.d, "w1")["port"], self.w1.port)
        self.assertEqual(ncli.read_session(self.d, "w2")["port"], self.w2.port)
        self.assertIsNone(ncli.read_session(self.d, "w3"))                      # a worker without one gets none: it never borrows another's
        self.assertTrue(os.path.isfile(os.path.join(self.d, "Saved", "ncli-sessions", "w1.json")))

    def test_unnamed_with_one_session_uses_it_with_several_it_lists_them(self):
        write_session(self.d, "w1", self.w1)
        self.assertEqual(ncli.read_session(self.d)["owner"], "w1")
        write_session(self.d, "w2", self.w2)
        with self.assertRaises(ncli.McpError) as cm:
            ncli.read_session(self.d)
        self.assertIn("w1", str(cm.exception))
        self.assertIn("w2", str(cm.exception))
        self.assertIn("--as NAME", str(cm.exception))

    def test_dead_session_files_are_ignored(self):
        path = write_session(self.d, "w1", self.w1)
        self.w1.stop()
        self.assertIsNone(ncli.read_session(self.d, "w1"))
        self.assertEqual(ncli.list_sessions(self.d), [])
        self.assertTrue(os.path.isfile(path))

    def test_connect_goes_to_the_workers_own_editor(self):
        write_session(self.d, "w1", self.w1)
        write_session(self.d, "w2", self.w2)
        a = argparse.Namespace(cmd="play-test", worker="w2", project=self.d, port=None, token=None, stdio=None, timeout=5, no_lua=False)
        ed = ncli.connect(a)
        self.assertEqual(ed.client.url, "http://127.0.0.1:%d/mcp" % self.w2.port)
        self.assertEqual(ed.transport, "session")

    def test_commands_reach_only_their_own_editor(self):
        write_session(self.d, "w1", self.w1)
        write_session(self.d, "w2", self.w2)
        self.ncli("--as", "w2", "call", "editor_state", "{}")
        self.assertEqual(len(self.calls(self.w2, "editor_state")), 1)
        self.assertEqual(self.calls(self.w1, "editor_state"), [])
        r = self.ncli("call", "editor_state", "{}", expect=2)                   # unnamed with two sessions: refused, listed
        self.assertIn("several serve sessions", r.stdout)

    def test_session_stop_stops_only_its_own(self):
        p1 = write_session(self.d, "w1", self.w1)
        p2 = write_session(self.d, "w2", self.w2)
        out = json.loads(self.ncli("--as", "w1", "session-stop").stdout)
        self.assertTrue(out["stopped"])
        self.assertEqual(out["owner"], "w1")
        self.assertEqual(len(self.calls(self.w1, "lock_release")), 1)           # w1's engine locks released first
        self.assertEqual(self.calls(self.w1, "lock_release")[0], {"all": True, "who": "gds:w1"})
        self.assertEqual(self.calls(self.w2, "lock_release"), [])               # w2 untouched
        self.assertTrue(os.path.isfile(p1) and os.path.isfile(p2))               # (the fake does not exit: the files are removed by the real server)
        r = self.ncli("--as", "w3", "session-stop")
        self.assertFalse(json.loads(r.stdout)["stopped"])

    def test_serve_refuses_a_second_session_of_the_same_worker_only(self):
        write_session(self.d, "w1", self.w1)
        a = argparse.Namespace(cmd="serve", worker="w1", project=self.d, stdio="editor.exe", foreground=True, timeout=5, no_lua=False, serve_port=0, port=None)
        with self.assertRaises(ncli.McpError) as cm:
            ncli.cmd_serve(a)
        self.assertIn("already have a session", str(cm.exception))

    def test_names_of_files_and_logs(self):
        self.assertTrue(ncli.session_path(self.d, "gd/level 1").endswith(os.path.join("ncli-sessions", "gd_level_1.json")))
        self.assertTrue(ncli.serve_log_path(self.d, "w1").endswith("ncli-serve-w1.log"))
        self.assertTrue(ncli.serve_log_path(self.d).endswith("ncli-serve.log"))
        self.assertTrue(ncli.session_path(self.d).endswith("ncli-session.json"))

    def test_serve_defaults_the_preferences_to_a_folder_per_worker(self):
        seen = {}
        old_serve, old_argv = ncli.cmd_serve, sys.argv
        ncli.cmd_serve = lambda a: seen.update(pref=ncli.LAUNCH["pref_dir"])
        try:
            sys.argv = ["ncli", "--project", self.d, "--as", "level-a", "--stdio", "x.exe", "serve", "--foreground"]
            ncli.main()
            self.assertEqual(seen["pref"], os.path.join(os.path.abspath(self.d), "Saved", "gds-prefs", "level-a"))
            sys.argv = ["ncli", "--project", self.d, "--as", "level-a", "--pref-dir", os.path.join(self.d, "mine"), "--stdio", "x.exe", "serve", "--foreground"]
            ncli.main()
            self.assertEqual(seen["pref"], os.path.join(self.d, "mine"))        # an explicit one wins
        finally:
            ncli.cmd_serve, sys.argv = old_serve, old_argv
            ncli.LAUNCH.update(pref_dir=None)
            os.environ.pop("NC_EDITOR_PREF_DIR", None)

    def test_old_single_session_still_works_and_still_refuses_a_stranger(self):
        write_session(self.d, "w1", self.w1)
        os.replace(ncli.session_path(self.d, "w1"), ncli.session_path(self.d))
        self.assertEqual(ncli.read_session(self.d)["owner"], "w1")
        sess = ncli.read_session(self.d, "w2")                                   # w2 sees it, so the access check can refuse a run
        with self.assertRaises(ncli.McpError):
            ncli.check_session_access(argparse.Namespace(cmd="play-test", worker="w2"), sess)


class FakeEd:
    def __init__(self, transport="session", fail=None):
        self.transport, self.calls, self.fail = transport, [], fail or {}

    def call(self, tool, args=None, raw=False):
        self.calls.append((tool, args))
        if tool == "levels" and (args or {}).get("action") in self.fail:
            raise ncli.McpError(self.fail[args["action"]])
        return {"ok": True}


class Sublevel(Base):
    def a(self, **kw):
        return argparse.Namespace(sublevel="Cave", project=self.d, worker="w1", port=None, **kw)

    def test_enter_order(self):
        ed = FakeEd()
        self.assertEqual(ncli.enter_sublevel(ed, self.a()), "Cave")
        self.assertEqual(ed.calls, [("levels", {"action": "load_mode", "mode": "none"}), ("levels", {"action": "load", "level": "Cave"}),
                                    ("levels", {"action": "make_current", "level": "Cave"})])

    def test_no_sublevel_does_nothing_and_ids_are_numbers(self):
        ed = FakeEd()
        self.assertIsNone(ncli.enter_sublevel(ed, argparse.Namespace(sublevel=None)))
        self.assertEqual(ed.calls, [])
        ncli.enter_sublevel(ed, argparse.Namespace(sublevel="3", project=self.d, worker=None, port=None))
        self.assertEqual(ed.calls[1][1]["level"], 3)

    def test_already_loaded_is_fine_other_errors_are_not(self):
        ed = FakeEd(fail={"load": "level Cave is already loaded"})
        ncli.enter_sublevel(ed, self.a())
        self.assertEqual(ed.calls[-1][1]["action"], "make_current")
        with self.assertRaises(ncli.McpError):
            ncli.enter_sublevel(FakeEd(fail={"load": "no such level"}), self.a())

    def test_the_owners_open_editor_is_not_repointed(self):
        with self.assertRaises(ncli.McpError) as cm:
            ncli.enter_sublevel(FakeEd(transport="http"), self.a())
        self.assertIn("your own editor", str(cm.exception))
        ncli.enter_sublevel(FakeEd(transport="http"), argparse.Namespace(sublevel="Cave", project=self.d, worker="w1", port=47420))   # on purpose

    def test_the_session_remembers_the_sublevel(self):
        path = write_session(self.d, "w1", self.w1)
        ncli.enter_sublevel(FakeEd(), self.a())
        self.assertEqual(json.load(open(path))["sublevel"], "Cave")

    def test_save_current_saves_one_level(self):
        ed = FakeEd()
        ncli.save_current(ed, argparse.Namespace(sublevel="Cave"))
        self.assertEqual(ed.calls, [("levels", {"action": "save", "level": "Cave"})])
        ed = FakeEd()
        ncli.save_current(ed, argparse.Namespace(sublevel=None), "current")
        self.assertEqual(ed.calls, [("save_scene", {})])

    def test_refuse_main_level_save_is_about_save_scene_only(self):
        ncli.refuse_main_level_save(FakeEd(), argparse.Namespace(save="current", sublevel="Cave", save_main_level=False))     # means the sublevel: allowed
        with self.assertRaises(ncli.McpError):
            ncli.refuse_main_level_save(FakeEd(), argparse.Namespace(save="current", sublevel=None, save_main_level=False))

    def test_save_command_end_to_end(self):
        write_session(self.d, "w1", self.w1)
        self.ncli("--as", "w1", "save", "--sublevel", "Cave")
        seq = [(t, a.get("action")) for t, a in self.w1.calls if t in ("levels", "save_scene")]
        self.assertEqual(seq, [("levels", "load_mode"), ("levels", "load"), ("levels", "make_current"), ("levels", "save")])
        self.assertEqual(self.calls(self.w1, "save_scene"), [])                 # never save_scene: it would write the persistent level too

    def test_save_scene_is_refused_while_a_sublevel_is_current(self):
        write_session(self.d, "w1", self.w1, sublevel="Cave")
        r = self.ncli("--as", "w1", "save", expect=2)
        self.assertIn("persistent level", r.stdout)
        self.assertEqual(self.calls(self.w1, "save_scene"), [])
        self.ncli("--as", "w1", "save", "--save-main-level")
        self.assertEqual(len(self.calls(self.w1, "save_scene")), 1)

    def test_session_stop_save_is_refused_with_a_sublevel_current(self):
        write_session(self.d, "w1", self.w1, sublevel="Cave")
        r = self.ncli("--as", "w1", "session-stop", "--save", expect=2)
        self.assertIn("persistent level", r.stdout)
        self.assertEqual(self.calls(self.w1, "save_scene"), [])
        self.ncli("--as", "w1", "session-stop", "--save", "--save-main-level")
        self.assertEqual(len(self.calls(self.w1, "save_scene")), 1)

    def test_the_options_exist_on_the_commands(self):
        for c in ("build", "cycle", "lint", "play-test", "save"):
            out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "ncli.py"), c, "-h"], capture_output=True, text=True).stdout
            self.assertIn("--sublevel", out, c)


class EngineLockThroughTheEditor(Base):
    def lock(self, action, *extra, expect=0):
        return json.loads(self.ncli("--as", "w1", "lock", action, "--level", CAVE, "--owner", "w1", "--no-gpu", "--editor", *extra, expect=expect).stdout)

    def test_acquire_and_release_through_the_workers_session(self):
        write_session(self.d, "w1", self.w1)
        write_session(self.d, "w2", self.w2)
        out = self.lock("acquire")
        self.assertTrue(out["locked"])
        self.assertTrue(out["editorLock"]["held"])
        self.assertEqual(self.calls(self.w1, "lock_acquire"), [{"path": CAVE, "who": "gds:w1", "lease": 900, "note": "ncli lock acquire"}])
        self.assertEqual(self.calls(self.w2, "lock_acquire"), [])                # the other worker's editor is not involved
        self.assertEqual(os.path.isfile(os.path.join(self.d, "Saved", "ncli-locks")), False)
        out = self.lock("release")
        self.assertTrue(out["editorLock"]["released"])
        self.assertEqual(self.calls(self.w1, "lock_release")[0], {"path": CAVE, "who": "gds:w1"})

    def test_entity_and_lease(self):
        write_session(self.d, "w1", self.w1)
        self.lock("acquire", "--entity", "42", "--lease", "300")
        a = self.calls(self.w1, "lock_acquire")[0]
        self.assertEqual((a["sub"], a["lease"]), ("42", 300))

    def test_no_lock_tool_in_this_build_is_not_an_error(self):
        del self.w1.handlers["lock_acquire"]
        write_session(self.d, "w1", self.w1)
        out = self.lock("acquire")
        self.assertTrue(out["locked"])                                           # the local level lock is held
        self.assertFalse(out["editorLock"]["held"])
        self.assertIn("no lock_acquire tool", out["editorLock"]["why"])

    def test_verify_save_refused_releases_the_lock_and_goes_on(self):
        self.w1.handlers["save_scene"] = RuntimeError("locked by someone else: read-only for you")
        write_session(self.d, "w1", self.w1)
        out = self.lock("acquire", "--verify-save")
        self.assertFalse(out["editorLock"]["held"])
        self.assertIn("refused", out["editorLock"]["why"])
        self.assertEqual(len(self.calls(self.w1, "lock_release")), 1)

    def test_verify_save_ok_and_with_a_sublevel(self):
        write_session(self.d, "w1", self.w1)
        out = self.lock("acquire", "--verify-save")
        self.assertTrue(out["editorLock"]["saveVerified"])
        self.assertEqual(len(self.calls(self.w1, "save_scene")), 1)
        self.lock("release")
        out = self.lock("acquire", "--verify-save", "--sublevel", "Cave")
        self.assertTrue(out["editorLock"]["saveVerified"])
        self.assertEqual(self.calls(self.w1, "levels")[-1], {"action": "save", "level": "Cave"})

    def test_editor_needs_a_level(self):
        write_session(self.d, "w1", self.w1)
        r = self.ncli("--as", "w1", "lock", "acquire", "--owner", "w1", "--no-gpu", "--editor", expect=2)
        self.assertIn("needs --level", r.stdout)


if __name__ == "__main__":
    unittest.main()
