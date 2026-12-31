#!/usr/bin/env python3
"""Rules that a real job once missed because no page said them, or because the worker was never given the page.
  python scripts/tests/test_guides_say.py"""
import os
import re
import unittest

SKILL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def page(name):
    with open(os.path.join(SKILL, "references", name), encoding="utf-8") as f:
        return f.read()


class Interview(unittest.TestCase):
    def test_it_stays_short(self):
        """Read at the start of every new game: 3,431 tokens once, 2,180 now (characters / 4)."""
        self.assertLess(len(page("gdd-interview.md")) // 4, 2300)

    def test_short_does_not_mean_without_its_rules(self):
        text = page("gdd-interview.md")
        for rule in ("2-3 linked questions", "their own words", "a question sent is not an answer", "What they say unasked", "DIR said", "DIR reserve", "DIR revoke", "DIR trial", "DIR exclude",
                     "--deeper", "advise one way", "Say in one line what changed", "3-5 close games", "guesses to be tried", "Small game, short interview", "proposed by me",
                     "Never invent an answer", "--simulated", "brief approve", "brief confirm", "Full delegation", "nothing answered is asked again", "NucleonModeller", "gdd-template.md"):
            self.assertIn(rule, text)


if __name__ == "__main__":
    unittest.main()
