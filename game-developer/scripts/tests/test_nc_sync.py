#!/usr/bin/env python3
"""Tests of nc_sync.py (the offline generator of references/nucleon/tools.generated.md and its coverage check) against a FIXTURE engine tree
written to a temp folder: no engine checkout needed. One more test reads the real checkout when D:/Nucleon exists (read only).
python scripts/tests/test_nc_sync.py [-v]"""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..")
sys.path.insert(0, SCRIPTS)
import nc_sync  # noqa: E402

CPP_A = r'''
// a registration file of the fixture
void addThings(std::vector<Tool>& tools) {
  {
    Tool t;
    t.name = "thing_get";   // "quoted" in a comment
    t.title = "Get a thing";
    t.category = "level";
    t.description = "Reads a thing. "
      "Second sentence with a \"quote\" in it.";
    t.inputSchema = object({
      {"id",integer("The thing id")},
      {"mode",stringEnum({"fast","slow"},"How to read it")},
      {"where",vec3("x, y, z meters")},
      {"tags",{{"type","array"},{"items",{{"type","string"}}},{"description","Tags to match"}}},
    },{"id"});
    t.readOnly = true;
    add(std::move(t));
  }
  {
    Tool t;
    t.name = "thing_set";
    t.description = std::string("Writes a thing.")+kCoordinates;
    t.inputSchema = object({{"id",integer("id")},{"action",stringEnum({"reset","apply","list"},"verb")}});
    add(std::move(t));
  }
}
'''
CPP_B = r'''
void addOther(std::vector<Tool>& out) {
  Tool tool;
  tool.name = "other_tool";
  tool.description = "Uses another variable name.";
  tool.category = "world";
  tool.inputSchema = object(json::object());
  out.push_back(std::move(tool));
}
'''
CPP_CAT = r'''
static const struct {const char* name; const char* cat;} kCats[] = {
  {"thing_set","entity"},{"unregistered","core"},
};
'''
MCP_MD = '''# MCP
## Tools

| Tool | What it does |
|------|--------------|
| `thing_get` | reads one thing, curated words |
| `thing_set` / `thing_list` | writes things |
| `only_in_docs` | a row without a registration |

### Later section

**`other_tool`** is described in prose only.
'''
CLI_MD = '''# CLI
NucleonEditor -level list D:\\Games\\Arena --json
NucleonEditor -toggles list --json
'''
AGENT_CLI = '''
const char* const kCommands[] = {"-level","-toggles","-sprite-slice","--version",nullptr};
'''
NCLI = '''
def cmd_things(a, ed):
    ed.call("thing_get", {"id": 1})

def cmd_toggles(a, ed):
    ed.call("thing_set", {})

def helper(ed):
    return ed.call("other_tool", {})

def cmd_world(a, ed):
    helper(ed)
'''


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


class Parsing(unittest.TestCase):
    def test_strip_comments_keeps_strings(self):
        self.assertEqual(nc_sync.strip_comments('a = "x // not a comment"; // gone\nb /* gone */ = 1;'), 'a = "x // not a comment"; \nb  = 1;')

    def test_literals_concatenate_and_unescape(self):
        self.assertEqual(nc_sync.literals('"a \\"b\\"" "c" + std::string("d") + kX'), 'a "b"cd')

    def test_parse_schema_types_enum_required(self):
        s = nc_sync.parse_schema('object({{"id",integer("The id")},{"m",stringEnum({"a","b"},"Mode")},{"v",vec3("pos")},{"t",{{"type","array"},{"items",{{"type","string"}}},{"description","Tags"}}}},{"id"})')
        self.assertEqual(s["required"], ["id"])
        self.assertEqual(s["properties"]["id"], {"type": "integer", "description": "The id"})
        self.assertEqual(s["properties"]["m"]["enum"], ["a", "b"])
        self.assertEqual(s["properties"]["v"]["minItems"], 3)
        self.assertEqual(s["properties"]["t"]["type"], "array")
        self.assertEqual(s["properties"]["t"]["description"], "Tags")

    def test_parse_schema_not_understood_gives_none(self):
        self.assertIsNone(nc_sync.parse_schema("makeSchema(kProps)"))
        self.assertEqual(nc_sync.parse_schema("object(json::object())"), {"type": "object", "properties": {}})

    def test_cpp_tools_both_variable_names(self):
        a = {t["name"]: t for t in nc_sync.parse_cpp_tools(CPP_A)}
        self.assertEqual(sorted(a), ["thing_get", "thing_set"])
        self.assertEqual(a["thing_get"]["category"], "level")
        self.assertIn('Second sentence with a "quote" in it.', a["thing_get"]["description"])
        self.assertEqual(a["thing_get"]["inputSchema"]["required"], ["id"])
        b = nc_sync.parse_cpp_tools(CPP_B)
        self.assertEqual([t["name"] for t in b], ["other_tool"])      # `Tool tool;` (the engine's own check misses a variable not called t)
        self.assertEqual(b[0]["category"], "world")

    def test_category_map(self):
        self.assertEqual(nc_sync.parse_category_map('{"editor_state","core"},{"build","build"},{"x","nope"}'), {"editor_state": "core", "build": "build"})

    def test_md_rows_splits_shared_rows(self):
        rows = nc_sync.md_rows(MCP_MD)
        self.assertEqual(sorted(rows), ["only_in_docs", "thing_get", "thing_list", "thing_set"])
        self.assertEqual(rows["thing_set"][0], "writes things")

    def test_friendly_paths_direct_and_through_a_helper(self):
        fr = nc_sync.friendly_paths(NCLI, {"thing_get", "thing_set", "other_tool"})
        self.assertEqual(fr["thing_get"], ["things"])
        self.assertEqual(fr["thing_set"], ["toggles"])
        self.assertEqual(fr["other_tool"], ["world"])


