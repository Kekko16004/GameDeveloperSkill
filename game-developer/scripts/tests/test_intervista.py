#!/usr/bin/env python3
"""I difetti trovati nelle prove dell'intervista, uno per test (il nome porta il numero di difetti.md).
Nella skill va in scripts/tests/test_intervista.py; da fuori: GDS_SCRIPTS=/percorso/scripts python test_intervista.py
Ogni risposta qui dentro è un dato di prova: nessun designer l'ha detta."""
import json, os, re, subprocess, sys, tempfile, unittest

S = os.environ.get("GDS_SCRIPTS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, S)
import direction as dr  # noqa: E402

ROWS = """| ID | Fase | Descrizione | Spec / File | Evidenza | Dipende | Ed | Stato | Inizio | Durata | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| TASK-001 | SYS | Salto | `x` | | | no | [ ] | | | needs:controls |
| TASK-002 | HERO | Muso | `x` | | | no | [ ] | | | needs:characters.face |
| TASK-003 | REVIEW | Foto | `x` | | 002 | no | [ ] | | | |
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.p = tempfile.mkdtemp()
        self.d("init")

    def run_(self, script, *a):
        r = subprocess.run([sys.executable, "-B", os.path.join(S, script), "--project", self.p, *a], capture_output=True, text=True, encoding="utf-8")
        self.assertNotIn("Traceback", r.stderr)
        return r

    def d(self, *a, ok=True):
        r = self.run_("direction.py", *a)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return json.loads(r.stdout) if r.stdout.startswith("{") else r.stdout

    def answered(self, topic, text, qtext="?"):
        q = self.d("ask", "--topics", topic, "--question", qtext)["id"]
        return self.d("answer", q, "--text", text, "--source", "prova", "--simulated")

    def page(self, text="una martora sui tetti"):
        self.write("GDD.md", f"status: locked\n\n## The game in one page\n- {text}\n\n## Controls\n- tasto\n")

    def complete(self, approve=True, page=True):
        state = dr.load(self.p)
        for t in dr.missing(state):
            dr.answer(state, dr.ask(state, [t], "?")["id"], f"prova {t}", "prova", simulated=True)
        dr.save(self.p, state)
        if page:
            self.page()
        self.d("brief", "propose")
        if approve:
            self.d("brief", "approve", "--quote", "va bene", "--source", "prova", "--simulated")

    def rows(self):
        os.makedirs(os.path.join(self.p, ".gds"), exist_ok=True)
        with open(os.path.join(self.p, ".gds", "GAME_TASKS.md"), "w", encoding="utf-8") as f:
            f.write(ROWS)

    def ready(self):
        return [t["id"] for t in json.loads(self.run_("tasks.py", "ready", "--json").stdout)]

    def write(self, name, body):
        with open(os.path.join(self.p, name), "w", encoding="utf-8") as f:
            f.write(body if isinstance(body, str) else json.dumps(body, ensure_ascii=False))
        return os.path.join(self.p, name)

    def read(self, name):
        with open(os.path.join(self.p, name), encoding="utf-8") as f:
            return json.load(f)

    def topic(self, t):
        return dr.load(self.p)["topics"].get(t, {})


class Intervista(Base):
    def test_09_the_first_command_of_the_skill_exists(self):
        r = subprocess.run([sys.executable, "-B", os.path.join(S, "gds_paths.py"), "resolve", self.p], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["kind"], "ours")

    def test_09_every_command_written_in_the_guides_exists(self):
        """Every `script.py subcommand` of SKILL.md, command/ and references/ is known to that script."""
        root, bad = os.path.join(S, ".."), []
        known = {}
        for folder in ("", "command", "references", "references/phases"):
            for n in sorted(os.listdir(os.path.join(root, folder))):
                if not n.endswith(".md"):
                    continue
                with open(os.path.join(root, folder, n), encoding="utf-8") as f:
                    text = f.read()
                for script, sub in re.findall(r"(gds_paths|asset_contract|direction)\.py(?:\"| )(?:--project \S+ )?([a-z][a-z-]+)\b(?= |`)", text):
                    if script not in known:
                        known[script] = subprocess.run([sys.executable, "-B", os.path.join(S, script + ".py"), "--help"], capture_output=True, text=True).stdout
                    if not re.search(r"[{,]%s[,}]" % re.escape(sub), known[script]):
                        bad.append(f"{folder}/{n}: {script}.py {sub}")
        self.assertEqual(bad, [])

    def test_03_what_the_designer_says_unasked_is_recorded_as_theirs(self):
        self.d("said", "--topics", "places,look", "--text", "tetti dopo la pioggia, finestre calde", "--source", "primo messaggio")
        s = dr.load(self.p)
        self.assertEqual((s["questions"], s["topics"]["places"]["status"]), ([], "confirmed"))
        self.d("delegate", "--scope", "all", "--quote", "Fai tu")
        self.d("said", "--topics", "characters.fur", "--text", "soffice", "--source", "primo messaggio")       # also inside a delegation
        self.assertEqual(self.topic("characters.fur")["status"], "confirmed")

    def test_01_a_question_left_to_the_skill_is_no_longer_open(self):
        self.d("ask", "--topics", "characters.fur", "--question", "Che pelo?")
        self.d("ask", "--topics", "camera,controls.jump", "--question", "Camera e salto?")
        self.d("delegate", "--scope", "characters.fur,camera", "--quote", "Fai tu per il pelo e la camera")
        self.assertEqual([q["topics"] for q in self.d("status", "--json")["open"]], [["controls.jump"]])

    def test_01_a_full_delegation_in_the_middle_can_reach_the_brief(self):
        self.d("ask", "--topics", "emotion", "--question", "Che cosa vuoi sentire?")
        self.d("delegate", "--scope", "all", "--quote", "Fai tu")
        self.d("decide", "--topics", ",".join(dr.TOPICS["game"]), "--text", "scelta", "--why", "motivo")
        self.d("brief", "propose")

    def test_02_the_rest_does_not_include_what_they_kept(self):
        self.d("delegate", "--scope", "characters.fur", "--quote", "Fai tu per il pelo. Sul salto voglio decidere io.")
        self.d("reserve", "--topics", "controls", "--quote", "Sul salto voglio decidere io")
        self.d("delegate", "--scope", "all", "--quote", "Per il resto fai tu")
        self.d("decide", "--topics", "controls", "--text", "presa automatica", "--why", "comoda", ok=False)
        self.d("ask", "--topics", "controls", "--question", "Chi misura il salto?")
        self.assertIn("controls", self.d("status"))

    def test_02_a_delegation_never_rewrites_an_answer(self):
        self.answered("controls", "lo misuro io")
        self.d("delegate", "--scope", "all", "--quote", "Per il resto fai tu")
        self.assertIn("lo misuro io", self.d("decide", "--topics", "controls", "--text", "presa automatica", "--why", "comoda", ok=False)["reason"])
        self.assertEqual(self.topic("controls")["text"], "lo misuro io")

    def test_06_taking_a_part_back_opens_it(self):
        self.rows()
        self.d("delegate", "--scope", "all", "--quote", "Fai tu")
        self.d("decide", "--topics", ",".join(dr.TOPICS["game"]), "--text", "scelta", "--why", "motivo")
        self.page()
        self.d("brief", "propose")
        self.d("brief", "approve")
        self.page("una volpe nella neve")                                   # left to the skill: the page is the skill's too
        self.assertIn("TASK-001", self.ready())
        self.d("revoke", "--scope", "controls")
        self.assertEqual(self.ready(), ["TASK-002"])

    def test_04_a_no_does_not_approve(self):
        self.complete(approve=False)
        for words in ("No, non mi convince", "Mi piace, però cambia la luce", "Sì, ma il salto più pesante", "Yes, but slower", "Aspetta"):
            self.d("brief", "approve", "--quote", words, "--source", "prova", ok=False)
        self.d("brief", "approve", "--quote", "Sì, andiamo", "--source", "prova", "--simulated")

    def test_05_a_local_change_is_confirmed_without_stopping_the_rest(self):
        self.rows()
        self.complete()
        self.d("reopen", "--topics", "characters.face", "--why", "il muso è plastico")
        self.assertEqual(self.ready(), ["TASK-001"])
        self.answered("characters.face", "muso opaco")
        self.d("brief", "propose", ok=False)                                # it would freeze every row
        self.d("brief", "confirm", "--quote", "sì, così", "--source", "prova", "--simulated")
        self.assertEqual((self.ready(), "changed" in dr.load(self.p)["brief"]), (["TASK-001", "TASK-002"], False))

    def test_05_an_answer_with_a_but_in_it_is_a_yes_to_that_answer(self):
        self.complete()
        self.d("reopen", "--topics", "controls", "--why", "il salto")
        self.answered("controls", "Lo misuro io, ma con un tocco solo")
        for words in ("Mi piace, ma con due tocchi", "No, lo misuro io, ma con un tocco solo", "Ok, però cambia la luce"):
            self.d("brief", "confirm", "--quote", words, "--source", "prova", ok=False)
        self.d("brief", "confirm", "--quote", "Sì: lo misuro io, ma con un tocco solo.", "--source", "prova", "--simulated")

    def test_07_a_job_without_a_row_waits_too(self):
        r = self.run_("brief.py", "--phase", "hero-asset", "--id", "muso")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("aspetta il designer", r.stderr)
        self.assertEqual(self.run_("brief.py", "--phase", "prototype", "--id", "a").returncode, 0)

    def test_15_a_half_answer_keeps_its_question(self):
        q = self.d("ask", "--topics", "failure,pacing", "--question", "Che cosa si perde, e ogni quanto si riprende fiato?")["id"]
        self.d("answer", q, "--text", "solo pochi secondi", "--source", "prova", "--topics", "failure")
        text = self.d("status")
        self.assertIn("ogni quanto si riprende fiato", text)
        self.assertIn("solo pochi secondi", text)

    def test_16_the_decisions_can_be_read_back(self):
        self.answered("camera", "vicina al muso")
        self.assertIn("vicina al muso", self.d("show"))

    def test_17_going_deeper_does_not_lose_the_first_words(self):
        self.answered("camera", "larga in corsa")
        q = self.d("ask", "--topics", "camera", "--question", "E alla fine?", "--deeper", "la scena finale")["id"]
        self.d("answer", q, "--text", "vicina, e comando io", "--source", "prova")
        self.assertIn("larga in corsa", self.d("show"))
        self.assertIn("vicina, e comando io", self.d("show"))

    def test_18_a_settled_choice_is_not_asked_again(self):
        self.answered("look", "luce fredda")
        self.assertIn("luce fredda", self.d("ask", "--topics", "look", "--question", "Che luce?", ok=False)["reason"])

    def test_14_a_delegation_is_not_an_answer(self):
        q = self.d("ask", "--topics", "look", "--question", "Che luce?")["id"]
        self.assertIn("delegate", self.d("answer", q, "--text", "Fai tu", "--source", "prova", ok=False)["reason"])

    def test_12_words_that_do_not_delegate(self):
        for t in ("Se scrivo 'fai tu' cosa succede?", "Se scrivo „fai tu“?", "> fai tu\nquesto era l'esempio", "Fai tu? No, preferisco decidere io", "Se decidi tu il salto mi arrabbio",
                  "Vedi se tu riesci a proporre qualcosa", "Voglio vedere che cosa scegli tu, poi decido io", "Non fare tutto tu"):
            self.assertNotEqual(dr.reads_as_delegation(t), "yes", t)
        for t in ("Non so, fai tu", "Non lo so fai tu", "Non ho preferenze fai tu", "Fai tu per il pelo. Sul salto voglio decidere io.", "Decidi pure tu", "Il pelo lo scegli tu"):
            self.assertEqual(dr.reads_as_delegation(t), "yes", t)

    def test_13_the_scope_is_the_one_they_said(self):
        for words in ("Fai tu per il pelo", "Fai tu solo il pelo", "Fai tu tutto tranne il salto"):
            self.d("delegate", "--scope", "all", "--quote", words, ok=False)
        for words in ("Fai tu.", "fai tu per tutto il gioco", "Per il resto fai tu", "Fai tu. Voglio una piccola esploratrice dal pelo soffice"):
            self.d("delegate", "--scope", "all", "--quote", words)

    def test_27_a_fix_does_not_pretend_to_start(self):
        self.assertIn("si fa e basta", self.d("init", "--kind", "fix", ok=False)["reason"])
        self.d("init")

    def test_23_a_character_has_its_own_topics(self):
        self.p = tempfile.mkdtemp()
        self.d("init", "--kind", "character", "--home", ".mm")
        for t in ("face", "personality", "fur", "costume"):
            self.d("ask", "--topics", t, "--question", "?")

    def test_23_a_shallow_protagonist_is_pointed_out(self):
        self.answered("characters", "una volpe")
        self.assertIn("characters.face", self.d("status"))

    def test_20_the_page_they_approve_is_the_page_they_saw(self):
        self.complete(approve=False, page=False)
        self.assertIn("warning", dr.load(self.p)["brief"])                  # nothing to look at yet
        self.assertIn("pagina che non c'è", self.d("brief", "approve", "--quote", "va bene", "--source", "prova", ok=False)["reason"])
        self.page()                                                         # written after the proposal: still nobody saw it
        self.d("brief", "approve", "--quote", "va bene", "--source", "prova", ok=False)
        self.d("brief", "change", "--quote", "scrivo la pagina")
        self.write("GDD.md", "status: draft\n\n## The game in one page\n- una martora\n")
        self.d("brief", "propose")
        self.write("GDD.md", "status: draft\n\n## The game in one page\n- un robot\n")
        self.d("brief", "approve", "--quote", "va bene", "--source", "prova", ok=False)

    def test_20_a_page_rewritten_after_the_yes_waits_for_a_new_yes(self):
        self.rows()
        self.complete()
        self.d("gate")
        self.page("una guerra spaziale")
        self.assertIn("non è più quella", self.d("gate", ok=False)["reason"])
        self.assertEqual(self.ready(), [])
        self.d("gate", "--before-brief")                                    # a comparison or a prototype goes on
        self.page()
        self.d("gate")                                                      # put back as it was
        self.page("una guerra spaziale")
        self.d("brief", "confirm", "--quote", "sì, anche così", "--source", "prova", "--simulated")
        self.d("gate")

    def test_20_a_page_updated_for_a_reopened_choice_stops_nothing(self):
        self.complete()
        self.d("reopen", "--topics", "camera", "--why", "la vuole più lontana")
        self.answered("camera", "più lontana")
        self.page("una martora vista da lontano")
        self.d("gate")
        self.d("brief", "confirm", "--quote", "sì, così", "--source", "prova", "--simulated")
        self.d("gate")
        self.page("altro")
        self.d("gate", ok=False)

    def test_20_a_project_approved_before_goes_on(self):
        self.complete()
        old = self.read(".gds/direction.json")
        del old["brief"]["seen"]
        self.write(".gds/direction.json", old)
        self.page("altro")
        self.d("gate")

    def test_26_the_technique_is_ours(self):
        self.d("decide", "--topics", "performance", "--text", "60 immagini al secondo", "--why", "il salto è misurato")
        self.d("reserve", "--topics", "performance", "--quote", "sulle prestazioni decido io")
        self.d("decide", "--topics", "performance", "--text", "30", "--why", "x", ok=False)

    def test_21_a_damaged_or_newer_file_says_what_to_do(self):
        f = ".gds/direction.json"
        good = self.read(f)
        for body, words in ((dict(good, schema="gds.direction/2"), "aggiorna la skill"), ({"schema": good["schema"]}, "rovinato"), (dict(good, kind="film"), "rovinato"),
                            (dict(good, topics={"look": "x"}), "rovinato"), ([], "rovinato")):
            self.write(f, body)
            for cmd in (("status",), ("brief", "propose"), ("gate",), ("init",)):
                self.assertIn(words, self.d(*cmd, ok=False)["reason"])
            self.assertEqual(self.read(f), body)    # never rewritten
        self.write(f, good)
        self.answered("look", "luce fredda")
        self.write(f, "{")
        self.assertIn(".bak", self.d("status", ok=False)["reason"])

    def test_22_the_contract_reads_only_its_version(self):
        self.write(".gds/direction.json", {"schema": "gds.direction/2", "topics": {"characters": {"status": "confirmed", "text": "x"}}})
        r = self.write("r.json", {"kind": "creature", "identity": "Giovane martora", "use": "Protagonista del gioco", "topics": ["characters.face"], "no_camera_reason": "prova"})
        self.assertNotEqual(self.run_("asset_contract.py", "request", "martora", "--from", r).returncode, 0)

    def test_08_what_must_stay_is_enforced_on_the_delivery(self):
        sys.path.insert(0, os.path.join(S, "tests"))
        from test_asset_contract import ASK, glb
        self.answered("characters", "una gatta con la sciarpa")
        ask = dict(ASK, topics=["characters"])
        self.write("cat.forma", "sorgente")
        for name, change in (("one", {}), ("colour", {"color": 0.7}), ("broken", {"color": 0.7, "lift": 0.3, "joints": 3})):
            glb(os.path.join(self.p, name + ".glb"), **change)
        send = lambda name: self.run_("asset_contract.py", "deliver", "cat", "--source", "cat.forma", "--glb", name + ".glb")
        self.assertEqual(self.run_("asset_contract.py", "request", "cat", "--from", self.write("r1.json", ask)).returncode, 0)
        self.assertEqual(send("one").returncode, 0)
        keep = [{"parts": ["*"], "aspects": ["shape", "topology", "skeleton", "weights"], "why": "silhouette e rig approvati"}]
        fix = dict(ask, defects=[{"id": "plastica", "where": "muso", "expected": "superficie viva"}], keep=keep)
        self.assertEqual(self.run_("asset_contract.py", "request", "cat", "--from", self.write("r2.json", fix)).returncode, 0)
        bad = send("broken")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("keep", bad.stdout)
        self.assertEqual(send("colour").returncode, 0)

    def test_34_a_reopened_row_names_the_ones_that_looked_at_it(self):
        self.rows()
        self.complete()
        self.run_("tasks.py", "done", "002")
        self.run_("tasks.py", "done", "003")
        self.assertIn("TASK-003", self.run_("tasks.py", "reopen", "002").stderr)

    def test_35_the_templates_start_clean_and_guarded(self):
        root = os.path.join(S, "..", "templates")
        with open(os.path.join(root, "DECISIONI.md"), encoding="utf-8") as f:
            self.assertNotRegex(f.read(), r"(?m)^\| D-\d+")                   # no decision of another game
        import tasks as tk
        reg = tk.Registry(os.path.join(root, "GAME_TASKS.md"))
        for tid, topic in (("TASK-010", "controls"), ("TASK-050", "look"), ("TASK-060", "controls"), ("TASK-070", "interface")):
            self.assertIn("needs:" + topic, reg.get(tid, "note"), tid)


if __name__ == "__main__":
    unittest.main()
