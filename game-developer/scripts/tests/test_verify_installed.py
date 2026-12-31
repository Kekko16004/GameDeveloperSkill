#!/usr/bin/env python3
"""verify_installed_skills.py (root of the repository): folders come from the command line, a changed file is found.
  python scripts/tests/test_verify_installed.py"""
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
SCRIPT = os.path.join(ROOT, "verify_installed_skills.py")
try:
    import yaml  # noqa: F401
except ImportError:
    raise unittest.SkipTest("PyYAML is needed for verify_installed_skills.py")
if not os.path.isfile(SCRIPT):
    raise unittest.SkipTest("only in the repository")
HEAD = "---\nname: game-launch-strategist\ndescription: test data, long enough to be accepted\n---\n"


class Verify(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = temp.name
        for side in ("from", "to"):
            self.write(side, "SKILL.md", HEAD)
            self.write(side, "notes.txt", "one")

    def write(self, side, name, text):
        folder = os.path.join(self.dir, side, "GameLaunchAnalyzer")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(text)

    def run_(self):
        r = subprocess.run([sys.executable, "-B", SCRIPT, "--from", os.path.join(self.dir, "from"), "--to", os.path.join(self.dir, "to"), "--only", "GameLaunchAnalyzer"],
                           capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr

    def test_the_folders_are_the_ones_given(self):
        self.assertEqual(self.run_()[0], 0, self.run_()[1])

    def test_a_file_changed_without_changing_size_is_found(self):
        self.write("to", "notes.txt", "two")
        code, out = self.run_()
        self.assertEqual(code, 1, out)
        self.assertIn("Content differs for notes.txt", out)

    def test_no_path_of_a_person_in_the_repository(self):
        home = re.compile(r"[A-Za-z]:\\{1,2}Users\\{1,2}(?!(?:you|name|user|me|public)\b)[A-Za-z]|/(?:home|Users)/(?!(?:you|name|user|me|runner|USER)\b)[a-z]", re.I)
        tracked = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True)
        if tracked.returncode:
            raise unittest.SkipTest("not a git checkout")
        bad = []
        for name in filter(None, tracked.stdout.decode("utf-8").split("\0")):
            path = os.path.join(ROOT, name)
            if name.endswith((".md", ".py", ".mjs", ".js", ".json", ".sh", ".bat", ".ps1", ".yml", ".html", ".cs", ".lua")) and os.path.isfile(path) and os.path.abspath(path) != os.path.abspath(__file__):
                with open(path, encoding="utf-8", errors="replace") as f:
                    bad += [f"{name}:{i}: {m.group(0)}" for i, line in enumerate(f, 1) for m in home.finditer(line)]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