class Fixture(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.root = os.path.join(self.d, "engine")
        write(os.path.join(self.root, "editor", "src", "mcp", "mcp_a.cpp"), CPP_A)
        write(os.path.join(self.root, "editor", "src", "mcp", "mcp_b.cpp"), CPP_B)
        write(os.path.join(self.root, "editor", "src", "mcp", "mcp_tools.cpp"), CPP_CAT)
        write(os.path.join(self.root, "editor", "src", "app", "agent_cli.cpp"), AGENT_CLI)
        write(os.path.join(self.root, "docs", "editor", "MCP.md"), MCP_MD)
        write(os.path.join(self.root, "docs", "editor", "CLI.md"), CLI_MD)
        self.ncli = os.path.join(self.d, "ncli.py")
        write(self.ncli, NCLI)
        self.out = os.path.join(self.d, "out", "tools.generated.md")
        self.json = os.path.join(self.d, "out", "tools.json")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def gen(self):
        return nc_sync.generate(self.root, self.out, self.json, self.ncli)

    def text(self):
        with open(self.out, encoding="utf-8") as f:
            return f.read()


class Generation(Fixture):
    def test_generate_content(self):
        res = self.gen()
        self.assertEqual(res["tools"], 5)               # registered: thing_get, thing_set, other_tool; named only in MCP.md: only_in_docs, thing_list
        self.assertEqual(res["registered"], 3)
        t = self.text()
        self.assertTrue(t.startswith("<!-- nc_sync: "))
        head = nc_sync.read_header(self.out)
        self.assertEqual(head["tools"], 5)
        self.assertEqual(len(head["mcp_md_sha256"]), 64)
        self.assertIn("### `thing_get`", t)
        self.assertIn("- Purpose: reads one thing, curated words", t)               # the curated MCP.md row wins over the C++ text
        self.assertIn("`id*` (integer): The thing id", t)                            # required marker
        self.assertIn("`mode` (enum fast|slow)", t)
        self.assertIn("Z up", t)                                                      # a vec3 argument -> coordinate note
        self.assertIn("ncli tool thing_get --args '{\"id\":0}'", t)
        self.assertIn("- Friendly: `ncli things`", t)
        self.assertIn("ncli tool thing_set --args '{\"action\":\"list\"}'", t)        # an example reads (list), it does not reset
        self.assertIn("Uses another variable name.", t)
        self.assertIn("named in MCP.md, no registration found", t)   # only_in_docs is flagged
        self.assertIn("| `-level` | `ncli exe raw -- -level ...` | `NucleonEditor -level list", t)
        self.assertIn("| `-toggles` | `ncli toggles` |", t)
        self.assertNotIn("| `--version` |", t)

    def test_category_from_the_map_and_grouping(self):
        self.gen()
        t = self.text()
        self.assertLess(t.index("## Level"), t.index("## Entities"))                 # the order of the areas is fixed
        self.assertIn("### `thing_set`", t.split("## Entities")[1].split("\n## ")[0])   # the category came from the {"thing_set","entity"} map

    def test_json_companion(self):
        self.gen()
        data = json.load(open(self.json, encoding="utf-8"))
        self.assertEqual(data["tools"]["thing_get"]["required"], ["id"])
        self.assertEqual(data["tools"]["thing_get"]["friendly"], ["things"])
        self.assertFalse(data["tools"]["only_in_docs"]["registered"])

    def test_live_generation_from_a_listing(self):
        cat = {"fingerprint": "abc", "tools": {"x_tool": {"name": "x_tool", "description": "Does x. More words here.", "_meta": {"nucleon/category": "play"},
                                                          "inputSchema": {"type": "object", "properties": {"n": {"type": "integer", "description": "count"}}, "required": ["n"]}}}}
        res = nc_sync.generate_live(cat, self.out, self.json, self.ncli)
        self.assertEqual(res["tools"], 1)
        t = self.text()
        self.assertIn("### `x_tool`", t)
        self.assertIn('"source":"live editor"', t.splitlines()[0])
        self.assertIn("## Play, profiling and measurement", t)


class Check(Fixture):
    def test_fresh_file_passes(self):
        self.gen()
        report, code = nc_sync.check(self.root, self.out, self.ncli)
        self.assertEqual(code, 0, report)
        self.assertEqual(report["stale"], [])
        self.assertEqual(report["missing_reference_entry"], [])

    def test_missing_file_is_stale(self):
        report, code = nc_sync.check(self.root, self.out, self.ncli)
        self.assertEqual(code, 1)
        self.assertTrue(report["stale"])

    def test_mcp_md_changed_is_stale(self):
        self.gen()
        write(os.path.join(self.root, "docs", "editor", "MCP.md"), MCP_MD + "\n| `later` | more |\n")
        report, code = nc_sync.check(self.root, self.out, self.ncli)
        self.assertEqual(code, 1)
        self.assertTrue(any("mcp_md" in s for s in report["stale"]))

    def test_a_new_registration_is_stale_and_missing(self):
        self.gen()
        write(os.path.join(self.root, "editor", "src", "mcp", "mcp_c.cpp"), CPP_B.replace("other_tool", "brand_new"))
        report, code = nc_sync.check(self.root, self.out, self.ncli)
        self.assertEqual(code, 1)
        self.assertIn("brand_new", report["missing_reference_entry"])
        self.assertTrue(any("src" in s for s in report["stale"]))
        self.gen()
        report, code = nc_sync.check(self.root, self.out, self.ncli)
        self.assertEqual(code, 0)

    def test_older_than_mcp_md_by_date_is_stale(self):
        self.gen()
        md = os.path.join(self.root, "docs", "editor", "MCP.md")
        future = time.time() + 3600
        os.utime(md, (future, future))                  # same bytes, newer file: the spec says "older than MCP.md" fails
        report, code = nc_sync.check(self.root, self.out, self.ncli)
        self.assertEqual(code, 1)
        self.assertTrue(any("older" in s for s in report["stale"]))

    def test_gaps_are_listed_and_strict_fails_on_them(self):
        self.gen()
        report, code = nc_sync.check(self.root, self.out, self.ncli)
        self.assertEqual(code, 0)
        self.assertIn("only_in_docs", report["no_friendly_ncli_path"]["tools"])
        self.assertIn("-level", report["cli_commands_without_friendly_path"])
        self.assertNotIn("-toggles", report["cli_commands_without_friendly_path"])
        self.assertEqual(report["in_mcp_md_table_not_registered"], ["only_in_docs", "thing_list"])
        self.assertEqual(report["registered_not_named_in_mcp_md"], [])               # other_tool is named in the prose of MCP.md
        _, code = nc_sync.check(self.root, self.out, self.ncli, strict=True)
        self.assertEqual(code, 1)

    def test_main_exit_codes(self):
        self.gen()
        self.assertEqual(nc_sync.main(["--root", self.root, "--out", self.out, "--ncli", self.ncli, "--check", "--text"]), 0)
        os.remove(self.out)
        self.assertEqual(nc_sync.main(["--root", self.root, "--out", self.out, "--ncli", self.ncli, "--check", "--text"]), 1)
        self.assertEqual(nc_sync.main(["--root", os.path.join(self.d, "nothing"), "--check"]), 3)
        self.assertEqual(nc_sync.main(["--root", self.root, "--out", self.out, "--json-out", "", "--ncli", self.ncli, "--quiet"]), 0)
        self.assertTrue(os.path.isfile(self.out))


@unittest.skipUnless(os.path.isfile("D:/Nucleon/docs/editor/MCP.md"), "no Nucleon checkout at D:/Nucleon")
class RealCheckout(unittest.TestCase):
    def test_real_sources_parse(self):
        src = nc_sync.load_sources("D:/Nucleon")
        names = set(src["tools"])
        self.assertGreater(len(names), 90)
        for expected in ("editor_state", "feature_toggles", "profile_read", "perf_sample", "worldgen", "perf_check", "play_control", "canvas_ui"):
            self.assertIn(expected, names)
        self.assertIn("seconds", src["tools"]["perf_sample"]["inputSchema"]["properties"])
        self.assertIn("-toggles", src["commands"])
        # every tool the MCP.md tables name is registered somewhere (no stale doc row)
        self.assertEqual(sorted(set(nc_sync.md_rows(src["mcp_md"])) - names), [])


if __name__ == "__main__":
    unittest.main()
