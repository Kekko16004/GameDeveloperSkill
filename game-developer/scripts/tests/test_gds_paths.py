#!/usr/bin/env python3
"""Offline tests of gds_paths.py (.gds/ working folder, old root folders, the content root and its layout):  python scripts/tests/test_gds_paths.py"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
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


class ContentRoot(unittest.TestCase):
    def test_question_when_not_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            touch(d, "Game.ncproject")
            r = gp.content_root(d)
            self.assertTrue(r["ask"])
            self.assertEqual([o["mode"] for o in r["options"]], ["project", "game"])
            self.assertEqual(r["root"], "Content/Game")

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


class ModelBackend(unittest.TestCase):
    def test_question_then_answer_and_content_root_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(gp.model_backend(d), {"backend": None, "ask": True, "default": "blender"})
            gp.set_content(d, "game", "nucleon")
            data = gp.set_model_backend(d, "nmodeller")
            self.assertEqual(gp.model_backend(d), {"backend": "nmodeller", "ask": False})
            self.assertEqual((data["contentMode"], data["contentRoot"]), ("game", "Content/Game"))     # Q0b answer kept
            with self.assertRaises(ValueError):
                gp.set_model_backend(d, "maya")
            self.assertEqual(json.loads(json.dumps(gp.load_project(d)))["modelBackend"], "nmodeller")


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
