import json
import os
import subprocess
import sys
import tempfile
import unittest

S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, S)
import asset_refs as ar  # noqa: E402

GDD = """# GDD
## Art
genre-kit: medieval

## Assets (slice)
| id | role | source |
|---|---|---|
| char_player | pawn | custom sculpt |
| char_npc | npc | kaykit-adventurers |
| BP-house_a | blueprint | kenney castle roles floor/wall |
| inn_tavern | building | blender building generator |
| prop_crate | prop | kenney furniture |
| prop_lamp | prop | script |
| prop_relic | hero | script |
| veh_jeep | vehicle | script |
| wpn_rifle | weapon | script |

## Out of scope
| id | role | source |
|---|---|---|
| not_an_asset | x | y |
"""
PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8"
       b"\xff\xff?\x00\x05\xfe\x02\xfe\xa7\x9a\xa0\xa0\x00\x00\x00\x00IEND\xaeB`\x82")


def run(*a):
    return subprocess.run([sys.executable, os.path.join(S, "asset_refs.py")] + list(a), capture_output=True, text=True, encoding="utf-8")


def project(d, mode="director", modelling="structured"):
    with open(os.path.join(d, "GDD.md"), "w", encoding="utf-8") as f:
        f.write(GDD)
    os.makedirs(os.path.join(d, ".gds"), exist_ok=True)
    with open(os.path.join(d, ".gds", "project.json"), "w", encoding="utf-8") as f:
        json.dump({"workflow": {"mode": mode, "gameplayFirst": "yes", "modelling": modelling, "variantPick": "owner"}}, f)
    return d


def sheet(d):
    with open(os.path.join(d, ".gds", "art", "asset_refs.json"), encoding="utf-8") as f:
        return {e["asset"]: e for e in json.load(f)}


