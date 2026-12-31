#!/usr/bin/env python3
"""Tests of direction.py (guided interview, delegations, brief) and of the planner that obeys it:  python scripts/tests/test_direction.py
Every answer in here is test data: no designer said any of it."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import direction as dr  # noqa: E402
import tasks  # noqa: E402

ROWS = """# GAME_TASKS

## Stato Globale
- **Totale:** 0 · **Fatti:** 0 (0%) · **In corso:** 0 · **Bloccati:** 0
- **Tempo totale:** 0 min

| ID | Fase | Descrizione | Spec / File | Evidenza | Dipende | Ed | Stato | Inizio | Durata | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| TASK-001 | RESEARCH | Giochi affini | `x` | | | no | [ ] | | | pre:brief |
| TASK-002 | OWNER | Scelta del salto | `x` | | | no | [ ] | | | owner:ask needs:controls |
| TASK-003 | SYS | Salto | `x` | | 002 | no | [ ] | | | needs:controls |
| TASK-004 | HERO | Pelo della protagonista | `x` | | | no | [ ] | | | needs:characters.fur |
| TASK-005 | KIT | Tetti | `x` | | | no | [ ] | | | |
"""


def run(project, script, *args):
    r = subprocess.run([sys.executable, os.path.join(HERE, "..", script), "--project", project, *args], capture_output=True, text=True,
                       encoding="utf-8")
    return r.returncode, r.stdout, r.stderr


class Project(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, ".gds"))
        with open(os.path.join(self.root, ".gds", "GAME_TASKS.md"), "w", encoding="utf-8") as f:
            f.write(ROWS)

    def direct(self, *args, code=0):
        got, out, err = run(self.root, "direction.py", *args)
        self.assertEqual(got, code, out + err)
        return json.loads(out) if out.startswith("{") else out

    def ready(self):
        return [t["id"] for t in json.loads(run(self.root, "tasks.py", "ready", "--json")[1])]

    def page(self):
        with open(os.path.join(self.root, "GDD.md"), "w", encoding="utf-8") as f:
            f.write("status: locked\n\n## The game in one page\n- una martora sui tetti\n")

    def settle_all(self, skip=()):
        """A complete interview with simulated answers, and the page they will be shown."""
        self.page()
        state = dr.load(self.root)
        for t in dr.missing(state):
            if t not in skip:
                dr.answer(state, dr.ask(state, [t], f"{t}?")["id"], f"prova {t}", "test", simulated=True)
        dr.save(self.root, state)

    def approve(self):
        self.direct("brief", "propose")
        return self.direct("brief", "approve", "--quote", "va bene così", "--source", "test", "--simulated")


class Words(unittest.TestCase):
    def test_what_is_and_is_not_a_delegation(self):
        for text, want in {
            "Fai tu.": "yes", "Fai tu per il pelo. Sul salto voglio decidere io.": "yes", "fai tu per tutto il gioco": "yes",
            "Scegli tu il resto": "yes", "Fai tu, ma non toccare il salto": "yes", "You decide the fur": "yes",
            "Non fare tutto tu": "negated", "non voglio che decida tu": "negated", "Don't decide for me": "negated",
            "Se scrivo «fai tu» cosa succede?": "quoted", 'esempio: "fai tu per tutto"': "quoted",
            "Voglio una piccola esploratrice dal pelo soffice": "absent", "": "absent"}.items():
            self.assertEqual(dr.reads_as_delegation(text), want, text)


class Interview(Project):
    def test_what_was_said_in_general_stays_to_be_deepened(self):
        """The first message of a real interview: the places were closed by three words, and nobody would have asked which rooftops."""
        self.direct("init")
        got = self.direct("said", "--topics", "places", "--text", "giocabile sui tetti", "--source", "primo messaggio", "--simulated")
        self.assertEqual(got["deepen"], ["places.where", "places.time", "places.paths"])
        self.assertIn("da approfondire: places.where", self.direct("status"))
        for topic, text in (("look", "deve essere bello"), ("controls", "agile")):
            self.direct("said", "--topics", topic, "--text", text, "--source", "primo messaggio", "--simulated")
        self.assertEqual({t.split(".")[0] for t in self.direct("status", "--json")["deepen"]}, {"places", "look", "controls"})
        q = self.direct("ask", "--topics", "places.where,places.time", "--question", "Quali tetti, e a che ora?")["id"]             # a part needs no --deeper
        self.assertIn("places", self.direct("status", "--json")["missing"])
        self.direct("answer", q, "--text", "Genova vecchia, dopo la pioggia, all'imbrunire", "--source", "test", "--simulated")
        self.assertEqual([t for t in self.direct("status", "--json")["deepen"] if t.startswith("places")], ["places.paths"])
        q = self.direct("ask", "--topics", "look", "--question", "Come deve apparire?", "--deeper", "«bello» non dice come")["id"]
        self.direct("answer", q, "--text", "maiolica, luce bassa, pietra bagnata", "--source", "test", "--simulated")
        self.assertFalse([t for t in self.direct("status", "--json")["deepen"] if t.startswith("look")])                             # asked and answered
        self.direct("delegate", "--scope", "controls", "--quote", "per i comandi fai tu")
        self.assertFalse([t for t in self.direct("status", "--json")["deepen"] if t.startswith("controls")])                         # ours to decide now

    def test_a_topic_said_by_parts_stays_open_until_the_last_one(self):
        self.direct("init")
        for part, text in (("where", "sui tetti di Genova"), ("time", "di sera"), ("paths", "cornicioni e panni stesi")):
            self.assertIn("places", self.direct("status", "--json")["missing"])
            self.direct("said", "--topics", f"places.{part}", "--text", text, "--source", "test", "--simulated")
        self.assertNotIn("places", self.direct("status", "--json")["missing"])

    KEEPS = ("reserve", "--topics", "controls.jump,controls.landing", "--quote", "il salto e l'atterraggio li voglio provare io", "--simulated")

    def test_what_they_kept_survives_every_wider_delegation(self):
        """The two sentences of a real interview, in both orders: the jump had passed to the skill without a word."""
        rest = "per tutto il resto fai tu"
        for scope in ("all", "controls"):
            gives = ("delegate", "--scope", scope, "--quote", rest, "--interpreted", "il resto dei comandi", "--simulated")
            for order in ((self.KEEPS, gives), (gives, self.KEEPS), (self.KEEPS, ("delegate", "--scope", "all", "--quote", rest, "--simulated"), gives)):
                self.root = tempfile.mkdtemp()
                self.direct("init")
                for command in order:
                    got = self.direct(*command)
                self.assertEqual(got["mode"], "partial", order)
                state = dr.load(self.root)
                self.assertEqual(state["reserved"], ["controls.jump", "controls.landing"], order)
                self.direct("decide", "--topics", "controls.jump", "--text", "automatico", "--why", "comodo", code=2)
                self.direct("decide", "--topics", "controls.tail", "--text", "tasto dedicato", "--why", "la coda è la regola del gioco")
                self.assertIn("controls.jump (deve ancora decidere)", self.direct("status"))

    def test_only_naming_the_part_gives_it_away(self):
        self.direct("init")
        self.direct(*self.KEEPS)
        got = self.direct("delegate", "--scope", "controls", "--quote", "per i comandi fai tu", "--simulated")
        self.assertEqual(got["stillTheirs"], ["controls.jump", "controls.landing"])
        self.direct("delegate", "--scope", "controls.landing", "--quote", "per l'atterraggio fai tu", "--simulated")
        self.assertEqual(dr.load(self.root)["reserved"], ["controls.jump"])
        self.direct("decide", "--topics", "controls.landing", "--text", "rullata", "--why", "tiene il ritmo")
        self.direct("reserve", "--topics", "controls", "--quote", "no, i comandi li decido tutti io", "--simulated")               # taken back whole
        self.direct("decide", "--topics", "controls.landing", "--text", "rullata", "--why", "tiene il ritmo", code=2)
        self.assertEqual(self.direct("status", "--json")["mode"], "guided")

    def test_a_trial_keeps_the_words_it_tries(self):
        self.direct("init")
        self.direct("said", "--topics", "controls.jump", "--text", "tieni premuto, conta il tempismo", "--source", "test", "--simulated")
        self.direct("trial", "--topics", "controls.jump", "--experiment", "momento stretto e largo", "--criterion", "cinque salti di fila", "--simulated")
        shown = self.direct("show")
        for words in ("tieni premuto, conta il tempismo", "momento stretto e largo", "cinque salti di fila", "[da provare]"):
            self.assertIn(words, shown)

    def test_a_correction_names_what_was_chosen_because_of_it(self):
        self.direct("init")
        self.direct("said", "--topics", "places", "--text", "tetti di Genova", "--source", "test", "--simulated")
        self.direct("delegate", "--scope", "sound", "--quote", "per il suono fai tu", "--simulated")
        self.direct("decide", "--topics", "sound.rain", "--text", "pioggia sull'ardesia", "--why", "i tetti sono di ardesia", "--touches", "places")
        self.direct("decide", "--topics", "sound.music", "--text", "niente musica", "--why", "si sente la città")
        self.assertEqual(self.direct("reopen", "--topics", "places", "--why", "vuole il deserto")["lookAgain"], ["sound.rain"])

    def test_a_trial_never_leaves_false_words_of_the_designer(self):
        """Every command that writes what the designer wants takes --simulated, and whoever reads the project sees it."""
        self.direct("init")
        self.assertNotIn("simulati", self.direct("status"))
        self.direct("delegate", "--scope", "characters.fur", "--quote", "fai tu per il pelo", "--simulated")
        self.assertTrue(dr.load(self.root)["delegations"][0]["simulated"])
        self.assertIn("dati simulati", self.direct("status"))
        self.direct("exclude", "--topics", "story", "--source", "test", "--simulated")
        self.assertTrue(dr.load(self.root)["topics"]["story"]["simulated"])
        for args in (("reserve", "--topics", "controls", "--quote", "sul salto decido io"), ("revoke", "--scope", "characters.fur"),
                     ("trial", "--topics", "camera", "--experiment", "due distanze", "--criterion", "si vede dove si atterra")):
            other = tempfile.mkdtemp()
            for command in (("init",), ("delegate", "--scope", "characters.fur", "--quote", "fai tu per il pelo"), (*args, "--simulated")):
                self.assertEqual(run(other, "direction.py", *command)[0], 0, command)
            self.assertIn("dati simulati", run(other, "direction.py", "status")[1], args)
        self.assertTrue(dr.simulated(dr.load(self.root)))

    def test_what_is_not_a_choice(self):
        for text in ("non lo so, boh", "Non saprei dire", "non so se di giorno o di notte", "Non so ancora quale", "mah, è uguale", "come vuoi", "Non ci ho mai pensato",
                     "I don't know", "tu che mi consigli?", "non ho preferenze", "che ne so", "decidi più tardi", "decidiamo dopo", "ci devo pensare", "ci penso",
                     "vediamo", "dipende", "boh, vediamo", "it depends"):
            self.assertTrue(dr.says_nothing(text), text)
        for text in ("no", "ok", "3", "\U0001F44D", "Non lo so, qualcosa di triste", "Uguale a Limbo", "non so come si chiama, ma voglio quello stile di Limbo", "Non mi interessa",
                     "di giorno, magari al tramonto", "come Limbo", "decidiamo dopo il salto", "dipende dalla luce", "ci penso io", "il salto lo decido io", "di giorno, poi vediamo",
                      "è lo stesso tetto della prima scena", "ancora più lento"):
            self.assertFalse(dr.says_nothing(text), text)

    def test_a_new_project_is_guided_and_holds_production(self):
        self.assertEqual(self.direct("init")["mode"], "guided")
        self.assertEqual(self.ready(), ["TASK-001", "TASK-002"])          # research and the question itself, nothing else
        code, _, err = run(self.root, "tasks.py", "start", "005")
        self.assertEqual(code, 2)
        self.assertIn("brief non ancora approvato", err)
        with open(os.path.join(self.root, ".gds", "GAME_TASKS.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), ROWS)                               # refused = nothing written

    def test_asking_is_not_an_answer(self):
        self.direct("init")
        self.direct("ask", "--topics", "controls", "--question", "Precisione o fluidità?")
        self.assertIn("controls", self.direct("status", "--json")["missing"])
        self.assertEqual(run(self.root, "tasks.py", "done", "002")[0], 2)

    def test_not_knowing_is_not_an_answer(self):
        self.direct("init")
        q = self.direct("ask", "--topics", "controls", "--question", "Presa automatica o salto preciso?")["id"]
        out = self.direct("answer", q, "--text", "non lo so, boh", "--source", "test", "--simulated", code=2)
        self.assertIn("Proponi", out["reason"])                             # the way on is advice, not silence
        self.direct("said", "--topics", "camera", "--text", "non saprei", "--source", "test", "--simulated", code=2)
        self.assertEqual(self.direct("gate", "--topics", "controls", "--before-brief", code=2)["topics"], ["controls"])
        self.direct("answer", q, "--text", "non lo so, forse la presa automatica", "--source", "test", "--simulated")
        self.direct("gate", "--topics", "controls", "--before-brief")

    def test_first_turn_cannot_close_the_brief(self):
        self.direct("init")
        q = self.direct("ask", "--topics", "emotion", "--question", "Cosa vuoi premiare?")["id"]
        self.direct("answer", q, "--text", "ritmo", "--source", "test", "--simulated")
        out = self.direct("brief", "propose", code=2)
        self.assertIn("mancano", out["reason"])

    def test_whole_path_to_production(self):
        self.direct("init")
        self.settle_all()
        self.direct("brief", "propose")
        self.direct("brief", "approve", code=2)                             # silence is not an approval
        got = self.approve()
        self.assertEqual((got["status"], got["by"], got["simulated"]), ("approved", "designer", True))
        self.assertEqual(self.ready(), ["TASK-001", "TASK-002", "TASK-004", "TASK-005"])
        self.assertEqual(run(self.root, "tasks.py", "done", "002")[0], 0)
        self.assertIn("TASK-003", self.ready())

    def test_a_changed_answer_reopens_only_what_depends_on_it(self):
        self.direct("init")
        self.settle_all()
        self.approve()
        run(self.root, "tasks.py", "done", "002")
        self.direct("reopen", "--topics", "controls", "--why", "vuole la presa automatica")
        self.assertNotIn("TASK-003", self.ready())
        self.assertIn("TASK-005", self.ready())                             # the rest goes on
        self.assertEqual(run(self.root, "tasks.py", "start", "003")[0], 2)
        q = self.direct("ask", "--topics", "controls", "--question", "Presa automatica o salto preciso?")["id"]
        self.direct("answer", q, "--text", "presa automatica", "--source", "test", "--simulated")
        self.assertIn("TASK-003", self.ready())
        state = dr.load(self.root)
        self.assertEqual(state["brief"]["changed"], ["controls"])
        self.assertEqual(state["topics"]["controls"]["history"][0]["text"], "prova controls")

    def test_a_trial_needs_its_answer_before_dependent_work(self):
        self.direct("init")
        self.settle_all(skip=("controls",))
        self.direct("trial", "--topics", "controls", "--experiment", "due salti, 60 s", "--criterion", "meno di 3 cadute a tratto")
        self.approve()
        run(self.root, "tasks.py", "start", "002")
        self.assertEqual(run(self.root, "tasks.py", "done", "002")[0], 2)
        self.assertNotIn("TASK-003", self.ready())

    def test_partial_answer_leaves_the_rest_open(self):
        self.direct("init")
        q = self.direct("ask", "--topics", "failure,pacing", "--question", "Dopo un errore cosa si perde, e quanto si aspetta?")["id"]
        out = self.direct("answer", q, "--text", "solo tempo", "--source", "test", "--topics", "failure", "--simulated")
        self.assertEqual((out["settled"], out["stillOpen"]), (["failure"], ["pacing"]))


class Delegation(Project):
    def test_partial_delegation_covers_only_its_scope(self):
        self.direct("init")
        out = self.direct("delegate", "--scope", "characters.fur", "--quote", "Fai tu per il pelo")
        self.assertEqual(out["mode"], "partial")
        self.direct("decide", "--topics", "characters.fur", "--text", "sottopelo chiaro", "--why", "stacca in controluce")
        self.assertIn("non delegata", self.direct("decide", "--topics", "controls", "--text", "x", "--why", "y", code=2)["reason"])
        self.assertIn("characters", self.direct("status", "--json")["missing"])     # the fur is not the whole character
        linked = self.direct("decide", "--topics", "characters.fur", "--text", "pelo lungo", "--why", "volume", "--touches", "animation", code=2)
        self.assertIn("animation", linked["reason"])

    def test_no_delegation_from_a_negation_a_quote_or_silence(self):
        self.direct("init")
        for words in ("Non fare tutto tu", "Se scrivo «fai tu» cosa succede?", "Voglio un gioco sui tetti", ""):
            self.direct("delegate", "--scope", "all", "--quote", words, code=2)
        self.assertEqual(self.direct("status", "--json")["mode"], "guided")

    def test_full_delegation_still_writes_the_whole_brief(self):
        self.direct("init")
        self.assertEqual(self.direct("delegate", "--scope", "all", "--quote", "Fai tu.")["mode"], "full")
        self.assertEqual(self.ready(), ["TASK-001", "TASK-002"])
        self.direct("brief", "propose", code=2)
        self.direct("ask", "--topics", "look", "--question", "Che luce?", code=2)       # no routine questions
        self.direct("decide", "--topics", ",".join(dr.TOPICS["game"]), "--text", "scelta", "--why", "motivo")
        self.page()
        self.direct("brief", "propose")
        self.assertEqual(self.direct("brief", "approve")["by"], "delegation")
        self.assertIn("TASK-005", self.ready())

    def test_the_designer_takes_one_part_back(self):
        self.direct("init")
        self.direct("delegate", "--scope", "all", "--quote", "Fai tu")
        self.assertEqual(self.direct("revoke", "--scope", "controls")["mode"], "partial")
        self.direct("decide", "--topics", "controls", "--text", "x", "--why", "y", code=2)
        self.direct("decide", "--topics", "look", "--text", "x", "--why", "y")

    def test_another_project_is_guided_again(self):
        self.direct("init")
        self.direct("delegate", "--scope", "all", "--quote", "Fai tu")
        other = tempfile.mkdtemp()
        run(other, "direction.py", "init")
        self.assertEqual(dr.mode(dr.load(other)), "guided")


class Compatibility(Project):
    def test_old_project_keeps_working_and_a_draft_does_not(self):
        self.assertIn("TASK-005", self.ready())                             # no direction.json, no GDD: as before
        with open(os.path.join(self.root, "GDD.md"), "w", encoding="utf-8") as f:
            f.write("# G\n\n- status: draft\n")
        self.assertEqual(self.ready(), ["TASK-001", "TASK-002"])
        with open(os.path.join(self.root, "GDD.md"), "w", encoding="utf-8") as f:
            f.write("# G\n\n- status: locked\n")
        self.assertIn("TASK-005", self.ready())

    def test_a_damaged_file_never_means_go(self):
        with open(os.path.join(self.root, ".gds", "direction.json"), "w") as f:
            f.write("{")
        self.assertEqual([t for t in self.ready() if t != "TASK-002"], [])
        self.assertEqual(run(self.root, "tasks.py", "start", "005")[0], 2)

    def test_a_technical_fix_is_not_interviewed(self):
        self.direct("init", "--kind", "fix")
        self.assertIn("TASK-005", self.ready())

    def test_guard_works_when_the_registry_is_in_gds(self):
        """Regression GD-01: the stamp went to .gds/.gds/ and a hand edit was never seen."""
        self.assertEqual(run(self.root, "tasks.py", "start", "001")[0], 0)
        self.assertTrue(os.path.isfile(os.path.join(self.root, ".gds", "tasks-stamp.json")))
        self.assertFalse(os.path.exists(os.path.join(self.root, ".gds", ".gds")))
        p = os.path.join(self.root, ".gds", "GAME_TASKS.md")
        with open(p, encoding="utf-8") as f:
            text = f.read()
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.replace("| no | [ ] | | | owner:ask", "| no | [x] | | | owner:ask"))
        self.assertEqual(run(self.root, "tasks.py", "verify")[0], 2)

    def test_misplaced_guard_files_are_brought_back(self):
        lost = os.path.join(self.root, ".gds", ".gds")
        os.makedirs(lost)
        reg = tasks.Registry(os.path.join(self.root, ".gds", "GAME_TASKS.md"))
        rows = dict(tasks.statuses(reg), **{"TASK-005": "[/]"})
        with open(os.path.join(lost, "tasks-stamp.json"), "w", encoding="utf-8") as f:
            json.dump({"sha": "", "rows": rows}, f)
        self.assertEqual(run(self.root, "tasks.py", "verify")[0], 2)
        self.assertFalse(os.path.exists(lost))


if __name__ == "__main__":
    unittest.main()
