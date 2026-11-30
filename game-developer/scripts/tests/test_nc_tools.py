#!/usr/bin/env python3
"""Tests of live tool discovery and argument validation (nc_tools.py, `ncli tool`, `ncli tools`, `ncli call`): no editor needed, a fake MCP
server stands in.   python scripts/tests/test_nc_tools.py [-v]"""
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
import nc_tools  # noqa: E402
import ncli  # noqa: E402
from fake_editor import FakeEditor, TOOLS  # noqa: E402


class CacheCase(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.old = os.environ.get("NCLI_CACHE")
        os.environ["NCLI_CACHE"] = self.d
        os.environ.pop("NCLI_TOOLS_TTL", None)

    def tearDown(self):
        if self.old is None:
            os.environ.pop("NCLI_CACHE", None)
        else:
            os.environ["NCLI_CACHE"] = self.old
        shutil.rmtree(self.d, ignore_errors=True)


class Validator(unittest.TestCase):
    S = TOOLS[2]["inputSchema"]   # entity_modify

    def v(self, args):
        return nc_tools.validate(self.S, args)

    def test_valid(self):
        self.assertEqual(self.v({"id": 3, "position": [1, 2, 3], "mode": "set"}), [])

    def test_required_missing(self):
        p = self.v({"name": "x"})
        self.assertEqual(len(p), 1)
        self.assertIn("id is required", p[0])

    def test_wrong_type_and_bool_is_not_integer(self):
        self.assertIn("must be integer", self.v({"id": "a"})[0])
        self.assertIn("must be integer", self.v({"id": True})[0])
        self.assertEqual(self.v({"id": 4.0}), [])           # 4.0 is a whole number

    def test_enum_lists_the_valid_values(self):
        p = self.v({"id": 1, "mode": "zap"})
        self.assertIn("one of: set, add", p[0])

    def test_vec3_length(self):
        self.assertIn("at least 3", self.v({"id": 1, "position": [1, 2]})[0])
        self.assertIn("at most 3", self.v({"id": 1, "position": [1, 2, 3, 4]})[0])
        self.assertIn("position[1] must be number", self.v({"id": 1, "position": [1, "a", 3]})[0])

    def test_number_for_a_string_is_accepted_like_the_editor_does(self):
        self.assertEqual(self.v({"id": 1, "name": 5}), [])

    def test_bounds(self):
        s = TOOLS[1]["inputSchema"]
        self.assertIn(">= 1", nc_tools.validate(s, {"seconds": 0})[0])
        self.assertIn("<= 120", nc_tools.validate(s, {"seconds": 500})[0])

    def test_unknown_args_are_warnings_not_errors(self):
        self.assertEqual(nc_tools.unknown_args(self.S, {"id": 1, "positon": [0, 0, 0]}), ["positon"])
        self.assertEqual(self.v({"id": 1, "positon": [0, 0, 0]}), [])
        self.assertEqual(nc_tools.unknown_args(self.S, {"id": 1, "_idempotency_key": "x"}), [])

    def test_oneof_and_nested(self):
        s = {"type": "object", "properties": {"x": {"oneOf": [{"type": "integer"}, {"type": "string", "enum": ["a"]}]},
                                              "o": {"type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"]}}}
        self.assertEqual(nc_tools.validate(s, {"x": 3}), [])
        self.assertEqual(nc_tools.validate(s, {"x": "a"}), [])
        self.assertTrue(nc_tools.validate(s, {"x": "b"}))
        self.assertIn("o.n is required", nc_tools.validate(s, {"o": {}})[0])

    def test_null_schema_validates_anything(self):
        self.assertEqual(nc_tools.validate({}, {"a": 1}), [])
        self.assertEqual(nc_tools.validate(None, 5), [])


class Examples(unittest.TestCase):
    def test_required_and_action_first(self):
        self.assertEqual(nc_tools.example_args(TOOLS[2]["inputSchema"]), {"id": 0})
        ex = nc_tools.example_args(TOOLS[3]["inputSchema"])
        self.assertEqual(ex, {"action": "list"})   # a read-only verb is preferred in an example

    def test_example_validates(self):
        for t in TOOLS:
            self.assertEqual(nc_tools.validate(t["inputSchema"], nc_tools.example_args(t["inputSchema"])), [], t["name"])

    def test_vec3_example_has_three_numbers(self):
        s = {"type": "object", "properties": {"p": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}}, "required": ["p"]}
        self.assertEqual(nc_tools.example_args(s), {"p": [0, 0, 0]})

    def test_coordinate_note(self):
        self.assertIn("Z up", nc_tools.coordinate_note(TOOLS[2]))
        self.assertEqual(nc_tools.coordinate_note(TOOLS[3]), "")
        self.assertIn("Y up", nc_tools.coordinate_note({"name": "run_lua", "description": "", "inputSchema": {}}))


