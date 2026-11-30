#!/usr/bin/env python3
"""Offline tests of engine_inbox.py and install_agents.py:  python scripts/tests/test_engine_inbox.py  [-v]"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import engine_inbox  # noqa: E402
import install_agents  # noqa: E402


class Inbox(unittest.TestCase):
    def test_new_check_and_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "game.log")
            open(log, "w", encoding="utf-8").write("ok\nERROR world.lua:24 attempt to index a boolean\nbye\n")
            r = engine_inbox.new_bug("My Game", "Raycast fails with instances", "S1", "lua-api", build="adad1a6e3", inbox=d,
                                     log=log, step=["add instances", "Raycast in Play"], gate="docs/gates/12.md")
            self.assertFalse(r["duplicate"])
            errs, warns = engine_inbox.check_file(r["path"])
            self.assertEqual(errs, [])
            self.assertEqual(warns, [])
            head, body = engine_inbox.parse(r["path"])
            self.assertEqual(head["status"], "open")
            self.assertEqual(head["severity"], "S1")
            self.assertIn("ERROR world.lua:24", body)
            self.assertTrue(os.path.isfile(os.path.join(d, r["id"] + ".log")))
            again = engine_inbox.new_bug("Other", "raycast  fails with INSTANCES", "blocker", "lua-api", build="x", inbox=d)
            self.assertTrue(again["duplicate"])
            self.assertEqual(again["path"], r["path"])
            self.assertIn("## Also seen", open(r["path"], encoding="utf-8").read())

    def test_severity_words(self):
        self.assertEqual(engine_inbox.severity_code("crash"), "S0")
        self.assertEqual(engine_inbox.severity_code("Major"), "S2")
        self.assertEqual(engine_inbox.severity_code("s3"), "S3")
        self.assertIsNone(engine_inbox.severity_code("urgent"))

    def test_check_finds_missing_fields(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bad.md")
            open(p, "w", encoding="utf-8").write('---\nid: "x"\nstatus: "maybe"\n---\n# x\n')
            errs, _ = engine_inbox.check_file(p)
            self.assertTrue(any("severity" in e for e in errs))
            self.assertTrue(any("status maybe" in e for e in errs))
            self.assertTrue(any("Repro steps" in e for e in errs))


class Agents(unittest.TestCase):
    def test_install_keeps_owner_edits(self):
        with tempfile.TemporaryDirectory() as proj:
            dest = os.path.join(proj, ".claude", "agents")
            rows = install_agents.plan(dest)
            self.assertTrue(rows and all(a == "new" for _, a, _ in rows))
            self.assertEqual(install_agents.main(["--project", proj]), 0)
            text = open(os.path.join(dest, rows[0][0]), encoding="utf-8").read()
            self.assertNotIn("{{SKILL}}", text)
            self.assertEqual(install_agents.main(["--project", proj, "--check"]), 0)
            with open(os.path.join(dest, rows[0][0]), "a", encoding="utf-8") as f:
                f.write("\nmine\n")
            kept = dict((n, a) for n, a, _ in install_agents.plan(dest))
            self.assertEqual(kept[rows[0][0]], "edited")
            forced = dict((n, a) for n, a, _ in install_agents.plan(dest, force=True))
            self.assertEqual(forced[rows[0][0]], "replace-edited")

    def test_every_agent_has_the_sections(self):
        for name in os.listdir(install_agents.SOURCE):
            if name.startswith("gd-") and name.endswith(".md"):
                text = open(os.path.join(install_agents.SOURCE, name), encoding="utf-8").read()
                self.assertTrue(text.startswith("---\nname: " + name[:-3] + "\n"), name)
                for part in ("description:", "model:", "## Before you start", "## How you work", "## Contract", "## Deliverables"):
                    self.assertIn(part, text, name)


if __name__ == "__main__":
    unittest.main()
