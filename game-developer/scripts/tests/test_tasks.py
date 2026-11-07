#!/usr/bin/env python3
"""Tests of tasks.py (GAME_TASKS.md updates) and its agreement with panel.py:  python scripts/tests/test_tasks.py [-v]"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import panel  # noqa: E402
import tasks  # noqa: E402

TEMPLATE = os.path.join(HERE, "..", "..", "templates", "GAME_TASKS.md")
SCRIPT = os.path.join(HERE, "..", "tasks.py")


def run(project, *args):
    r = subprocess.run([sys.executable, SCRIPT, "--project", project, *args], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout, r.stderr


class Tasks(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        with open(TEMPLATE, encoding="utf-8") as f:
            self.original = f.read()
        with open(os.path.join(self.root, "GAME_TASKS.md"), "w", encoding="utf-8") as f:
            f.write(self.original)

    def text(self):
        with open(os.path.join(self.root, "GAME_TASKS.md"), encoding="utf-8") as f:
            return f.read()

    def test_self_test(self):
        r = subprocess.run([sys.executable, SCRIPT, "self-test"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_start_done_and_the_panel_sees_it(self):
        code, out, _ = run(self.root, "start", "001", "020")
        self.assertEqual(code, 0)
        self.assertIn("◐ TASK-001 avviato", out)
        states = {t["id"]: t["state"] for t in panel.tasks(self.root)["rows"]}
        self.assertEqual((states["001"], states["020"]), ("active", "active"))
        code, out, _ = run(self.root, "done", "1", "--min", "4")
        self.assertIn("✓ TASK-001 fatto (4 min)", out)
        self.assertIn("pronti: TASK-002", out)
        t = panel.tasks(self.root)
        self.assertEqual([d["id"] for d in t["done"]], ["001"])
        self.assertIn("- **Totale:** 13 · **Fatti:** 1 (8%) · **In corso:** 1 · **Bloccati:** 0", self.text())

    def test_only_named_rows_change(self):
        run(self.root, "start", "TASK-030")
        before, after = self.original.splitlines(), self.text().splitlines()
        changed = [b for a, b in zip(before, after) if a != b]
        self.assertEqual(len(before), len(after))
        self.assertEqual(len(changed), 2)                            # the row and the Stato Globale line
        self.assertTrue(any(c.startswith("| TASK-030 ") and "| [/] |" in c for c in changed))

    def test_block_and_dependants(self):
        run(self.root, "done", "1", "--min", "1")
        code, out, _ = run(self.root, "block", "002", "--reason", "licenza")
        self.assertIn("⚠ TASK-002 bloccato", out)
        reg = tasks.Registry(os.path.join(self.root, "GAME_TASKS.md"))
        self.assertNotIn("TASK-010", reg.ready())                    # 010 depends on the blocked 002
        self.assertIn("TASK-020", reg.ready())

    def test_unknown_id_fails_without_writing(self):
        code, _, err = run(self.root, "done", "TASK-555")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.text(), self.original)

    def test_todo_json_for_the_client_list(self):
        run(self.root, "start", "001")
        code, out, _ = run(self.root, "todo", "--json")
        import json
        items = json.loads(out)
        self.assertEqual(items[0], {"id": "TASK-001", "content": items[0]["content"], "status": "in_progress"})
        self.assertTrue(all(i["status"] in ("in_progress", "pending", "completed") for i in items))


if __name__ == "__main__":
    unittest.main()