class Fingerprint(unittest.TestCase):
    def test_stable_and_sensitive(self):
        a = nc_tools.fingerprint(TOOLS)
        self.assertEqual(a, nc_tools.fingerprint(list(reversed(TOOLS))))      # order does not matter
        changed = json.loads(json.dumps(TOOLS))
        changed[1]["inputSchema"]["properties"]["seconds"]["maximum"] = 300
        self.assertNotEqual(a, nc_tools.fingerprint(changed))                 # a schema change is a new build


class Catalog(CacheCase):
    def rpc_factory(self, tools=TOOLS, fail=False, page=0):
        calls = []

        def rpc(method, params=None):
            calls.append(method)
            if fail:
                raise RuntimeError("editor down")
            if method == "initialize":
                return {"serverInfo": {"name": "fake"}}
            cursor = int((params or {}).get("cursor") or 0)
            part = tools[cursor:cursor + page] if page else tools
            res = {"tools": part}
            if page and cursor + page < len(tools):
                res["nextCursor"] = str(cursor + page)
            return res
        return rpc, calls

    def test_live_then_cache_within_ttl(self):
        rpc, calls = self.rpc_factory()
        cat, src = nc_tools.get_catalog(rpc, "http://x")
        self.assertEqual((src, len(cat["tools"])), ("live", len(TOOLS)))
        n = len(calls)
        cat, src = nc_tools.get_catalog(rpc, "http://x")
        self.assertEqual(src, "cache")
        self.assertEqual(len(calls), n, "a fresh cache must not ask the editor again")

    def test_refresh_and_ttl_and_other_endpoint(self):
        rpc, calls = self.rpc_factory()
        nc_tools.get_catalog(rpc, "http://x")
        n = len(calls)
        self.assertEqual(nc_tools.get_catalog(rpc, "http://x", refresh=True)[1], "live")
        self.assertGreater(len(calls), n)
        os.environ["NCLI_TOOLS_TTL"] = "0"
        self.assertEqual(nc_tools.get_catalog(rpc, "http://x")[1], "live")
        os.environ.pop("NCLI_TOOLS_TTL")
        self.assertEqual(nc_tools.get_catalog(rpc, "http://other:1")[1], "live")   # another editor than the cached one

    def test_stale_cache_when_the_editor_does_not_answer(self):
        rpc, _ = self.rpc_factory()
        nc_tools.get_catalog(rpc, "http://x")
        down, _ = self.rpc_factory(fail=True)
        cat, src = nc_tools.get_catalog(down, "http://x", refresh=True)
        self.assertEqual(src, "stale-cache")
        self.assertIn("perf_sample", cat["tools"])

    def test_no_editor_no_cache_is_an_error(self):
        down, _ = self.rpc_factory(fail=True)
        with self.assertRaises(nc_tools.ToolError):
            nc_tools.get_catalog(down, "http://x")
        with self.assertRaises(nc_tools.ToolError):
            nc_tools.get_catalog(down, "http://x", offline=True)

    def test_offline_never_asks(self):
        rpc, calls = self.rpc_factory()
        nc_tools.get_catalog(rpc, "http://x")
        n = len(calls)
        self.assertEqual(nc_tools.get_catalog(rpc, "http://x", offline=True)[1], "cache")
        self.assertEqual(len(calls), n)

    def test_paged_listing_is_followed(self):
        rpc, calls = self.rpc_factory(page=1)
        cat, _ = nc_tools.get_catalog(rpc, "http://x")
        self.assertEqual(len(cat["tools"]), len(TOOLS))
        self.assertEqual(calls.count("tools/list"), len(TOOLS))

    def test_new_build_is_a_new_file_and_old_ones_stay(self):
        rpc, _ = self.rpc_factory()
        a, _ = nc_tools.get_catalog(rpc, "http://x")
        newer = TOOLS + [{"name": "brand_new", "description": "landed today", "inputSchema": {"type": "object", "properties": {}}}]
        rpc2, _ = self.rpc_factory(tools=newer)
        b, _ = nc_tools.get_catalog(rpc2, "http://x", refresh=True)
        self.assertNotEqual(a["fingerprint"], b["fingerprint"])
        self.assertTrue(os.path.isfile(os.path.join(self.d, "tools-%s.json" % a["fingerprint"])))
        self.assertIn("brand_new", nc_tools.load_cached()["tools"])
        self.assertNotIn("brand_new", nc_tools.load_cached(a["fingerprint"])["tools"])

    def test_grep_and_suggest(self):
        rpc, _ = self.rpc_factory()
        cat, _ = nc_tools.get_catalog(rpc, "http://x")
        self.assertEqual([r["name"] for r in nc_tools.grep_tools(cat, "frame rate")], ["perf_sample"])
        self.assertEqual([r["name"] for r in nc_tools.grep_tools(cat, "^position$")], ["entity_modify"])   # an argument name
        self.assertIn("perf_sample", nc_tools.suggest(cat, "perf_samples"))
        self.assertEqual(nc_tools.grep_tools(cat, "[unclosed")[0:0], [])                                    # a bad regex is searched as text


