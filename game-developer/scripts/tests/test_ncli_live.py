#!/usr/bin/env python3
"""Live smoke test of ncli against a REAL Nucleon editor with its MCP server on. Skipped unless an editor is configured AND reachable AND you
opt in (it only reads: ping, tools/list, editor_state, one tools --grep, a tool --dry-run; nothing is changed, no Play, no engine started):

    NCLI_LIVE_TEST=1 python scripts/tests/test_ncli_live.py            # settings from the editor's own preferences (NC_EDITOR_PREF_DIR, user folder)
    NCLI_LIVE_TEST=1 NCLI_LIVE_PORT=47420 NCLI_LIVE_TOKEN=... python ...
"""
import json
import os
import socket
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..")
sys.path.insert(0, SCRIPTS)
import ncli  # noqa: E402


def configured():
    """(port, token) of the editor to test, or None."""
    if os.environ.get("NCLI_LIVE_TEST") != "1":
        return None
    s = ncli.read_settings()
    port = int(os.environ.get("NCLI_LIVE_PORT") or s.get("port") or 0)
    token = os.environ.get("NCLI_LIVE_TOKEN") or s.get("token")
    if not port:
        return None
    try:
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
    except OSError:
        return None
    return port, token


LIVE = configured()


@unittest.skipUnless(LIVE, "no editor configured: set NCLI_LIVE_TEST=1 with an editor open (Editor Preferences > AI > Enable Server)")
class Live(unittest.TestCase):
    def run_ncli(self, *args):
        cmd = [sys.executable, os.path.join(SCRIPTS, "ncli.py"), "--port", str(LIVE[0])] + (["--token", LIVE[1]] if LIVE[1] else []) + list(args)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def test_ping(self):
        self.assertTrue(self.run_ncli("ping")["ok"])

    def test_tools_list_is_live_and_has_the_core_tools(self):
        out = self.run_ncli("tools", "--refresh", "--names")
        self.assertEqual(out["source"], "live")
        for name in ("editor_state", "scene_list", "play_control", "feature_toggles", "profile_read", "perf_sample"):
            self.assertIn(name, out["names"])

    def test_grep_and_one_tool(self):
        out = self.run_ncli("tools", "--grep", "frame rate")
        self.assertIn("perf_sample", out["tools"])
        one = self.run_ncli("tools", "perf_sample")
        self.assertIn("seconds", one["inputSchema"]["properties"])

    def test_generic_tool_call_validates_and_reads(self):
        self.assertIn("project", self.run_ncli("tool", "editor_state"))
        dry = self.run_ncli("tool", "perf_sample", "--args", '{"seconds": 5}', "--dry-run")      # validated against the editor's schema, not sent
        self.assertTrue(dry["ok"])


if __name__ == "__main__":
    unittest.main()
