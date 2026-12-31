#!/usr/bin/env python3
"""Rules that a real job once missed because no page said them, or because the worker was never given the page.
  python scripts/tests/test_guides_say.py"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

SKILL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def page(name):
    with open(os.path.join(SKILL, "references", name), encoding="utf-8") as f:
        return f.read()


class Interview(unittest.TestCase):
    def test_it_stays_short(self):
        """Read at the start of every new game: 3,431 tokens once, 2,274 now (characters / 4)."""
        self.assertLess(len(page("gdd-interview.md")) // 4, 2300)

    def test_short_does_not_mean_without_its_rules(self):
        text = page("gdd-interview.md")
        for rule in ("2-3 linked questions", "their own words", "a question sent is not an answer", "What they say unasked", "DIR said", "DIR reserve", "DIR revoke", "DIR trial", "DIR exclude",
                     "--deeper", "advise one way", "Say in one line what changed", "3-5 close games", "guesses to be tried", "Small game, short interview", "proposed by me",
                     "Never invent an answer", "--simulated", "brief approve", "brief confirm", "Full delegation", "nothing answered is asked again", "places.rooftops", "characters.face", "da approfondire", "NucleonModeller", "gdd-template.md"):
            self.assertIn(rule, text)


class Sheet(unittest.TestCase):
    """What the worker of a phase receives, as brief.py writes it: a rule on a page nobody hands out was the usual fault."""
    def says(self, phase, *rules, engine="nucleon"):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, ".gds"))
            with open(os.path.join(d, ".gds", "project.json"), "w", encoding="utf-8") as f:
                json.dump({"engine": engine}, f)
            r = subprocess.run([sys.executable, "-B", os.path.join(SKILL, "scripts", "brief.py"), "--project", d, "--phase", phase, "--id", "t"],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(d, ".gds", "briefs", "t.md"), encoding="utf-8") as f:
                text = f.read()
        for rule in rules:
            self.assertRegex(text, re.compile(rule, re.I), phase)

    def test_who_picks_the_look_when_it_is_delegated(self):
        self.says("visual-identity", "con l'estetica delegata la sessione principale", "When the look is delegated", r"decide --topics look")

    def test_a_turn_and_a_late_sound(self):
        self.says("characters", "pivot foot", "less than 2 cm", "on the same frame")
        self.says("characters", "pivot foot", engine="unity")
        self.says("juice", "silencedetect", "latenza del dispositivo", "mai anticipando l'evento")

    def test_words_on_a_screen(self):
        self.says("prototype", "ui-bridge.md", "inside the bars", "640x360, 1280x720 and 1920x1080")
        self.says("ui", "inside the bars", "never covers the protagonist", "640x360, 1280x720 and 1920x1080", "opacity is inherited", r"SetEscapeQuits\(false\)")


if __name__ == "__main__":
    unittest.main()