class CheckedCall(CacheCase):
    """ncli.checked_tool_call against a fake Editor."""

    class FakeClient:
        url = "http://fake"
        timeout = 120

    class FakeEd:
        def __init__(self, tools, client):
            self.tools, self.client, self.advise, self.sent, self.lists = tools, client, True, [], 0

        def endpoint(self):
            return self.client.url

        def rpc(self, method, params=None):
            if method == "initialize":
                return {}
            self.lists += 1
            return {"tools": self.tools}

        def call(self, tool, args=None, raw=False):
            self.sent.append((tool, args))
            return {"ok": True}

    def ed(self, tools=TOOLS):
        return self.FakeEd(tools, self.FakeClient())

    def test_refuses_invalid_arguments_before_sending(self):
        ed = self.ed()
        with self.assertRaises(ncli.McpError) as cm:
            ncli.checked_tool_call(ed, None, "entity_modify", {"name": "x"})
        self.assertIn("id is required", str(cm.exception))
        self.assertEqual(ed.sent, [])

    def test_valid_call_goes_through_and_raises_the_timeout(self):
        ed = self.ed()
        ed.client.timeout = 5
        ncli.checked_tool_call(ed, None, "perf_sample", {"seconds": 10})
        self.assertEqual(ed.sent, [("perf_sample", {"seconds": 10})])
        self.assertGreaterEqual(ed.client.timeout, 120)      # the tool's own timeout (tools/list _meta)

    def test_no_validate_sends_anyway(self):
        ed = self.ed()
        ncli.checked_tool_call(ed, None, "entity_modify", {"name": "x"}, validate=False)
        self.assertEqual(len(ed.sent), 1)

    def test_a_tool_from_a_newer_build_is_found_by_reading_the_list_again(self):
        ed = self.ed()
        ncli.checked_tool_call(ed, None, "editor_state", {})          # caches the old listing
        newer = TOOLS + [{"name": "brand_new", "description": "x", "inputSchema": {"type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"]}}]
        ed.tools = newer
        lists = ed.lists
        ncli.checked_tool_call(ed, None, "brand_new", {"n": 1})        # not in the cache: refresh once, then validate against the new schema
        self.assertGreater(ed.lists, lists)
        with self.assertRaises(ncli.McpError):
            ncli.checked_tool_call(ed, None, "brand_new", {})

    def test_a_changed_schema_is_picked_up_before_refusing(self):
        ed = self.ed()
        ncli.checked_tool_call(ed, None, "perf_sample", {"seconds": 10})
        changed = json.loads(json.dumps(TOOLS))
        changed[1]["inputSchema"]["properties"]["seconds"]["maximum"] = 600
        ed.tools = changed
        ncli.checked_tool_call(ed, None, "perf_sample", {"seconds": 300})   # refused by the cached schema, allowed by the new one
        self.assertEqual(ed.sent[-1], ("perf_sample", {"seconds": 300}))


