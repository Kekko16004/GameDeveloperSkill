#!/usr/bin/env python3
"""Offline tests of gds_paths.py (.gds/ working folder, old root folders, the content root and its layout):  python scripts/tests/test_gds_paths.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import direction as dr  # noqa: E402
import gds_paths as gp  # noqa: E402


def touch(*parts, text="x"):
    p = os.path.join(*parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


class WorkFolder(unittest.TestCase):
    def test_new_files_go_to_gds_old_ones_are_read(self):
        with tempfile.TemporaryDirectory() as d:
            old = touch(d, "docs", "gates", "01-old.md")
            self.assertEqual(gp.read_path(d, "docs/gates/01-old.md"), old)
            self.assertEqual(gp.read_path(d, "gates/01-old.md"), old)
            self.assertEqual(gp.write_path(d, "gates/02.md"), os.path.join(d, ".gds", "gates", "02.md"))
            new = touch(d, ".gds", "gates", "01-old.md", text="new")
            self.assertEqual(gp.read_path(d, "docs/gates/01-old.md"), new)          # .gds wins
            self.assertEqual([n for n, _ in gp.listing(d, "gates")], ["01-old.md"])
            touch(d, "GAME_TASKS.md")
            self.assertEqual(gp.read_path(d, "GAME_TASKS.md"), os.path.join(d, "GAME_TASKS.md"))
            self.assertEqual(gp.read_path(d, "GDD.md"), os.path.join(d, "GDD.md"))  # stays at the root

    def test_mapping(self):
        self.assertEqual(gp.new_rel("docs/lint/scene-lint.json"), "lint/scene-lint.json")
        self.assertEqual(gp.new_rel(".gds/screenshots/a.png"), "screenshots/a.png")
        self.assertEqual(gp.legacy_rel("design-review/runs.md"), "docs/design-review/runs.md")
        self.assertEqual(gp.legacy_rel("art/blueprints/a.json"), "art/blueprints/a.json")

    def test_migrate_is_a_dry_run_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            touch(d, "docs", "gates", "01.md", text="old")
            touch(d, "screenshots", "a.png")
            touch(d, ".gds", "gates", "01.md", text="newer")
            r = gp.migrate(d)
            self.assertEqual(r["moved"], 0)
            self.assertTrue(os.path.exists(os.path.join(d, "screenshots", "a.png")))
            self.assertEqual(r["conflicts"], [["docs/gates/01.md", ".gds/gates/01.md"]])
            r = gp.migrate(d, apply=True)
            self.assertEqual(r["moved"], 1)
            self.assertTrue(os.path.exists(os.path.join(d, ".gds", "screenshots", "a.png")))
            self.assertEqual(open(os.path.join(d, ".gds", "gates", "01.md"), encoding="utf-8").read(), "newer")
            self.assertTrue(os.path.exists(os.path.join(d, "docs", "gates", "01.md")))   # the conflict stays where it was

    def test_init_gitignore_keeps_gates(self):
        with tempfile.TemporaryDirectory() as d:
            gp.init(d)
            gp.init(d)
            text = open(os.path.join(d, ".gitignore"), encoding="utf-8").read()
            self.assertEqual(text.count(".gds/captures/\n"), 1)
            self.assertNotIn(".gds/gates", text)


class DirectionState(unittest.TestCase):
    """init gives a new game its direction state with no second command, and never changes who decides in a game that is under way."""
    def test_a_new_game_starts_guided_with_the_brief_open(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(gp.init(d)["direction"], "created")
            state = dr.load(d)
            self.assertEqual((dr.mode(state), state["kind"], state["brief"]["status"]), ("guided", "game", "draft"))
            self.assertFalse(dr.gate(d)["ok"])                                  # production waits for the designer

    def test_a_second_init_keeps_every_answer(self):
        with tempfile.TemporaryDirectory() as d:
            gp.init(d)
            state = dr.load(d)
            dr.delegate(state, ["sound"], "per il suono fai tu")
            dr.save(d, state)
            self.assertEqual(gp.init(d)["direction"], "kept")
            self.assertEqual(dr.mode(dr.load(d)), "partial")

    def test_a_damaged_state_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as d:
            p = touch(d, ".gds", "direction.json", text="{broken")
            self.assertEqual(gp.init(d)["direction"], "kept")
            self.assertEqual(open(p, encoding="utf-8").read(), "{broken")

    def test_a_game_under_way_is_left_as_it_was(self):
        for name, text in ((".gds/GAME_TASKS.md", "x"), ("GAME_TASKS.md", "x"), ("GDD.md", "status: locked\n")):
            with tempfile.TemporaryDirectory() as d:
                touch(d, *name.split("/"), text=text)
                self.assertEqual(gp.init(d)["direction"], "legacy")
                self.assertIsNone(dr.load(d))
                self.assertTrue(dr.gate(d)["ok"])


class DamagedAnswers(unittest.TestCase):
    """A file that cannot be read is not a file that is missing: nobody goes on with a guess and nobody writes over it."""
    CUT = '{"engine": "nucleon", "workflow": {"mode": "director"}, "folders": {"levels": "Mondo/Livelli"'

    def cli(self, *a):
        r = subprocess.run([sys.executable, "-B", gp.__file__, *a], capture_output=True, text=True, encoding="utf-8")
        self.assertNotIn("Traceback", r.stderr)
        return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])

    def test_every_command_stops_and_the_file_stays(self):
        for text in (self.CUT, "", "[]", "null", "{\x00"):
            with tempfile.TemporaryDirectory() as d:
                p = touch(d, ".gds", "project.json", text=text)
                touch(d, "x.ncproject")                                             # the engine is known without the file: it must still be said
                for a in (("resolve", d), ("workflow", d), ("workflow", d, "--mode", "director"), ("content", d), ("content", d, "--set", "project"),
                          ("backend", d, "--set", "nmodeller"), ("fun-gate", d, "salto", "--passed-by", "owner"), ("dir", d, "levels")):
                    code, out = self.cli(*a)
                    self.assertEqual((code, out["ok"]), (2, False), (a, out))
                    self.assertIn("project.json è rovinato", out["error"])
                self.assertEqual(open(p, encoding="utf-8").read(), text)

    def test_missing_is_still_a_question_and_a_bom_is_not_damage(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.cli("workflow", d)[1]["ask"], True)
            touch(d, ".gds", "project.json", text="\ufeff" + '{"engine": "nucleon", "workflow": {"mode": "director"}}')
            self.assertEqual(self.cli("workflow", d)[1]["mode"], "director")

    def test_the_last_good_answers_are_one_step_back(self):
        with tempfile.TemporaryDirectory() as d:
            gp.set_content(d, "project", "nucleon", folders={"levels": "Content/Mondo"})
            gp.set_workflow(d, mode="director")
            p = os.path.join(d, ".gds", "project.json")
            open(p, "w").write(self.CUT)
            self.assertIn("project.json.bak", self.cli("resolve", d)[1]["error"])
            os.replace(p + ".bak", p)
            self.assertEqual(gp.content_root(d)["layout"]["levels"], "Content/Mondo")

    def test_the_other_scripts_stop_with_the_same_sentence(self):
        with tempfile.TemporaryDirectory() as d:
            touch(d, ".gds", "project.json", text=self.CUT)
            touch(d, ".gds", "GAME_TASKS.md", text="| ID | Fase | Descrizione | Spec / File | Evidenza | Dipende | Ed | Stato | Inizio | Durata | Note |\n|---|---|---|---|---|---|---|---|---|---|---|\n| TASK-001 | SYS | x | `a.lua` | | | no | [ ] | | | phase:systems |\n")
            r = subprocess.run([sys.executable, "-B", os.path.join(os.path.dirname(gp.__file__), "brief.py"), "--project", d, "TASK-001"], capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("project.json è rovinato", r.stdout + r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    @unittest.skipUnless(shutil.which("node"), "node is not here")
    def test_the_interface_is_not_written_in_a_guessed_folder(self):
        with tempfile.TemporaryDirectory() as d:
            touch(d, ".gds", "project.json", text=self.CUT)
            a = [touch(d, "a.html", text="<div class='x'>ciao</div>"), touch(d, "a.css", text=".x{color:red}")]
            r = subprocess.run(["node", os.path.join(os.path.dirname(gp.__file__), "ui-transpiler.mjs"), *a], cwd=d, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, "Assets")))


class ContentRoot(unittest.TestCase):
    def test_a_new_project_is_never_offered_a_game_folder(self):
        with tempfile.TemporaryDirectory() as d:
            touch(d, "Game.ncproject")
            r = gp.content_root(d)
            self.assertEqual([o["mode"] for o in r["options"]], ["project"])
            self.assertEqual((r["root"], r["mode"], r["recorded"], r["ask"]), ("Content", "project", False, False))
            self.assertNotIn("Game", json.dumps(r["layout"]))

    def test_existing_folders_with_an_engine_fixed_one(self):
        """Nucleon and web fix the scripts folder: an existing Scripts folder used to stop the script with a TypeError."""
        with tempfile.TemporaryDirectory() as d:
            touch(d, "Game.ncproject")
            for f in ("Scripts", "Maps", "Mats"):
                os.makedirs(os.path.join(d, "Content", f))
            data = gp.set_content(d, "project")
            self.assertEqual(data["layoutSource"], "detected")
            self.assertEqual([data["layout"][k] for k in ("scripts", "levels", "materials", "ui")],
                             ["Content/Scripts", "Content/Maps", "Content/Mats", "UI"])
        with tempfile.TemporaryDirectory() as d:
            for f in ("scripts", "ui", "levels"):
                os.makedirs(os.path.join(d, "page", "public", f))
            data = gp.set_content(d, "project", "web")
            self.assertEqual([data["layout"][k] for k in ("scripts", "ui", "levels")], ["page/src", "page/src/ui", "page/public/levels"])

    def test_folders_named_by_the_owner_win_and_stay(self):
        with tempfile.TemporaryDirectory() as d:
            touch(d, "Game.ncproject")
            os.makedirs(os.path.join(d, "Content", "Levels"))
            os.makedirs(os.path.join(d, "Content", "Materials"))
            data = gp.set_content(d, "project", folders={"levels": "Content\\World\\Act1\\"})
            self.assertEqual(data["layout"]["levels"], "Content/World/Act1")
            self.assertEqual(gp.set_content(d, "project")["layout"]["levels"], "Content/World/Act1")
            self.assertEqual(gp.content_dir(d, "levels"), os.path.join(d, "Content", "World", "Act1"))
            for bad in ("../out", "/tmp/x", "C:/x", ""):
                with self.assertRaises(ValueError):
                    gp.set_content(d, "project", folders={"levels": bad})
            with self.assertRaises(ValueError):
                gp.set_content(d, "project", folders={"scripts": "Content/Code"})      # Nucleon would never run them
            gp.set_content(d, "project", folders={"scripts": "Content/Scripts/Act1"})

    def test_old_game_folder_offers_keep(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "Assets", "_Game", "Scripts"))
            os.makedirs(os.path.join(d, "ProjectSettings"))
            r = gp.content_root(d)
            self.assertEqual(r["engine"], "unity")
            self.assertIn({"mode": "legacy", "root": "Assets/_Game", "label": "keep the existing `Assets/_Game` folder"}, r["options"])
            gp.set_content(d, "legacy")
            r = gp.content_root(d)
            self.assertFalse(r["ask"])
            self.assertEqual(r["root"], "Assets/_Game")

    def test_project_option_empty_project_gets_the_standard_layout(self):
        with tempfile.TemporaryDirectory() as d:
            touch(d, "Game.ncproject")
            os.makedirs(os.path.join(d, "Content"))
            data = gp.set_content(d, "project")
            self.assertEqual(data["contentRoot"], "Content")
            self.assertEqual(data["layoutSource"], "standard")
            self.assertEqual(data["layout"]["levels"], "Content/Levels")
            self.assertEqual(data["layout"]["meshes"], "Content/Models")       # Nucleon's own names
            self.assertEqual(gp.set_content(d, "game")["layout"]["scripts"], "Content/Scripts")   # the engine runs only Content/Scripts
            self.assertEqual(gp.set_content(d, "game")["layout"]["levels"], "Content/Game/Levels")
            saved = json.load(open(os.path.join(d, ".gds", "project.json"), encoding="utf-8"))
            self.assertEqual(saved["contentMode"], "game")

    def test_project_option_adapts_to_an_existing_layout(self):
        with tempfile.TemporaryDirectory() as d:
            touch(d, "Game.uproject")
            for f in ("Maps", "Materials", "Blueprints", "Sounds"):
                os.makedirs(os.path.join(d, "Content", f))
            data = gp.set_content(d, "project")
            self.assertEqual(data["layoutSource"], "detected")
            self.assertEqual(data["layout"]["levels"], "Content/Maps")
            self.assertEqual(data["layout"]["audio"], "Content/Sounds")
            self.assertEqual(data["layout"]["prefabs"], "Content/Blueprints")
            self.assertEqual(data["layout"]["textures"], "Content/Textures")      # missing kinds get the standard name
            self.assertEqual(gp.content_dir(d, "levels"), os.path.join(d, "Content", "Maps"))

    def test_game_option_is_the_standard_layout_inside_game(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "Assets", "Scenes"))
            os.makedirs(os.path.join(d, "ProjectSettings"))
            data = gp.set_content(d, "game")
            self.assertEqual(data["contentRoot"], "Assets/Game")
            self.assertEqual(data["layout"]["levels"], "Assets/Game/Scenes")


class Check(unittest.TestCase):
    def test_new_files_in_the_wrong_folder_are_listed(self):
        with tempfile.TemporaryDirectory() as d:
            touch(d, "Game.ncproject")
            touch(d, "Content", "OldStuff", "mine.fbx")                    # the owner's own file is never judged
            self.assertFalse(gp.check(d)["ok"])                            # nothing recorded yet
            gp.set_content(d, "project")
            self.assertIn("snapshot", gp.check(d)["error"])
            gp.snapshot(d)
            touch(d, "Content", "Scripts", "player.lua")
            touch(d, "Content", "Materials", "sand.ncmat")
            touch(d, "Content", "Models", "tower.glb")
            touch(d, "Content", "Models", "tower.png")
            touch(d, ".gds", "screenshots", "a.png")
            self.assertEqual(gp.check(d), {"ok": True, "checked": 4, "wrong": []})
            self.assertEqual(gp.main(["check", d]), 0)
            touch(d, "Content", "Game", "Materials", "wet.ncmat")
            touch(d, "Content", "Levels", "boat.glb")
            touch(d, "Scripts", "enemy.lua")
            touch(d, "Content", "Game", "thing.xyz")
            self.assertEqual(gp.check(d)["wrong"], [
                {"file": "Content/Game/Materials/wet.ncmat", "shouldBeIn": "Content/Materials"},
                {"file": "Content/Game/thing.xyz", "shouldBeIn": "Content"},
                {"file": "Content/Levels/boat.glb", "shouldBeIn": "Content/Models"},
                {"file": "Scripts/enemy.lua", "shouldBeIn": "Content/Scripts"}])
            self.assertEqual(gp.main(["check", d]), 1)

    def test_unity_meta_files_and_special_folders(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "ProjectSettings"))
            os.makedirs(os.path.join(d, "Assets"))
            gp.set_content(d, "project")
            gp.snapshot(d)
            for f in ("Assets/Scripts/A.cs", "Assets/Scripts/A.cs.meta", "Assets/Scripts.meta", "Assets/Editor/Build.cs",
                      "Assets/Scenes/One.unity", "Library/cache/x.png"):
                touch(d, *f.split("/"))
            self.assertEqual(gp.check(d)["wrong"], [])
            touch(d, "Assets", "Stuff", "B.cs")
            touch(d, "Assets", "Stuff", "B.cs.meta")
            touch(d, "Assets", "Stuff.meta")
            self.assertEqual([w["file"] for w in gp.check(d)["wrong"]], ["Assets/Stuff/B.cs", "Assets/Stuff/B.cs.meta"])


class ModelBackend(unittest.TestCase):
    def test_native_never_asked_and_content_root_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(gp.model_backend(d), {"backend": "nmodeller", "ask": False})
            gp.set_content(d, "game", "nucleon")
            data = gp.set_model_backend(d, "nmodeller")
            self.assertEqual(gp.model_backend(d), {"backend": "nmodeller", "ask": False})
            self.assertEqual((data["contentMode"], data["contentRoot"]), ("game", "Content/Game"))     # Q0b answer kept
            with self.assertRaises(ValueError):
                gp.set_model_backend(d, "blender")
            self.assertEqual(json.loads(json.dumps(gp.load_project(d)))["modelBackend"], "nmodeller")
            gp.save_project(d, dict(data, modelBackend="blender"))                                        # an old project
            self.assertEqual(gp.model_backend(d), {"backend": "nmodeller", "ask": False, "old": "blender"})


class Workflow(unittest.TestCase):
    def test_question_then_answers_and_the_old_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            w = gp.workflow(d)
            self.assertTrue(w["ask"])
            self.assertEqual((w["mode"], w["gameplayFirst"], w["modelling"], w["variantPick"]), ("autonomous", "no", "classic", "reviewer"))
            gp.set_content(d, "game", "nucleon")
            w = gp.set_workflow(d, mode="autonomous", gameplayFirst="yes", modelling="structured", variantPick="reviewer")
            self.assertFalse(w["ask"])
            self.assertEqual((w["gameplayFirst"], w["modelling"]), ("yes", "structured"))
            self.assertEqual(gp.load_project(d)["contentRoot"], "Content/Game")        # Q0b answer kept
            with self.assertRaises(ValueError):
                gp.set_workflow(d, mode="chaos")

    def test_director_mode_always_has_the_owner_pick_variants(self):
        with tempfile.TemporaryDirectory() as d:
            w = gp.set_workflow(d, mode="director", gameplayFirst="no", modelling="structured", variantPick="reviewer")
            self.assertEqual(w["variantPick"], "owner")

    def test_fun_gate_is_recorded_and_read(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(gp.fun_gate(d, "first-stretch")["passed"])
            self.assertEqual(gp.fun_gate(d, "first-stretch", "owner")["by"], "owner")
            self.assertTrue(gp.fun_gate(d, "first-stretch")["passed"])
            self.assertFalse(gp.fun_gate(d, "level-2")["passed"])
            with self.assertRaises(ValueError):
                gp.fun_gate(d, "level-2", "nobody")

    def test_a_web_project_is_detected_and_has_its_layout(self):
        with tempfile.TemporaryDirectory() as d:
            touch(d, "rules/Cargo.toml")
            touch(d, "page/package.json")
            self.assertEqual(gp.detect_engine(d), "web")
            data = gp.set_content(d, "game", "web")
            self.assertEqual(data["contentRoot"], "page/public/Game")
            self.assertEqual(data["layout"]["scripts"], "page/src")


if __name__ == "__main__":
    unittest.main()
