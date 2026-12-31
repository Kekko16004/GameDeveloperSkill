import os
import subprocess
import sys
import unittest
from pathlib import Path

S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def run(*a):
    return subprocess.run([sys.executable] + [os.path.join(S, a[0])] + list(a[1:]), capture_output=True, text=True, encoding="utf-8")


class Structure(unittest.TestCase):
    def test_every_rule_still_exists(self):
        p = run("rules_check.py")
        self.assertEqual(p.returncode, 0, p.stdout)

    def test_every_file_a_phase_reads_exists(self):
        p = run("context_budget.py", "--check")
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_the_text_points_only_at_things_that_exist(self):
        p = run("check_refs.py")
        self.assertEqual(p.returncode, 0, p.stdout)

    def test_a_worker_never_loads_more_than_agreed(self):
        """Before the briefs a Nucleon worker was told to read 12,400 tokens on average, guides and role together. This is the ceiling now."""
        import json
        d = json.loads(run("context_budget.py", "--engine", "nucleon", "--engine", "unity", "--engine", "web", "--json").stdout)
        self.assertLess(d["parent"], 8200)
        for engine, top, mean in (("nucleon", 9000, 4600), ("unity", 11000, 5200), ("web", 9500, 5600)):
            rows = {ph: row[engine] for ph, row in d["phases"].items()}
            for ph, n in rows.items():
                self.assertLess(n, top, (engine, ph))
            self.assertLess(sum(rows.values()) / len(rows), mean, engine)

    def test_the_copy_in_the_root_starts_like_the_skill(self):
        """Hosts that look in the root read that header alone: a change in one must reach the other."""
        top = [Path(S, *up, "SKILL.md").read_text(encoding="utf-8").split("---")[1] for up in (("..",), ("..", ".."))]
        self.assertEqual(*top)

    def test_the_activation_cases_ask_and_score(self):
        import json
        import tempfile
        asked = run("activation_check.py").stdout
        rows = json.loads(Path(S, "data", "activation.json").read_text(encoding="utf-8"))["cases"]
        self.assertGreaterEqual(min(sum(r["want"] == w for r in rows) for w in ("game-developer", "none")), 12)
        want = {r["ask"]: r["want"] for r in rows}
        answers = {n: want[a] for n, a in (line.split(". ", 1) for line in asked.splitlines() if line.split(". ", 1)[0].isdigit())}
        with tempfile.TemporaryDirectory() as d:
            f = Path(d, "a.json")
            f.write_text(json.dumps(answers))
            self.assertEqual(run("activation_check.py", "--score", str(f)).returncode, 0)
            f.write_text(json.dumps(dict(answers, **{"1": "somebody-else"})))
            p = run("activation_check.py", "--score", str(f))
            self.assertEqual((p.returncode, len(json.loads(p.stdout)["wrong"])), (1, 1))


if __name__ == "__main__":
    unittest.main()