class EndToEnd(CacheCase):
    """ncli in a subprocess against the fake editor (JSON-RPC over HTTP, token, the real argument parser)."""

    def setUp(self):
        super().setUp()
        self.srv = FakeEditor(token="tok").start()
        self.proj = tempfile.mkdtemp()

    def tearDown(self):
        self.srv.stop()
        shutil.rmtree(self.proj, ignore_errors=True)
        super().tearDown()

    def run_ncli(self, *args, expect=0):
        env = dict(os.environ, NCLI_CACHE=self.d, NC_EDITOR_PREF_DIR=self.proj)
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "ncli.py"), "--port", str(self.srv.port), "--token", "tok", "--project", self.proj] + list(args),
                           capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(r.returncode, expect, r.stdout + r.stderr)
        return r

    def test_tools_list_grep_and_one(self):
        out = json.loads(self.run_ncli("tools").stdout)
        self.assertEqual(out["count"], len(TOOLS))
        self.assertEqual(out["source"], "live")
        self.assertEqual(out["tools"]["entity_modify"]["required"], ["id"])
        out = json.loads(self.run_ncli("tools", "--grep", "capture").stdout)
        self.assertEqual(list(out["tools"]), ["profile_read"])
        out = json.loads(self.run_ncli("tools", "perf_sample").stdout)
        self.assertEqual(out["name"], "perf_sample")
        self.assertIn("ncli tool perf_sample", out["example"]["cmd"])
        self.assertEqual(json.loads(self.run_ncli("tools", "--names").stdout)["names"][0], "editor_state")

    def test_second_tools_call_uses_the_cache(self):
        self.run_ncli("tools")
        n = self.srv.list_calls
        out = json.loads(self.run_ncli("tools", "--names").stdout)
        self.assertEqual(out["source"], "cache")
        self.assertEqual(self.srv.list_calls, n)
        json.loads(self.run_ncli("tools", "--refresh", "--names").stdout)
        self.assertGreater(self.srv.list_calls, n)

    def test_tool_generic_call_with_args_and_file(self):
        out = json.loads(self.run_ncli("tool", "entity_modify", "--args", '{"id": 7, "position": [1, 2, 3]}').stdout)
        self.assertEqual(out["args"]["id"], 7)
        p = os.path.join(self.proj, "a.json")
        with open(p, "w") as f:
            json.dump({"seconds": 3}, f)
        out = json.loads(self.run_ncli("tool", "perf_sample", "--args", "@" + p).stdout)
        self.assertEqual(out["tool"], "perf_sample")

    def test_tool_refuses_bad_arguments_without_sending(self):
        r = self.run_ncli("tool", "entity_modify", "--args", '{"name": "x"}', expect=2)
        self.assertIn("id is required", r.stdout)
        self.assertEqual([c for c in self.srv.calls if c[0] == "entity_modify"], [])
        self.run_ncli("tool", "entity_modify", "--args", '{"name": "x"}', "--no-validate")
        self.assertEqual(len([c for c in self.srv.calls if c[0] == "entity_modify"]), 1)

    def test_example_and_dry_run(self):
        out = json.loads(self.run_ncli("tool", "entity_modify", "--example").stdout)
        self.assertEqual(out["args"], {"id": 0})
        out = json.loads(self.run_ncli("tool", "perf_sample", "--args", '{"seconds": 999}', "--dry-run", expect=2).stdout)
        self.assertFalse(out["ok"])
        self.assertEqual([c for c in self.srv.calls if c[0] == "perf_sample"], [])

    def test_unknown_tool_is_still_sent_with_a_hint(self):
        r = self.run_ncli("tool", "perf_samples", "--args", "{}", expect=2)
        self.assertIn("did you mean: perf_sample", r.stderr)

    def test_call_validates_too(self):
        self.run_ncli("call", "entity_modify", '{"name": "x"}', expect=2)
        self.run_ncli("call", "entity_modify", '{"id": 1}')

    def test_friendly_commands_still_work(self):
        self.srv.handlers["editor_state"] = {"project": "P", "scene_file": "L.nclevel", "entity_count": 2, "unsaved_changes": False, "play_state": "editing"}
        out = json.loads(self.run_ncli("ping").stdout)
        self.assertEqual(out["project"], "P")

    def test_a_tool_added_by_the_engine_works_at_once(self):
        self.srv.tools.append({"name": "brand_new", "description": "landed today", "inputSchema": {"type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"]}})
        out = json.loads(self.run_ncli("tool", "brand_new", "--args", '{"n": 2}').stdout)
        self.assertEqual(out["args"], {"n": 2})
        self.run_ncli("tool", "brand_new", "--args", "{}", expect=2)


if __name__ == "__main__":
    unittest.main()
