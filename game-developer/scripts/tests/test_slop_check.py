"""slop_check.py: finds what it promises, leaves good work alone, and the owner can overrule it."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import slop_check as slop  # noqa: E402


class SlopCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def rules(self, level=None):
        return sorted(f["rule"] for f in slop.check(self.root)["findings"] if level in (None, f["level"]))

    def run_main(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = slop.main(list(argv))
        return code, out.getvalue()

    def test_generated_look_is_found(self):
        self.put("UI/hud.css", "body{font-family:'Inter', sans-serif}\n.t{background:linear-gradient(90deg,#667eea,#764ba2)}\n"
                               ".n{-webkit-text-fill-color:transparent}\n.g{backdrop-filter:blur(12px)}\n.w{box-shadow:0 0 40px #0ff}\n")
        self.assertEqual(self.rules("FIX"), ["default-font", "gradient-text", "purple-gradient"])
        self.assertEqual(self.rules("LOOK"), ["glass-panel", "neon-glow"])

    def test_worn_out_and_unfinished_text(self):
        self.put("Content/strings.csv", "key,en,it\nintro,Your journey begins,Il tuo viaggio inizia\nhp,\u2764 Health,Salute\nx,Lorem ipsum,Testo\n")
        self.assertEqual(self.rules("FIX"), ["emoji-icon", "placeholder-text", "worn-out-text"])

    def test_made_for_the_game_passes(self):
        self.put("UI/hud.css", "body{font-family:'Harbour Stencil', Arial, sans-serif;color:#f3e6c8}\n.lamp{border-radius:3px;box-shadow:0 2px 0 #21303b}\n")
        self.put("UI/index.html", "<p>Tieni la lanterna sopra la testa.</p><input placeholder=\"Nome della barca\">\n")
        self.put("Content/strings.csv", "key,it,es\nlit,La boa risponde,Todo vuelve\n")
        self.assertEqual(self.rules(), [])

    def test_a_faded_panel_of_the_engine_keeps_its_children_visible(self):
        css = ".panel{ opacity: 0; }\n.ok{ opacity: 0; visibility: hidden; }\n.half{ opacity: 0.5; }\n.fill-opacity-0{ color:#fff; }\n"
        self.put("Content/UI/hud.rcss", css)
        self.put("Content/UI/hud.rml", "<div style=\"opacity:0\"><p>Salta</p></div>\n")
        self.put("page/hud.css", css)                                       # in a browser the parent hides them
        found = [(f["file"], f["line"]) for f in slop.check(self.root)["findings"]]
        self.assertEqual(found, [("Content/UI/hud.rcss", 1), ("Content/UI/hud.rml", 1)])
        self.assertEqual(self.run_main(self.root)[0], 0)                    # to be looked at, not a failure

    def test_escape_does_not_close_a_game_with_its_own_pause(self):
        self.put("project.ncproject", "return {\n  name = \"Tetti\",\n  pauseMenu = false,\n}\n")
        self.put("Content/Scripts/main.lua", "-- SetEscapeQuits(false) goes here\nprint(1)\n")
        self.assertEqual([(f["rule"], f["line"]) for f in slop.check(self.root)["findings"]], [("escape-closes-game", 3)])
        self.put("Content/Scripts/main.lua", "AddEventHandler(\"onGameStart\", function() SetEscapeQuits(false) end)\n")
        self.assertEqual(self.rules(), [])
        self.put("project.ncproject", "return { name = \"Tetti\" }\n")      # the engine's own menu needs nothing
        self.put("Content/Scripts/main.lua", "print(1)\n")
        self.assertEqual(self.rules(), [])

    def test_other_peoples_and_work_folders_are_skipped(self):
        for folder in ("node_modules/x", "Library/x", ".gds/ui", "Packages/x"):
            self.put(folder + "/a.css", "body{font-family:Inter}")
        self.assertEqual(slop.check(self.root)["files"], 0)
        code, text = self.run_main(self.root)
        self.assertEqual(code, 0)
        self.assertIn("proves nothing", text)

    def test_owner_can_overrule(self):
        self.put("UI/a.css", "body{font-family:Inter} /* slop-ok: the owner's brand type */\n.t{background-clip:text}\n")
        self.assertEqual(self.rules(), ["gradient-text"])
        self.put(".gds/project.json", json.dumps({"slopAllow": ["gradient-text"]}))
        self.assertEqual(self.rules(), [])
        self.put(".gds/project.json", json.dumps(["broken"]))
        self.assertEqual(self.rules(), ["gradient-text"])

    def test_title(self):
        self.put("GDD.md", "# GDD: Echoes of the Fallen\n")
        self.assertEqual(self.rules(), ["worn-out-title"])
        self.put("GDD.md", "# GDD: L'isola delle lanterne\n")
        self.assertEqual(self.rules(), [])

    def test_exit_codes_and_paths(self):
        self.put("UI/a.css", "body{font-family:Inter}")
        self.put("UI/b.css", "body{color:red}")
        self.assertEqual(self.run_main(self.root)[0], 1)
        self.assertEqual(self.run_main(self.root, "--path", "UI/b.css")[0], 0)
        self.assertEqual(self.run_main(self.root, "--path", "UI/missing.css")[0], 2)
        self.assertEqual(json.loads(self.run_main(self.root, "--json")[1])["fix"], 1)


if __name__ == "__main__":
    unittest.main()
