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

    def test_a_row_the_owner_answers_is_marked_for_the_parent(self):
        r = tasks.routing(tasks.registry(self.root), "TASK-001") if hasattr(tasks, "routing") else None
        self.assertIsNotNone(r)
        self.assertFalse(r["owner"])
        text = self.text().replace("| TASK-001 |", "| TASK-001 |", 1)
        lines = text.split("\n")
        i = next(k for k, ln in enumerate(lines) if ln.startswith("| TASK-001 |"))
        cells = lines[i].split("|")
        cells[-2] = " owner:ask "
        lines[i] = "|".join(cells)
        with open(os.path.join(self.root, "GAME_TASKS.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        self.assertTrue(tasks.routing(tasks.registry(self.root), "TASK-001")["owner"])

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

    # ------------------------------------------------------------------------------------------------ guard
    def hand_edit(self, tid="TASK-002", new="[x]"):
        lines = self.text().splitlines(keepends=True)
        i = next(n for n, l in enumerate(lines) if l.startswith(f"| {tid} "))
        lines[i] = lines[i].replace("| [ ] |", f"| {new} |", 1)
        with open(os.path.join(self.root, "GAME_TASKS.md"), "w", encoding="utf-8", newline="") as f:
            f.write("".join(lines))

    def test_stamp_and_journal_after_a_command(self):
        import json
        run(self.root, "start", "001")
        with open(os.path.join(self.root, ".gds", "tasks-stamp.json"), encoding="utf-8") as f:
            stamp = json.load(f)
        self.assertEqual(stamp["rows"]["TASK-001"], "[/]")
        self.assertEqual(stamp["sha"], tasks.file_sha(os.path.join(self.root, "GAME_TASKS.md")))
        entries = tasks.read_journal(self.root)
        self.assertEqual([(e["id"], e["to"], e["cmd"]) for e in entries], [("TASK-001", "[/]", "start")])
        self.assertEqual(tasks.manual_changes(self.root), [])
        self.assertEqual(run(self.root, "verify")[0], 0)

    def test_verify_flags_a_hand_edit_until_adopted(self):
        import json
        self.assertEqual(tasks.manual_changes(self.root), [])          # no stamp yet: nothing to compare
        run(self.root, "start", "001")
        self.hand_edit()
        self.assertEqual(tasks.manual_changes(self.root), [{"id": "TASK-002", "stamp": "[ ]", "now": "[x]"}])
        code, out, _ = run(self.root, "verify", "--json")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["manual"], [{"id": "TASK-002", "stamp": "[ ]", "now": "[x]"}])
        code, out, _ = run(self.root, "done", "001")                   # another command does not launder it
        self.assertEqual(code, 0)
        self.assertEqual(run(self.root, "verify")[0], 2)
        code, out, _ = run(self.root, "adopt")
        self.assertIn("adottate 1", out)
        self.assertEqual(run(self.root, "verify")[0], 0)
        self.assertEqual(tasks.read_journal(self.root)[-1]["by"], "manual-adopted")

    def test_install_guard_chains_a_foreign_hook(self):
        if subprocess.run(["git", "--version"], capture_output=True).returncode != 0:
            self.skipTest("git missing")
        subprocess.run(["git", "init", "-q", self.root], check=True)
        hooks = os.path.join(self.root, ".git", "hooks")
        os.makedirs(hooks, exist_ok=True)
        with open(os.path.join(hooks, "pre-commit"), "w", newline="\n") as f:
            f.write("#!/bin/sh\necho foreign\n")
        code, out, _ = run(self.root, "install-guard")
        self.assertEqual(code, 0, out)
        self.assertIn(tasks.CHAINED, out)
        with open(os.path.join(hooks, tasks.CHAINED)) as f:
            self.assertIn("echo foreign", f.read())
        with open(os.path.join(hooks, "pre-commit"), "rb") as f:
            hook = f.read().decode("utf-8")
        self.assertIn(tasks.HOOK_MARK, hook)
        self.assertNotIn("\r\n", hook)
        self.assertIn(tasks.CHAINED, hook)
        code, out, _ = run(self.root, "install-guard")                 # rerun: updates ours, keeps the chain
        self.assertEqual(code, 0)
        self.assertNotIn("conservato", out)
        with open(os.path.join(hooks, tasks.CHAINED)) as f:
            self.assertIn("echo foreign", f.read())

    def test_install_guard_outside_git(self):
        if subprocess.run(["git", "-C", self.root, "rev-parse"], capture_output=True).returncode == 0:
            self.skipTest("temp dir is inside a git repo")
        code, out, _ = run(self.root, "install-guard")
        self.assertEqual(code, 1)
        self.assertIn("non è un repo git", out)

    def guard(self, stdin):
        r = subprocess.run([sys.executable, os.path.join(HERE, "..", "tasks_guard.py")], input=stdin.encode("utf-8"), capture_output=True)
        return r.returncode, r.stderr.decode("utf-8", "replace")

    def test_claude_hook_reads_stdin(self):
        import json
        run(self.root, "start", "001")
        target = os.path.join(self.root, "GAME_TASKS.md")
        event = lambda p: json.dumps({"tool_name": "Edit", "tool_input": {"file_path": p}, "cwd": self.root})
        self.assertEqual(self.guard(event(target))[0], 0)               # clean
        self.hand_edit()
        self.assertEqual(self.guard(event(os.path.join(self.root, "README.md")))[0], 0)   # other files: silent
        code, err = self.guard(event(target))
        self.assertEqual(code, 2)
        self.assertIn("TASK-002", err)
        self.assertIn("adopt", err)
        self.assertEqual(self.guard(json.dumps({"tool_input": {"file_path": "GAME_TASKS.md"}, "cwd": self.root}))[0], 2)  # relative path
        for garbage in ("", "not json", "[1, 2]", '{"tool_input": "x"}'):
            self.assertEqual(self.guard(garbage)[0], 0, garbage)

    def test_installer_merges_the_claude_hook(self):
        import json
        import shutil
        node = shutil.which("node")
        hooks = os.path.abspath(os.path.join(HERE, "..", "..", "..", "installer", "hooks.mjs"))
        if not node or not os.path.exists(hooks):
            self.skipTest("node or installer missing")
        url = "file:///" + hooks.replace("\\", "/").lstrip("/")
        js = (f"const h = await import({json.dumps(url)});"
              "const mine = {hooks: {PostToolUse: [{matcher: 'Bash', hooks: [{type: 'command', command: 'x'}]}]}, model: 'm'};"
              "const a = h.withTasksGuard(mine, 'py tasks_guard.py');"
              "const b = h.withTasksGuard(a, 'py tasks_guard.py');"
              "const c = h.withoutTasksGuard(b);"
              "console.log(JSON.stringify([a, b, c]));")
        r = subprocess.run([node, "--input-type=module", "-e", js], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        a, b, c = json.loads(r.stdout)
        self.assertEqual(a, b)                                          # idempotent
        self.assertEqual([e["matcher"] for e in a["hooks"]["PostToolUse"]], ["Bash", "Edit|Write|MultiEdit"])
        self.assertEqual(a["model"], "m")
        self.assertEqual(c["hooks"]["PostToolUse"], [{"matcher": "Bash", "hooks": [{"type": "command", "command": "x"}]}])

    # ------------------------------------------------------------------------------------------------ summary
    def test_summary_file(self):
        import json
        run(self.root, "done", "001", "--min", "7")
        run(self.root, "start", "002")
        run(self.root, "block", "020", "--reason", "aspetta il file del proprietario")
        code, out, _ = run(self.root, "summary")
        self.assertEqual(code, 0)
        path = out.strip().splitlines()[-1]
        self.assertRegex(os.path.basename(path), r"^SESSION-\d{4}-\d{2}-\d{2}-\d{4}(-\d+)?\.md$")
        self.assertEqual(os.path.dirname(os.path.abspath(path)), os.path.join(os.path.abspath(self.root), ".gds", "progress"))   # new files go under .gds/
        with open(path, encoding="utf-8") as f:
            md = f.read()
        for needle in ("## In breve", "## Fatto", "✓ **TASK-001**", "(7 min)", "## In corso", "◐ **TASK-002**",
                       "## Bloccati", "⚠ **TASK-020**", "aspetta il file del proprietario", "## Prossimi pronti", "## Cosa serve da te"):
            self.assertIn(needle, md)
        with open(os.path.join(self.root, ".gds", "tasks-summary.json"), encoding="utf-8") as f:
            self.assertIn("last", json.load(f))
        code, out2, _ = run(self.root, "summary")                       # second one: new file, nothing new done
        path2 = out2.strip().splitlines()[-1]
        self.assertNotEqual(path, path2)
        with open(path2, encoding="utf-8") as f:
            self.assertIn("niente di chiuso in questa sessione", f.read())

    def test_summary_clean_says_nothing_needed(self):
        run(self.root, "start", "001")
        md = tasks.summary_text(self.root, "", tasks.dt.datetime(2026, 11, 7, 10, 30))
        self.assertIn("# Sessione del 2026-11-07 10:30", md)
        self.assertIn("Niente: il lavoro continua da solo.", md)
        self.hand_edit()
        self.assertIn("Stato cambiato a mano su **TASK-002**", tasks.summary_text(self.root, "", tasks.dt.datetime(2026, 11, 7, 10, 31)))


if __name__ == "__main__":
    unittest.main()
