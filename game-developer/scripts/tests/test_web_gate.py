#!/usr/bin/env python3
"""Offline tests of web_gate.py with fake projects (no bun, no cargo):  python -m unittest discover -s scripts/tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import web_gate as wg  # noqa: E402


def write(root, rel, text):
    path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def design_project(root, passing):
    write(root, "design/__init__.py", "")
    write(root, "design/test_thing.py", "import unittest\n\nclass T(unittest.TestCase):\n    def test_it(self):\n        self.assertTrue(%s)\n" % ("True" if passing else "False"))


NO_TOOLS = lambda name: None  # noqa: E731


class Gate(unittest.TestCase):
    def test_a_passing_design_test_gives_no_issue(self):
        with tempfile.TemporaryDirectory() as d:
            design_project(d, True)
            r = wg.run_gate(d, timeout=60, which=NO_TOOLS)
            self.assertEqual(r["issues"], 0)
            self.assertEqual([(c["name"], c["ok"]) for c in r["checks"]], [("design", True)])
            self.assertIn("design", [c["name"] for c in r["checks"]])
            self.assertEqual({s["name"] for s in r["skipped"]}, {"rules", "types", "page"})

    def test_a_failing_design_test_is_one_issue_with_its_tail(self):
        with tempfile.TemporaryDirectory() as d:
            design_project(d, False)
            r = wg.run_gate(d, timeout=60, which=NO_TOOLS)
            self.assertEqual(r["issues"], 1)
            self.assertFalse(r["checks"][0]["ok"])
            self.assertIn("FAILED", r["checks"][0]["tail"])

    def test_an_empty_project_skips_everything(self):
        with tempfile.TemporaryDirectory() as d:
            r = wg.run_gate(d, timeout=60)
            self.assertEqual(r["issues"], 0)
            self.assertEqual(r["checks"], [])
            self.assertEqual({s["name"] for s in r["skipped"]}, {"design", "rules", "types", "page"})

    def test_a_missing_tool_is_skipped_and_strict_makes_it_an_issue(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "rules/Cargo.toml", "[package]\n")
            r = wg.run_gate(d, which=NO_TOOLS)
            self.assertEqual(r["issues"], 0)
            self.assertIn("cargo", [s["reason"] for s in r["skipped"] if s["name"] == "rules"][0])
            self.assertEqual(wg.run_gate(d, which=NO_TOOLS, strict=True)["issues"], 1)

    def test_the_commands_are_plain_argument_lists_in_the_right_folders(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "design/__init__.py", "")
            write(d, "rules/Cargo.toml", "[package]\n")
            write(d, "page/tsconfig.json", "{}")
            write(d, "page/node_modules/.keep", "")
            write(d, "page/src/a.test.ts", "")
            seen = []

            def fake_run(argv, cwd=None, **kw):
                seen.append((argv, cwd))
                return subprocess.CompletedProcess(argv, 0, stdout="ok", stderr="")

            r = wg.run_gate(d, which=lambda n: "/x/" + n, run=fake_run)
            self.assertEqual(r["issues"], 0)
            names = [c["name"] for c in r["checks"]]
            self.assertEqual(names, ["design", "rules", "types", "page"])
            self.assertEqual(seen[1][0], ["/x/cargo", "test", "--manifest-path", os.path.join("rules", "Cargo.toml")])
            self.assertEqual(seen[2], (["/x/bunx", "tsc", "--noEmit"], os.path.join(d, "page")))
            self.assertEqual(seen[3], (["/x/bun", "test"], os.path.join(d, "page")))

    def test_a_timeout_is_a_failure(self):
        with tempfile.TemporaryDirectory() as d:
            design_project(d, True)

            def slow(argv, **kw):
                raise subprocess.TimeoutExpired(argv, kw.get("timeout"))

            r = wg.run_gate(d, timeout=1, which=NO_TOOLS, run=slow)
            self.assertEqual(r["issues"], 1)
            self.assertIn("timeout", r["checks"][0]["tail"])


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, os.path.join(HERE, "..", "web_gate.py")] + list(args), capture_output=True, text=True, encoding="utf-8")

    def test_it_writes_the_file_and_the_exit_code_follows_the_issues(self):
        with tempfile.TemporaryDirectory() as d:
            design_project(d, False)
            out = os.path.join(d, ".gds", "lint", "scene-lint-web.json")
            p = self.run_cli(d, "--out", out, "--timeout", "60")
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            with open(out, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["issues"], 1)
            self.assertEqual(json.loads(p.stdout)["issues"], 1)

    def test_nothing_to_check_exits_zero_and_the_lint_line_is_the_gate_line(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.run_cli(d, "--lint-line")
            self.assertEqual(p.returncode, 0)
            self.assertEqual(p.stdout.strip(), 'lint: {"issues":0}')

    def test_root_points_at_the_folder_with_the_sources(self):
        with tempfile.TemporaryDirectory() as d:
            design_project(os.path.join(d, "game"), True)
            p = self.run_cli(d, "--root", os.path.join(d, "game"), "--timeout", "60")
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertEqual([c["name"] for c in json.loads(p.stdout)["checks"]], ["design"])


if __name__ == "__main__":
    unittest.main()