class AssetRefs(unittest.TestCase):
    def test_init_reads_the_gdd_asset_table_and_only_that(self):
        with tempfile.TemporaryDirectory() as d:
            project(d)
            p = run("init", d)
            self.assertEqual(p.returncode, 0, p.stderr)
            e = sheet(d)
            self.assertEqual(sorted(e), ["BP-house_a", "char_npc", "char_player", "inn_tavern", "prop_crate", "prop_lamp", "prop_relic", "veh_jeep", "wpn_rifle"])
            self.assertEqual((e["char_player"]["kind"], e["char_player"]["route"]), ("character", "structured"))
            self.assertEqual((e["veh_jeep"]["kind"], e["wpn_rifle"]["kind"], e["prop_relic"]["kind"]), ("vehicle", "weapon", "hero"))
            self.assertEqual((e["inn_tavern"]["kind"], e["inn_tavern"]["route"]), ("building", "structured"))
            self.assertEqual((e["BP-house_a"]["route"], e["BP-house_a"]["status"]), ("classic", "found"))      # a kit blueprint: nothing to reproduce
            self.assertEqual((e["char_npc"]["route"], e["char_npc"]["status"]), ("classic", "found"))
            self.assertEqual((e["prop_lamp"]["route"], e["prop_lamp"]["status"]), ("classic", "missing"))      # built by us: needs a reference too
            self.assertEqual((e["prop_crate"]["route"], e["prop_crate"]["status"], e["prop_crate"]["decision"], e["prop_crate"]["refs"][0]["kind"]), ("classic", "found", "ok", "kit"))
            self.assertEqual(e["veh_jeep"]["status"], "missing")
            self.assertEqual(e["veh_jeep"]["decision"], "pending")

    def test_classic_modelling_still_asks_for_what_we_build_ourselves(self):
        with tempfile.TemporaryDirectory() as d:
            project(d, modelling="classic")
            run("init", d)
            self.assertEqual({e["route"] for e in sheet(d).values()}, {"classic"})
            p = run("check", d)
            self.assertEqual(p.returncode, 1)                       # director: either route
            self.assertIn("veh_jeep", p.stdout)
            self.assertNotIn("prop_crate", p.stdout)                # a kit is its own reference
            self.assertNotIn("char_npc", p.stdout)
            q = run("ask", d).stdout
            self.assertIn("prop_lamp", q)
            self.assertNotIn("prop_crate", q)
            self.assertEqual(run("check", d, "--mode", "autonomous").returncode, 0)

    def test_init_again_keeps_the_answers(self):
        with tempfile.TemporaryDirectory() as d:
            project(d)
            run("init", d)
            run("set", d, "veh_jeep", "--decision", "owner-sends", "--note", "photos tomorrow")
            run("init", d)
            self.assertEqual(sheet(d)["veh_jeep"]["decision"], "owner-sends")
            run("init", d, "--force")
            self.assertEqual(sheet(d)["veh_jeep"]["decision"], "pending")

    def test_check_fails_for_a_structured_asset_missing_and_pending(self):
        with tempfile.TemporaryDirectory() as d:
            project(d)
            run("init", d)
            p = run("check", d)
            self.assertEqual(p.returncode, 1)
            self.assertIn("veh_jeep", p.stdout)
            self.assertNotIn("prop_crate", p.stdout)
            for a in ("char_player", "inn_tavern", "prop_lamp", "prop_relic", "veh_jeep", "wpn_rifle"):
                run("set", d, a, "--decision", "decide-yourself")
            p = run("check", d)
            self.assertEqual((p.returncode, p.stdout.strip()), (0, "ok"))

    def test_check_fails_for_a_missing_file_and_passes_when_it_is_there(self):
        with tempfile.TemporaryDirectory() as d:
            project(d)
            run("init", d)
            for a in ("char_player", "inn_tavern", "prop_lamp", "prop_relic", "wpn_rifle"):
                run("set", d, a, "--decision", "decide-yourself")
            run("ref", d, "veh_jeep", "--file", "refs/jeep_side.png", "--view", "side", "--kind", "owner", "--source", "owner", "--licence", "owner")
            p = run("check", d)
            self.assertEqual(p.returncode, 1)
            self.assertIn("refs/jeep_side.png", p.stdout)
            os.makedirs(os.path.join(d, "refs"))
            with open(os.path.join(d, "refs", "jeep_side.png"), "wb") as f:
                f.write(PNG)
            self.assertEqual(run("check", d).returncode, 0)

    def test_ask_is_one_batched_question_with_only_the_missing_important_ones(self):
        with tempfile.TemporaryDirectory() as d:
            project(d)
            run("init", d)
            p = run("ask", d)
            line = p.stdout.splitlines()[0]
            self.assertEqual(line, "Per questi modelli non ho trovato riferimenti usabili: char_player, inn_tavern, prop_lamp, prop_relic, veh_jeep, wpn_rifle. "
                                   "Mi mandi tu foto/viste (anche fatte con un'AI, ti do il prompt) o decido io a mano libera?")
            run("set", d, "veh_jeep", "--decision", "owner-sends")
            run("set", d, "wpn_rifle", "--decision", "decide-yourself")
            self.assertNotIn("veh_jeep", run("ask", d).stdout)
            self.assertNotIn("wpn_rifle", run("ask", d).stdout)

    def test_html_has_a_card_per_asset_and_the_relative_thumbnail(self):
        with tempfile.TemporaryDirectory() as d:
            project(d)
            run("init", d)
            os.makedirs(os.path.join(d, ".gds", "art", "reference"))
            with open(os.path.join(d, ".gds", "art", "reference", "jeep side.png"), "wb") as f:
                f.write(PNG)
            run("ref", d, "veh_jeep", "--file", ".gds/art/reference/jeep side.png", "--view", "side", "--kind", "photo",
                "--source", "Wikimedia Commons", "--licence", "CC BY-SA")
            run("ref", d, "veh_jeep", "--url", "https://example.org/jeep-manual", "--view", "manual", "--kind", "drawing", "--source", "manual",
                "--licence", "public domain")
            h = open(os.path.join(d, ".gds", "art", "ASSET_REFS.html"), encoding="utf-8").read()
            for a in sheet(d):
                self.assertIn('id="%s"' % a, h)
            self.assertIn('src="reference/jeep%20side.png"', h)                 # relative to the page, never absolute
            self.assertNotIn(d.replace("\\", "/"), h)
            self.assertIn("Wikimedia Commons", h)
            self.assertIn("CC BY-SA", h)
            self.assertIn('href="https://example.org/jeep-manual"', h)
            self.assertIn("parziale", h)                                         # one view of a jeep is `partial`
            self.assertIn("<style>", h)
            md = open(os.path.join(d, ".gds", "art", "ASSET_REFS.md"), encoding="utf-8").read()
            self.assertIn("| veh_jeep | vehicle | structured |", md)
            self.assertIn("reference/jeep side.png", md)

    def test_the_counter_agrees_with_the_question(self):
        with tempfile.TemporaryDirectory() as d:
            project(d)
            run("init", d)
            run("set", d, "wpn_rifle", "--decision", "owner-sends")          # still without a reference, already answered
            h = open(os.path.join(d, ".gds", "art", "ASSET_REFS.html"), encoding="utf-8").read()
            q = run("ask", d).stdout.splitlines()[0]
            listed = q.split(": ", 1)[1].rsplit(". Mi mandi", 1)[0].split(", ")
            self.assertEqual(len(listed), 5)
            self.assertIn("manca: 6", h)
            self.assertIn("<b>5</b> dei 6 modelli senza riferimento", h)
            self.assertEqual(h.count('class="card attn"'), 5)

    def test_html_escapes_text(self):
        with tempfile.TemporaryDirectory() as d:
            project(d)
            run("init", d)
            run("set", d, "veh_jeep", "--note", "<script>alert(1)</script>")
            h = open(os.path.join(d, ".gds", "art", "ASSET_REFS.html"), encoding="utf-8").read()
            self.assertNotIn("<script>", h)
            self.assertIn("&lt;script&gt;", h)

    def test_autonomous_writes_the_sheet_and_never_waits(self):
        with tempfile.TemporaryDirectory() as d:
            project(d, mode="autonomous")
            p = run("init", d)
            self.assertEqual(p.returncode, 0, p.stderr)
            e = sheet(d)
            for a in ("char_player", "inn_tavern", "prop_lamp", "prop_relic", "veh_jeep", "wpn_rifle"):
                self.assertEqual((e[a]["status"], e[a]["decision"]), ("freehand", "decide-yourself"), a)
            self.assertEqual(e["prop_crate"]["status"], "found")
            self.assertEqual(run("ask", d).stdout.strip(), "")
            self.assertEqual(run("check", d).returncode, 0)
            self.assertTrue(os.path.isfile(os.path.join(d, ".gds", "art", "ASSET_REFS.html")))

    def test_the_mode_option_overrides_the_project(self):
        with tempfile.TemporaryDirectory() as d:
            project(d, mode="director")
            run("init", d, "--mode", "autonomous")
            self.assertEqual(sheet(d)["veh_jeep"]["status"], "freehand")

    def test_the_gate_file_follows_check(self):
        with tempfile.TemporaryDirectory() as d:
            project(d)
            run("init", d)
            p = run("gate", d)
            self.assertEqual(p.returncode, 1)
            g = open(os.path.join(d, ".gds", "gates", "05-asset-refs.md"), encoding="utf-8").read()
            self.assertIn("status: FAIL", g)
            for a in ("char_player", "inn_tavern", "prop_lamp", "prop_relic", "veh_jeep", "wpn_rifle"):
                run("set", d, a, "--decision", "decide-yourself")
            self.assertEqual(run("gate", d, "--nn", "07").returncode, 0)
            g = open(os.path.join(d, ".gds", "gates", "07-asset-refs.md"), encoding="utf-8").read()
            self.assertIn("status: PASS", g)
            self.assertIn(".gds/art/ASSET_REFS.html", g)

    def test_a_bad_value_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            project(d)
            run("init", d)
            path = os.path.join(d, ".gds", "art", "asset_refs.json")
            data = json.load(open(path, encoding="utf-8"))
            data[0]["status"] = "maybe"
            json.dump(data, open(path, "w", encoding="utf-8"))
            p = run("check", d)
            self.assertEqual(p.returncode, 1)
            self.assertIn("maybe", p.stdout)


if __name__ == "__main__":
    unittest.main()
