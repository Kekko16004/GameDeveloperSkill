import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

S = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, S)
import brief  # noqa: E402
import context_budget as cb  # noqa: E402

GDD = "---\nstatus: locked\nengine: {engine}   # the owner's\n---\n# Game\n"
ROWS = """# GAME_TASKS

| ID | Fase | Descrizione | Spec / File | Evidenza | Dipende | Ed | Stato | Inizio | Durata | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| TASK-030 | BP | BP-house_a, 3x2 celle, porta S1 | `.gds/art/blueprints/house_a.json`, `Content/Levels/HouseA.nclevel` | build JSON + lint 0 + PNG | | sì | [ ] | | | agent:gd-level-designer lvl:Content/Levels/HouseA.nclevel |
| TASK-031 | KIT | catalogo del kit gratuito | `.gds/art/kit-catalog.json` | gate | | no | [ ] | | | phase:kit-fetch |
| TASK-032 | BOH | non si sa | `x` | y | | no | [ ] | | | |
| TASK-033 | SYS | correre | `Content/Scripts/run.lua` | test | | no | [ ] | | | needs:controls |
"""


class Brief(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.p = self.dir.name
        os.makedirs(os.path.join(self.p, ".gds"))
        self.write("GDD.md", GDD.format(engine="nucleon"))
        self.write(".gds/GAME_TASKS.md", ROWS)

    def tearDown(self):
        self.dir.cleanup()

    def write(self, rel, text):
        with open(os.path.join(self.p, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def run_it(self, *a, ok=True):
        r = subprocess.run([sys.executable, "-B", os.path.join(S, "brief.py"), "--project", self.p, *a], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return json.loads(r.stdout) if ok else r.stdout + r.stderr

    def text(self, tid):
        with open(os.path.join(self.p, ".gds", "briefs", tid + ".md"), encoding="utf-8") as f:
            return f.read()

    def test_the_brief_holds_the_job_and_only_this_engine(self):
        out = self.run_it("030", "TASK-031")
        self.assertEqual([(o["phase"], o["agent"]) for o in out], [("level-build", "gd-level-designer"), ("kit-fetch", "general-purpose")])
        self.assertLess(len(out[0]["prompt"]), 300)                                      # what the parent has to write
        t = self.text("TASK-030")
        for part in ("OWNS=.gds/art/blueprints/house_a.json; Content/Levels/HouseA.nclevel", "1. BP-house_a, 3x2 celle", "ENGINE=nucleon", "levels=Content",
                     "Proprietà dei file", "Test rosso", "# PHASE level-build", "ncli lint --play", "build JSON + lint 0 + PNG"):
            self.assertIn(part, t)
        for other in ("unity command", "GDS.LevelBuilder.BuildFromFile", "<!-- engine", "Skill `initialize-ai-navigation`"):
            self.assertNotIn(other, t)
        self.assertEqual(out[0]["tokens"], len(t) // 4)
        for link in set(re.findall(r"SKILL/([\w./-]+\.md)", t)):                          # every guide it names is really there
            self.assertTrue(os.path.exists(os.path.join(S, "..", link)) or link.startswith("docs/"), link)

    def test_unity_gets_its_own_lines(self):
        self.run_it("030", "--engine", "unity")
        t = self.text("TASK-030")
        self.assertIn("unity command gds_build", t)
        self.assertNotIn("--lock-level <sottolivello>", t)

    def test_again_after_a_red_gate_or_a_crash(self):
        self.run_it("030", "--red", "lint: floating prop_barrel_3", "--resume", "--do", "alza il barile")
        t = self.text("TASK-030")
        self.assertIn("GATE ROSSO:** lint: floating prop_barrel_3", t)
        self.assertIn("RIPRENDI da PROGRESS", t)
        self.assertIn("2. alza il barile", t)

    def test_no_brief_without_a_phase_or_without_the_designer(self):
        self.assertIn("phase:<fase>", self.run_it("032", ok=False))
        subprocess.run([sys.executable, "-B", os.path.join(S, "direction.py"), "--project", self.p, "init"], check=True, capture_output=True)
        self.assertIn("aspetta il designer", self.run_it("033", ok=False))

    def test_a_job_without_a_row_and_the_role_inside(self):
        out = self.run_it("--phase", "review", "--id", "review-3", "--owns", ".gds/reviews/3.md", "--with-agent")
        self.assertEqual(out[0]["agent"], "gd-reviewer")
        t = self.text("review-3")
        self.assertIn("OWNS=.gds/reviews/3.md", t)
        self.assertIn("## Il tuo ruolo", t)
        self.assertNotIn("{{SKILL}}", t)

    def test_every_phase_and_engine_makes_a_brief(self):
        m = brief.manifest()
        for phase in m["phases"]:
            for engine in m["engine"]:
                for entry in cb.phase_entries(m, phase, engine):
                    self.assertTrue(cb.load(entry, engine), (phase, engine, entry))
        for short, phase in m["tracks"].items():
            self.assertIn(phase, m["phases"], short)


if __name__ == "__main__":
    unittest.main()
