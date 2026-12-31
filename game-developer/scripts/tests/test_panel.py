#!/usr/bin/env python3
"""Tests of panel.py (readers, listening, queue, HTTP safety):  python scripts/tests/test_panel.py [-v]"""
import json
import os
import re
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import direction as dr  # noqa: E402
import gds_paths as gp  # noqa: E402
import panel  # noqa: E402
import showcase as sc  # noqa: E402

PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000001"
                    "e221bc330000000049454e44ae426082")
REGISTRY = """# Tasks
| Other | table |
| TASK-999 | not a task table |

| ID | Fase | Descrizione | Spec | Evidenza | Dipende | Ed | Stato | Inizio | Durata | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| TASK-001 | a | First thing: long tail | s | docs/gates/g1.md | - | x | [x] | | | |
| TASK-002 | a | Running thing | s | | TASK-001 | x | [/] | | | |
| TASK-003 | a | Noted thing | s | | TASK-001 | x | [ ] | | | |
| TASK-004 | a | Stuck thing | s | | - | x | [!] | | | no licence |
| TASK-005 | a | Built thing | s | | - | x | built, test pending | | | owner picks the colour |
| TASK-006 | a | Ready thing | s | | TASK-001 | x | [ ] | | | |
| TASK-007 | a | Waiting thing | s | | TASK-006 | x | [ ] | | | |
"""


def write(root, rel, content="", mode="w"):
    path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        f.write(content)
    return path


def filled(root):
    write(root, "GAME_TASKS.md", REGISTRY)
    write(root, "DECISIONI.md", "# D\n- older\n- newer about the store\n")
    write(root, "GDD.md", "target 60 fps stable\n")
    write(root, "docs/gates/g1.md", "# Gate one\nstatus: PASS\nbuild abc1234 GPU 12.5 ms / CPU 9.5 ms\nforward 8.5 (was 6.0)\n")
    write(root, "docs/progress/TASK-003.md", "Status: half way\nimages rig-side.png\n")
    write(root, "docs/progress/TASK-001.md", "engine_issues: the raycast misses\n")
    write(root, "screenshots/rig-side.png", PNG, "wb")
    write(root, "screenshots/TASK-006_ui.png", PNG, "wb")
    write(root, "secret.png", PNG, "wb")
    write(root, "screenshots/notes.txt", "not an image")


class Readers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        filled(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_task_states_and_labels(self):
        t = panel.tasks(self.root)
        self.assertEqual(t["total"], 7)  # the row of the other table is ignored
        self.assertEqual([x["id"] for x in t["done"]], ["001"])
        self.assertEqual([x["id"] for x in t["active"]], ["002"])
        self.assertEqual([x["id"] for x in t["inferred"]], ["003"])
        self.assertEqual(t["inferred"][0]["detail"], "half way")
        self.assertEqual(t["blocked"][0]["reason"], "no licence")
        self.assertEqual([x["id"] for x in t["built"]], ["005"])
        self.assertEqual(t["needs"][0]["task"], "005")
        self.assertEqual(t["open"], 5)
        self.assertEqual([(x["id"], x["waits"]) for x in t["next"]], [("006", []), ("007", ["006"])])
        self.assertEqual(t["done"][0]["title"], "First thing")

    def test_header_with_extra_column(self):
        rows = panel.parse_rows("| ID | Fase | Track | Task | Evidence | Depends | Status | Note |\n| TASK-1 | a | b | Name | e | - | [x] | n |\n")
        self.assertEqual((rows[0]["name"], rows[0]["status"], rows[0]["note"]), ("Name", "[x]", "n"))

    def test_other_sources(self):
        s = panel.build_state(self.root)
        self.assertEqual(s["decisions"][0], "newer about the store")
        self.assertEqual(s["gates"][0]["status"], "PASS")
        self.assertEqual(s["engineGaps"], [{"text": "the raycast misses", "source": "TASK-001.md"}])
        p = s["performance"]
        self.assertEqual((p["points"][0]["gpu"], p["points"][0]["build"], p["targetMs"]), (12.5, "abc1234", 16.67))
        self.assertEqual(p["passes"][0], {"name": "forward", "now": 8.5, "before": 6.0})

    def test_media(self):
        items = {i["name"]: i for i in panel.build_state(self.root)["media"]["items"]}
        self.assertEqual(set(items), {"rig-side.png", "TASK-006_ui.png"})
        self.assertEqual(items["TASK-006_ui.png"]["task"], "006")
        self.assertEqual(items["rig-side.png"]["task"], "003")  # the note names the file prefix

    def test_vsync_warning(self):
        write(self.root, "docs/gates/g1.md", "GPU 15 ms / CPU 16.67 ms\n")
        self.assertTrue(panel.performance(self.root)["maybeVsync"])

    def test_empty_project(self):
        with tempfile.TemporaryDirectory() as empty:
            s = panel.build_state(empty)
            self.assertFalse(s["tasks"]["exists"])
            self.assertEqual((s["gates"], s["decisions"], s["media"]["items"], s["performance"]["points"], s["lastActivity"]),
                             ([], [], [], [], None))
            self.assertFalse(s["launch"]["exists"])
            self.assertEqual(os.listdir(empty), [])  # reading writes nothing

    def test_launch(self):
        write(self.root, "launch/STATUS.md", "# Status\nGo with changes\n")
        write(self.root, "launch/TODO.md", "- [ ] a\n- [x] b\n- [ ] c\n")
        write(self.root, "launch/REPORT.html", "<p>r</p>")
        write(self.root, "launch/fg/waves/w01-sintesi.md", "x")
        info = panel.launch(self.root)
        self.assertEqual(info["headline"], "Go with changes")
        self.assertEqual(info["pages"], ["REPORT.html"])
        self.assertEqual({s["name"]: s["state"] for s in info["steps"]}["Launch todo"], "2 open, 1 done")
        self.assertEqual({s["name"]: s["state"] for s in info["steps"]}["Idea and GDD review"], "Not started")
        write(self.root, "launch/_raw/gdd_review.json", json.dumps({"verdict": {"idea": "promettente"}, "proposals": [
            {"id": "P-GDD-1", "status": "accettata"}, {"id": "P-GDD-2", "status": "rifiutata"}, {"id": "P-GDD-3", "status": "da_decidere"}]}))
        info = panel.launch(self.root)
        self.assertEqual({s["name"]: s["state"] for s in info["steps"]}["Idea and GDD review"],
                         "3 proposals, idea: promettente (1 accepted, 1 refused, 1 to decide)")
        self.assertEqual({s["name"]: s["state"] for s in info["steps"]}["Focus group"], "1 wave")


class NewReaders(unittest.TestCase):
    """Summary, gate table, decision table, lint alerts, 24 h changes, git, today, final game, signature."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        filled(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_summary_and_task_rows(self):
        s = panel.build_state(self.root)
        y = s["summary"]
        self.assertEqual((y["total"], y["done"], y["running"], y["inferred"], y["blocked"], y["built"], y["needs"]), (7, 1, 1, 1, 1, 1, 1))
        rows = {r["id"]: r for r in s["tasks"]["rows"]}
        self.assertEqual(rows["003"]["state"], "inferred")
        self.assertEqual(rows["001"]["track"], "a")  # the Fase column
        self.assertTrue(rows["005"]["needsYou"])
        self.assertEqual(rows["007"]["waits"], ["006"])

    def test_gate_table(self):
        write(self.root, "docs/gates/g2.md", "---\ndate: 2026-10-30\nstatus: FAIL (media 2,8)\nrisks:\n  - \"first risk\"\n  - second\n---\n# Gate two\n")
        write(self.root, "docs/gates/g3.md", "# Gate three\n**Esito: PARZIALE** with notes\nrisks: none\n")
        write(self.root, "docs/gates/g4.md", "# Gate four\nno status line here\n")
        g = {x["name"]: x for x in panel.gates(self.root)}
        self.assertEqual((g["g2.md"]["verdict"], g["g2.md"]["date"], g["g2.md"]["risks"], g["g2.md"]["risk"]), ("FAIL", "2026-10-30", 2, "first risk"))
        self.assertEqual((g["g3.md"]["verdict"], g["g3.md"]["risks"]), ("PARTIAL", 0))
        self.assertEqual((g["g4.md"]["verdict"], g["g4.md"]["status"]), ("", ""))
        self.assertEqual(panel.build_state(self.root)["summary"]["verdicts"], {"PASS": 1, "FAIL": 1, "PARTIAL": 1, "other": 0})

    def test_gds_folder_and_old_folders_are_both_read(self):
        write(self.root, ".gds/gates/20-new.md", "---\ndate: 2026-11-30\nstatus: PASS\n---\n# New gate\n")
        write(self.root, "docs/gates/19-old.md", "---\ndate: 2026-11-29\nstatus: FAIL\n---\n# Old gate\n")
        write(self.root, ".gds/gates/19-old.md", "---\ndate: 2026-11-30\nstatus: PASS\n---\n# Old gate, moved\n")   # .gds wins over docs/
        g = {x["name"]: x for x in panel.gates(self.root)}
        self.assertEqual((g["20-new.md"]["verdict"], g["19-old.md"]["verdict"]), ("PASS", "PASS"))
        write(self.root, ".gds/perf/20.perf.json", json.dumps({"fps_mean": 70.0, "frame_ms": {"p95": 15.0, "p99": 18.0},
                                                               "split_ms": {"gpu_mean": 12.0, "cpu_frame_mean": 6.0}}))
        p = panel.performance(self.root)
        self.assertEqual((p["points"][-1]["gpu"], p["points"][-1]["fps"], p["source"]), (12.0, 70.0, ".gds/perf/20.perf.json"))

    def test_fail_superseded_by_newer_pass_with_similar_name(self):
        write(self.root, "docs/gates/15-art-review.md", "---\ndate: 2026-10-30\nstatus: FAIL (media 3,5)\n---\n# Review 1\n")
        write(self.root, "docs/gates/15-art-review-2.md", "---\ndate: 2026-10-31\nstatus: PASS\n---\n# Review 2\n")
        write(self.root, "docs/gates/fix22.md", "date: 2026-10-30\nstatus: FAIL\n")
        write(self.root, "docs/gates/fix22b.md", "date: 2026-10-30\nstatus: PASS\n")  # same day: file time decides
        os.utime(os.path.join(self.root, "docs", "gates", "fix22.md"), (time.time() - 500, time.time() - 500))
        for tail in ("-v2", "-redo", "-fix"):
            write(self.root, "docs/gates/perf%s.md" % tail, "date: 2026-10-31\nstatus: PASS\n")
        write(self.root, "docs/gates/perf.md", "date: 2026-10-30\nstatus: FAIL\n")
        s = panel.build_state(self.root)
        g = {x["name"]: x for x in s["gates"]}
        self.assertEqual(g["15-art-review.md"]["supersededBy"], "15-art-review-2")
        self.assertEqual(g["15-art-review.md"]["verdict"], "FAIL")  # stays visible in the table, still FAIL as written
        self.assertEqual(g["fix22.md"]["supersededBy"], "fix22b")
        self.assertEqual(g["perf.md"]["supersededBy"] in ("perf-v2", "perf-redo", "perf-fix"), True)
        self.assertEqual(g["15-art-review-2.md"]["supersededBy"], "")
        # counters: the superseded FAILs are counted apart, the seed gate g1 still passes
        self.assertEqual(s["summary"]["verdicts"]["FAIL"], 0)
        self.assertEqual(s["summary"]["superseded"], 3)
        self.assertEqual(s["summary"]["verdicts"]["PASS"], 1 + 1 + 1 + 3)

    def test_fail_stays_when_pass_is_older_or_name_differs(self):
        write(self.root, "docs/gates/a-art.md", "date: 2026-10-30\nstatus: FAIL\n")
        write(self.root, "docs/gates/a-art-2.md", "date: 2026-10-29\nstatus: PASS\n")  # older by the date written in the files
        write(self.root, "docs/gates/b-art.md", "status: FAIL\n")
        write(self.root, "docs/gates/b-art-2.md", "status: PASS\n")  # no dates: older by file time
        os.utime(os.path.join(self.root, "docs", "gates", "b-art-2.md"), (time.time() - 900, time.time() - 900))
        write(self.root, "docs/gates/checkpoint-04.md", "date: 2026-10-30\nstatus: FAIL\n")
        write(self.root, "docs/gates/checkpoint-05.md", "date: 2026-10-31\nstatus: PASS\n")  # different checkpoint
        write(self.root, "docs/gates/fix22.md", "date: 2026-10-30\nstatus: FAIL\n")
        write(self.root, "docs/gates/fix23.md", "date: 2026-10-31\nstatus: PASS\n")
        write(self.root, "docs/gates/c-art.md", "date: 2026-10-30\nstatus: FAIL\n")
        write(self.root, "docs/gates/c-art-2.md", "date: 2026-10-31\nstatus: PARTIAL\n")  # newer, similar, but not PASS
        s = panel.build_state(self.root)
        g = {x["name"]: x for x in s["gates"]}
        for name in ("a-art.md", "b-art.md", "checkpoint-04.md", "fix22.md", "c-art.md"):
            self.assertEqual(g[name]["supersededBy"], "", name)
        self.assertEqual((s["summary"]["verdicts"]["FAIL"], s["summary"]["superseded"]), (5, 0))

    def test_fail_then_pass_same_key_no_alert_and_badge_kept(self):
        # the FAIL is older (date in the file), the PASS has the same key once the date and the "-b" are taken off
        write(self.root, "docs/gates/11-ui-report.md", "date: 2026-10-29\nstatus: FAIL\n# Report v1\n")
        write(self.root, "docs/gates/11-ui-report-b.md", "status: PASS\n# Report v2\n")  # no date: file time is today, newer than 10-29
        write(self.root, "docs/gates/nightly-2026-10-30.md", "date: 2026-10-30\nstatus: FAIL\n")
        write(self.root, "docs/gates/nightly-2026-10-31.md", "date: 2026-10-31\nstatus: PASS\n")
        s = panel.build_state(self.root)
        g = {x["name"]: x for x in s["gates"]}
        self.assertEqual(g["11-ui-report.md"]["supersededBy"], "11-ui-report-b")
        self.assertEqual(g["nightly-2026-10-30.md"]["supersededBy"], "nightly-2026-10-31")
        self.assertIn("11-ui-report.md", g)  # still in the table, written FAIL kept
        self.assertEqual(g["11-ui-report.md"]["verdict"], "FAIL")
        self.assertEqual((s["summary"]["verdicts"]["FAIL"], s["summary"]["superseded"]), (0, 2))

    def test_fail_without_successor_stays_an_alert(self):
        write(self.root, "docs/gates/lonely.md", "date: 2026-10-30\nstatus: FAIL\n")
        write(self.root, "docs/gates/lonely-audio.md", "date: 2026-10-31\nstatus: PASS\n")  # different name: not linked
        g = {x["name"]: x for x in panel.gates(self.root)}
        self.assertEqual(g["lonely.md"]["supersededBy"], "")
        self.assertEqual(panel.build_state(self.root)["summary"]["verdicts"]["FAIL"], 1)

    def test_fail_superseded_by_declaration(self):
        write(self.root, "docs/gates/old-audit.md", "date: 2026-10-30\nstatus: FAIL\n")
        write(self.root, "docs/gates/other-audit.md", "date: 2026-10-30\nstatus: FAIL\n")
        write(self.root, "docs/gates/new-check.md", "date: 2026-10-31\nstatus: PASS\nsupersedes: `docs/gates/old-audit.md`\n")
        write(self.root, "docs/gates/new-check2.md", "date: 2026-10-31\nstatus: PASS\n**Supera:** [other-audit]\n")
        write(self.root, "docs/gates/prose.md", "date: 2026-10-31\nstatus: PASS\nthis run supersedes: old-audit, but only in the middle of a sentence\n")
        g = {x["name"]: x for x in panel.gates(self.root)}
        self.assertEqual(panel.declared_superseded("a\nthis supersedes: x\nSupera: y.md, `z`\n"), {"y", "z"})
        self.assertEqual(g["old-audit.md"]["supersededBy"], "new-check")
        self.assertEqual(g["other-audit.md"]["supersededBy"], "new-check2")
        # a declaration only counts at the start of a line and only from a newer PASS
        write(self.root, "docs/gates/late.md", "date: 2026-10-01\nstatus: PASS\nsupersedes: new-check\n")
        write(self.root, "docs/gates/new-check3.md", "date: 2026-10-31\nstatus: FAIL\n")
        write(self.root, "docs/gates/failing.md", "date: 2026-10-31\nstatus: FAIL\nsupersedes: new-check3\n")
        g = {x["name"]: x for x in panel.gates(self.root)}
        self.assertEqual((g["new-check3.md"]["supersededBy"], g["late.md"]["supersededBy"]), ("", ""))

    def test_gate_base_rules(self):
        same = [("15-art-review.md", "15-art-review-2.md"), ("fix22.md", "fix22b.md"), ("x-v2.md", "x.md"), ("x-redo.md", "x.md"),
                ("x-fix.md", "x.md"), ("07-sys-015b-runner-fix.md", "07-sys-015-runner.md"),
                ("11-ui-report-b.md", "11-ui-report.md"), ("Perf-2026-10-31.md", "perf.md"), ("perf_20261030.md", "perf-2026-10-31.md"),
                ("15-Art-Review-2.md", "15-art-review.md")]
        for a, b in same:
            self.assertEqual(panel.gate_base(a), panel.gate_base(b), (a, b))
        different = [("checkpoint-04.md", "checkpoint-05.md"), ("fix22.md", "fix23.md"), ("l02-a1.md", "l02-a2.md"),
                     ("link1.md", "link2.md"), ("plan-a.md", "plan-b.md"), ("07-sys-026b-concurrency.md", "07-sys-026-incidents.md"),
                     ("2026-10-31.md", "2026-10-30.md"), ("perf.md", "perf-audio.md"), ("11-ui-report.md", "11-ui-pause.md")]
        for a, b in different:
            self.assertNotEqual(panel.gate_base(a), panel.gate_base(b), (a, b))

    def test_decision_table_rows(self):
        write(self.root, "DECISIONI.md", "| Data | Decisione | Fonte |\n|---|---|---|\n| 2026-10-26 | engine: unity | /gdd Q0 |\n"
                                         "| 2026-10-28 | Timer: hidden | owner chat |\n- a bullet line\n")
        rows = panel.decision_rows(self.root)
        self.assertEqual(rows[0], {"date": "2026-10-28", "text": "Timer: hidden", "source": "owner chat"})
        self.assertEqual(rows[-1]["text"], "a bullet line")  # undated lines go last
        self.assertEqual(panel.decisions(self.root)[0], "Timer: hidden")

    def test_lint_alerts_keep_the_newest_per_scene(self):
        old = write(self.root, "docs/lint/a-L01.json", json.dumps({"scene": "L01", "checkedObjects": 9, "issues": 3}))
        write(self.root, "docs/lint/b-L01.json", json.dumps({"scene": "L01", "checkedObjects": 9, "issues": 0}))
        write(self.root, "docs/lint/menu.json", json.dumps(json.dumps({"scene": "Menu", "checkedObjects": 2, "issues": 4, "floating": 4})))
        write(self.root, "docs/lint/build-x.json", json.dumps({"name": "x", "status": "FAIL"}))
        write(self.root, "docs/lint/broken.json", "{not json")
        os.utime(old, (time.time() - 100, time.time() - 100))
        alerts = {a["file"]: a for a in panel.lint_alerts(self.root)}
        self.assertNotIn("docs/lint/a-L01.json", alerts)  # a newer lint of the same scene says 0
        self.assertEqual((alerts["docs/lint/menu.json"]["issues"], alerts["docs/lint/menu.json"]["detail"]), (4, "floating 4"))
        self.assertEqual(alerts["docs/lint/build-x.json"]["status"], "FAIL")

    def test_recent_changes_and_git(self):
        old = time.time() - 3 * panel.DAY
        os.utime(os.path.join(self.root, "docs", "gates", "g1.md"), (old, old))
        write(self.root, ".git/HEAD", "ref: refs/heads/main\n")
        t = int(time.time()) - 60
        write(self.root, ".git/logs/HEAD", "%s %s Me <me@x> %d +0100\tcommit: first\n%s %s Me <me@x> %d +0100\tcommit: second <b>\n"
              % ("0" * 40, "a" * 40, t - 10, "a" * 40, "b" * 40, t))
        s = panel.build_state(self.root)
        self.assertNotIn("docs/gates/g1.md", [f["file"] for f in s["changes"]["files"]])
        self.assertIn("docs/progress/TASK-003.md", [f["file"] for f in s["changes"]["files"]])
        g = s["git"]
        self.assertEqual((g["branch"], g["hash"], g["message"], g["author"]), ("main", "bbbbbbb", "second <b>", "Me"))
        self.assertGreater(g["changedAfter"], 0)
        commits = [e for e in s["today"] if e["kind"] == "commit"]
        if time.localtime(t - 10)[:3] == time.localtime()[:3]:  # not across midnight
            self.assertEqual([c["ref"] for c in commits], ["bbbbbbb", "aaaaaaa"])
        self.assertTrue(all(e["label"] == "file changed" for e in s["today"] if e["kind"] in ("task", "gate", "media")))

    def test_final_game_marks_superseded_lines(self):
        write(self.root, "GDD.md", "---\ntitle: Game\nstatus: locked\nlocked: 2026-10-26\n---\n# GDD\n## Block A\n- **Timer**: visible to all\n"
                                   "- **Camera**: held\n## Block B\n- plain line\n")
        write(self.root, "DECISIONI.md", "| Data | Decisione | Fonte |\n|---|---|---|\n| 2026-10-26 | Camera: held (same day as the lock) | gdd |\n"
                                         "| 2026-10-28 | Timer: only the Macchinista sees it | owner |\n| 2026-10-29 | UI HUD: chunky | owner |\n"
                                         "| 2026-10-30 | UI menu: big | owner |\n| 2026-10-30 | Something else entirely | owner |\n")
        write(self.root, "docs/design/level-1.md", "# Level one\n\nFirst line of the level.\n")
        f = panel.build_state(self.root)["finalGame"]
        self.assertEqual((f["locked"], f["later"], f["linked"]), ("2026-10-26", 4, 1))
        items = {i["key"]: i for i in f["gdd"]["sections"][0]["items"]}
        self.assertEqual(items["Timer"]["supersededBy"][0]["text"], "Timer: only the Macchinista sees it")
        self.assertNotIn("supersededBy", items["Camera"])  # a decision of the lock day is not later
        self.assertEqual([(g["theme"], len(g["items"])) for g in f["groups"]], [("Ui", 2)])
        self.assertEqual([d["text"] for d in f["rest"]], ["Something else entirely"])
        self.assertEqual(f["designs"][0]["title"], "Level one")
        self.assertEqual(f["designs"][0]["first"], "First line of the level.")
        self.assertIn("006", [t["id"] for t in f["openTasks"]])

    def test_signature_changes_with_files_and_writes_nothing(self):
        before = sorted(os.listdir(self.root))
        a = panel.signature(self.root)
        self.assertEqual(a, panel.signature(self.root))
        write(self.root, "docs/gates/new.md", "# New\nstatus: PASS\n")
        self.assertNotEqual(a, panel.signature(self.root))
        self.assertEqual(sorted(os.listdir(self.root)), before)  # docs/ already existed; no .gds or cache file

    def test_source_paths_allow_list(self):
        write(self.root, "docs/design/d.md", "# D\n")
        for ok in ("GDD.md", "DECISIONI.md", "docs/gates/g1.md", "docs/progress/TASK-003.md", "docs/design/d.md"):
            self.assertTrue(panel.source_path(self.root, ok), ok)
        for bad in ("secret.png", "../GDD.md", "docs/gates/../../GDD.md", "docs/gates/sub/x.md", "docs\\gates\\g1.md", "/etc/passwd",
                    "docs/progress/x.json", "screenshots/rig-side.png", ".gds/panel-commands.jsonl", "", None):
            self.assertIsNone(panel.source_path(self.root, bad), bad)


class Direction(unittest.TestCase):
    """The panel says who decides, what waits for the designer and where the brief is (direction.py)."""
    def test_a_project_made_by_init_shows_its_direction(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(panel.build_state(d)["direction"])                 # a project from before direction.json: nothing to say
            before = panel.signature(d)
            gp.init(d)
            self.assertNotEqual(before, panel.signature(d))                      # the page refreshes when the state changes
            state = dr.load(d)
            dr.ask(state, ["camera"], "Prima o terza persona?")
            dr.delegate(state, ["sound"], "per il suono fai tu")
            dr.save(d, state)
            v = panel.build_state(d)["direction"]
            self.assertEqual((v["mode"], v["brief"], v["settled"], v["of"]), ("partial", "draft", 0, len(dr.TOPICS["game"])))
            self.assertEqual([q["text"] for q in v["open"]], ["Prima o terza persona?"])
            self.assertIn("telecamera", v["missing"])
            self.assertEqual(v["delegated"], ["suono"])

    def test_a_damaged_state_is_shown_and_does_not_stop_the_panel(self):
        for text in ("{broken", '{"schema": "gds.direction/1"}'):
            with tempfile.TemporaryDirectory() as d:
                write(d, ".gds/direction.json", text)
                self.assertIn("direction.json", panel.build_state(d)["direction"]["error"])


class Listening(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_heartbeat_goes_stale(self):
        self.assertFalse(panel.listening(self.root))
        panel.touch_heartbeat(self.root)
        self.assertTrue(panel.listening(self.root))
        old = time.time() - panel.STALE_SECONDS - 1
        os.utime(os.path.join(self.root, panel.HEARTBEAT), (old, old))
        self.assertFalse(panel.listening(self.root))

    def test_drain_empties_and_keeps_later_commands(self):
        panel.enqueue(self.root, {"type": "market_check"})
        lines = panel.drain(self.root)
        self.assertEqual(json.loads(lines[0])["type"], "market_check")
        self.assertEqual(panel.drain(self.root), [])
        panel.enqueue(self.root, {"type": "market_check"})
        self.assertEqual(len(panel.pending(self.root)), 1)


class Http(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.outer = self.tmp.name
        self.root = os.path.join(self.outer, "game")
        os.makedirs(self.root)
        filled(self.root)
        write(self.outer, "outside.png", PNG, "wb")
        self.server = panel.make_server(self.root, 0)
        self.port = self.server.server_address[1]
        self.token = self.server.RequestHandlerClass.token
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def call(self, path, data=None, headers=None):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), data=data, headers=headers or {})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def post(self, body, token=None):
        return self.call("/api/command", json.dumps(body).encode(), {"X-Panel-Token": token or self.token, "Content-Type": "application/json"})

    def test_binds_loopback_only(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_page_and_state(self):
        code, page = self.call("/")
        self.assertEqual(code, 200)
        self.assertIn(self.token.encode(), page)
        code, state = self.call("/api/state")
        self.assertEqual(json.loads(state)["tasks"]["total"], 7)

    def test_images_stay_inside(self):
        self.assertEqual(self.call("/img?p=screenshots/rig-side.png")[0], 200)
        for bad in ("secret.png", "screenshots/notes.txt", "screenshots/../secret.png", "../outside.png",
                    "screenshots/../../outside.png", "screenshots/..%5C..%5Coutside.png", os.path.join(self.outer, "outside.png"),
                    "screenshots/missing.png", ""):
            self.assertEqual(self.call("/img?p=" + bad)[0], 404, bad)

    def test_foreign_host_refused(self):
        self.assertEqual(self.call("/api/state", headers={"Host": "evil.example"})[0], 403)

    def test_commands(self):
        answer = {"type": "answer", "task": "005", "text": "red"}
        self.assertEqual(self.post(answer)[0], 409)  # not listening: view only
        self.assertFalse(os.path.exists(os.path.join(self.root, ".gds")))
        panel.touch_heartbeat(self.root)
        self.assertEqual(self.post(answer, "wrong")[0], 403)
        self.assertEqual(self.post({"type": "answer", "task": "006", "text": "x"})[0], 409)  # the registry does not ask this
        self.assertEqual(self.post({"type": "answer", "task": "005", "text": " "})[0], 409)
        self.assertEqual(self.post({"type": "shell", "cmd": "x"})[0], 409)
        self.assertEqual(self.post(answer)[0], 200)
        queued = panel.pending(self.root)
        self.assertEqual((queued[0]["type"], queued[0]["task"], queued[0]["text"]), ("answer", "005", "red"))
        self.assertEqual(queued[0]["question"], "owner picks the colour")
        self.assertEqual(self.call("/api/command", b"x" * 9000, {"X-Panel-Token": self.token})[0], 413)

    def test_launch_page_is_sandboxed(self):
        write(self.root, "launch/REPORT.html", "<p>r</p>")
        write(self.root, "launch/private.html", "<p>p</p>")
        req = urllib.request.Request("http://127.0.0.1:%d/launch/REPORT.html" % self.port)
        with urllib.request.urlopen(req) as r:
            self.assertIn("sandbox", r.headers["Content-Security-Policy"])
        self.assertEqual(self.call("/launch/private.html")[0], 404)


    def test_signature_source_files_and_etag(self):
        code, body = self.call("/api/sig")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["signature"], panel.signature(self.root))
        code, body = self.call("/file?p=GAME_TASKS.md")
        self.assertEqual((code, body.decode("utf-8").replace("\r\n", "\n")), (200, REGISTRY))
        req = urllib.request.Request("http://127.0.0.1:%d/file?p=GAME_TASKS.md" % self.port)
        with urllib.request.urlopen(req) as r:
            self.assertTrue(r.headers["Content-Type"].startswith("text/plain"))
            self.assertEqual(r.headers["Content-Security-Policy"], "sandbox")
        for bad in ("secret.png", "../game/GDD.md", "docs/gates/..%2F..%2Fsecret.png", ".gds/panel-listening", "GAME_CONTEXT.md"):  # allowed name, missing file
            self.assertEqual(self.call("/file?p=" + bad)[0], 404, bad)
        with urllib.request.urlopen("http://127.0.0.1:%d/api/state" % self.port) as r:
            tag = r.headers["ETag"]
        self.assertEqual(self.call("/api/state", headers={"If-None-Match": tag})[0], 304)

    def test_new_routes_never_write(self):
        before = sorted(os.walk(self.root))
        for path in ("/", "/api/state", "/api/sig", "/file?p=GAME_TASKS.md", "/img?p=screenshots/rig-side.png"):
            self.assertEqual(self.call(path)[0], 200, path)
        for path in ("/api/sig", "/file?p=GAME_TASKS.md", "/api/state"):
            self.assertIn(self.call(path, b"{}", {"X-Panel-Token": self.token})[0], (403, 404), path)  # POST goes nowhere
        self.assertEqual(sorted(os.walk(self.root)), before)

    def test_text_reaches_the_page_raw_and_is_escaped_there(self):
        write(self.root, "DECISIONI.md", "- <img src=x onerror=alert(1)> chosen\n")
        state = json.loads(self.call("/api/state")[1])
        self.assertEqual(state["decisionRows"][0]["text"], "<img src=x onerror=alert(1)> chosen")  # JSON, not HTML


class Background(unittest.TestCase):
    """--ensure starts one panel per project and finds it again; --stop ends it."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        write(self.root, "GAME_TASKS.md", REGISTRY)

    def tearDown(self):
        panel.stop(self.root)

    def test_the_background_panel_writes_nothing_in_the_skill(self):
        with mock.patch.object(panel.subprocess, "Popen") as started, self.assertRaises(SystemExit):
            panel.ensure(self.root, wait=0)                          # nobody answers: only the call matters here
        self.assertEqual(started.call_args.kwargs["env"].get("PYTHONDONTWRITEBYTECODE"), "1")

    def test_ensure_is_idempotent_and_stop_ends_it(self):
        url, started = panel.ensure(self.root)
        self.assertTrue(started)
        self.assertRegex(url, r"^http://127\.0\.0\.1:\d+/$")
        self.assertEqual(panel.ensure(self.root), (url, False))      # second call: same panel, nothing started
        other = tempfile.mkdtemp()
        write(other, "GAME_TASKS.md", REGISTRY)
        self.assertIsNone(panel.running(other))                      # a panel answers only for its own project
        with urllib.request.urlopen(url + "api/state", timeout=5) as r:
            self.assertEqual(json.load(r)["summary"]["total"], 7)
        self.assertTrue(panel.stop(self.root))
        for _ in range(50):
            if panel.running(self.root) is None:
                break
            time.sleep(0.1)
        self.assertIsNone(panel.running(self.root))
        self.assertFalse(panel.stop(self.root))

    def test_stale_record_is_not_trusted(self):
        write(self.root, ".gds/panel.json", json.dumps({"pid": 1, "port": 1, "url": "http://127.0.0.1:1/"}))
        self.assertIsNone(panel.running(self.root))
        self.assertFalse(panel.stop(self.root))                      # a dead record never kills pid 1


class Page(unittest.TestCase):
    def setUp(self):
        with open(panel.PAGE, encoding="utf-8") as f:
            self.page = f.read()

    def test_page_has_placeholder_only(self):
        self.assertIn("__TOKEN__", self.page)
        self.assertFalse(re.search(r"https?://", self.page))  # no outside request of any kind

    def test_theme_and_language_without_flash(self):
        head = self.page[:self.page.index("<style>")]
        self.assertIn("localStorage.getItem('panel-theme')", head)  # applied before the CSS and the body: no flash
        self.assertIn("localStorage.getItem('panel-lang')", head)
        for needle in (":root[data-theme=light]", "data-theme-toggle", "data-lang"):
            self.assertIn(needle, self.page)

    def test_escape_helper_and_single_sink(self):
        self.assertIn("const h=v=>String(v==null?'':v).replace(/[&<>\"']/g", self.page)
        self.assertEqual(len(re.findall(r"\.innerHTML\s*=", self.page)), 1)  # one render sink, fed through h()
        self.assertNotIn("eval(", self.page)
        self.assertNotIn("document.write", self.page)

    def test_polling_is_adaptive_and_cheap(self):
        self.assertIn("FAST=15000,SLOW=60000", self.page)
        self.assertIn("fetch('/api/sig')", self.page)
        self.assertNotIn("setInterval(load", self.page)

    def test_sections_old_links_and_status_icons(self):
        for needle in ("SECTIONS=['home','choices','pictures','game','details']", "waiting:'choices'", "overview:'home'", "done:['ok','✓'",
                       "active:['run','◐'", "open:['todo','○'", "blocked:['blk','⚠'", "Notification.requestPermission", "data-lbstep", "ArrowRight"):
            self.assertIn(needle, self.page)

    def test_superseded_fail_is_not_an_alert(self):
        self.assertIn("'FAIL, superseded by '", self.page)
        self.assertIn("g.verdict==='FAIL'&&!g.supersededBy", self.page)
        self.assertIn("Y.superseded", self.page)

    def test_every_map_and_stage_has_its_drawing(self):
        for name in sc.MAPS:
            self.assertIn("\n %s:{a:" % name, self.page)
            self.assertTrue(name == "island" or ".world.%s{" % name in self.page, name)
        for stage in sc.STAGES:
            self.assertEqual(len(re.findall(r"[{,]%s:\['" % stage, self.page)), 2, stage)   # its name and its default text

    def test_owner_loop_parts_in_page(self):
        for needle in ("function choicesPage()", "function world()", "function models()", "function gantt(", "id=\"cmpX\"", "type:'ask_answer'",
                       "type:'approve'", "type:'asset'", "type:'gdd_decide'", "type:'rerun'", "S.lan?", "S.manual.length"):
            self.assertIn(needle, self.page)


class Showcase(unittest.TestCase):
    """The first screen: recorded shot, journey and models, their fallbacks, and the owner's approve / redo."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        for n in ("look_beach.png", "g_beach.png", "ui_a.png", "ui_b.png", "model_lamp.png"):
            write(self.root, ".gds/screenshots/" + n, PNG, "wb")

    def tearDown(self):
        self.tmp.cleanup()

    def show(self):
        return panel.build_state(self.root)["show"]

    def test_empty_project_starts_at_the_idea(self):
        with tempfile.TemporaryDirectory() as empty:
            s = panel.build_state(empty)["show"]
            self.assertEqual((s["shot"], s["before"], s["assets"], s["map"]), (None, None, [], "island"))
            self.assertEqual([x["status"] for x in s["stages"]], ["active", "todo", "todo", "todo", "todo"])

    def test_old_project_gets_a_journey_and_a_shot_without_a_record(self):
        write(self.root, "GAME_TASKS.md", REGISTRY)
        write(self.root, "GDD.md", "# GDD: Lantern Isle\n")
        now = time.time()
        for i, n in enumerate(("g_beach.png", "look_beach.png", "model_lamp.png", "ui_a.png", "ui_b.png")):
            os.utime(os.path.join(self.root, ".gds", "screenshots", n), (now - 100 + i, now - 100 + i))
        s = self.show()
        self.assertEqual(s["title"], "Lantern Isle")
        self.assertEqual([x["status"] for x in s["stages"]], ["done", "skipped", "active", "todo", "todo"])
        self.assertTrue(all(x["inferred"] for x in s["stages"]))
        self.assertEqual(s["shot"]["p"], ".gds/screenshots/model_lamp.png")         # the newest one that is not a menu
        os.utime(os.path.join(self.root, ".gds", "screenshots", "look_beach.png"), (now, now))
        s = self.show()
        self.assertEqual((s["shot"]["p"], s["before"]["p"]), (".gds/screenshots/look_beach.png", ".gds/screenshots/g_beach.png"))

    def test_record_wins_and_the_signature_notices(self):
        before = panel.signature(self.root)
        sc.set_shot(self.root, ".gds/screenshots/look_beach.png", "The beach", ".gds/screenshots/g_beach.png")
        sc.set_stage(self.root, "idea", "done", "Light is the weapon")
        sc.set_stage(self.root, "idea", "done", path=".gds/screenshots/ui_a.png")   # the text stays
        sc.set_map(self.root, "night")
        self.assertNotEqual(before, panel.signature(self.root))
        s = self.show()
        self.assertEqual((s["caption"], s["before"]["p"], s["map"]), ("The beach", ".gds/screenshots/g_beach.png", "night"))
        self.assertEqual((s["stages"][0]["text"], s["stages"][0]["picture"]["p"]), ("Light is the weapon", ".gds/screenshots/ui_a.png"))
        self.assertEqual(s["stages"][2]["status"], "todo")                          # nothing is guessed once a record exists

    def test_only_pictures_the_panel_can_serve(self):
        write(self.root, "secret.png", PNG, "wb")
        for bad in ("secret.png", ".gds/screenshots/../../secret.png", ".gds/screenshots/missing.png", ".gds/screenshots/notes.txt"):
            with self.assertRaises(ValueError):
                sc.set_shot(self.root, bad)
            with self.assertRaises(ValueError):
                panel.ask(self.root, "Which?", ["A"], images=[bad])
        write(self.root, ".gds/showcase.json", json.dumps({"shot": {"image": "../secret.png"}, "assets": {"x": {"image": "secret.png"}}, "stages": []}))
        s = self.show()                                                             # a hand-edited record cannot open another folder
        self.assertNotEqual((s["shot"] or {}).get("p"), "../secret.png")
        self.assertIsNone(s["assets"][0]["picture"])

    def test_question_with_a_picture_for_each_choice(self):
        with self.assertRaises(ValueError):
            panel.ask(self.root, "Which?", ["A", "B"], images=[".gds/screenshots/ui_a.png"])
        panel.ask(self.root, "Which?", ["A", "B"], images=[".gds/screenshots/ui_a.png", ".gds/screenshots/ui_b.png"])
        item = panel.build_state(self.root)["waiting"]["items"][0]
        self.assertEqual([i["p"] for i in item["images"]], [".gds/screenshots/ui_a.png", ".gds/screenshots/ui_b.png"])

    def test_owner_approves_or_sends_back_a_model(self):
        with self.assertRaises(ValueError):
            sc.set_asset(self.root, "lamp", "review")                               # nothing to look at yet
        sc.set_asset(self.root, "lamp", "review", "Lamp", ".gds/screenshots/model_lamp.png")
        self.assertEqual([(w["kind"], w["id"]) for w in panel.build_state(self.root)["waiting"]["items"]], [("asset", "lamp")])
        send = lambda **b: panel.validate_command(self.root, dict(b, type="asset"))
        self.assertIsNone(send(id="lamp", decision="approve")[0])                   # not listening
        panel.touch_heartbeat(self.root)
        self.assertIsNone(send(id="lamp", decision="maybe")[0])
        self.assertIsNone(send(id="other", decision="approve")[0])
        command = send(id="lamp", decision="redo", note=" darker ")[0]
        self.assertEqual((command["asset"], command["decision"], command["note"]), ("lamp", "redo", "darker"))
        panel.apply_drained(self.root, command)
        a = self.show()["assets"][0]
        self.assertEqual((a["status"], a["note"], a["name"]), ("redo", "darker", "Lamp"))
        self.assertIsNone(send(id="lamp", decision="approve")[0])                   # no longer waiting

    def test_a_label_and_a_name_are_not_cut(self):
        self.assertEqual(panel.short_title("Verb: grapple"), "Verb: grapple")
        self.assertEqual(panel.short_title("First thing: long tail"), "First thing")


PACE = """| ID | Fase | Descrizione | Spec | Evidenza | Dipende | Ed | Stato | Inizio | Durata | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| TASK-001 | core | A | s | | - | x | [x] | 09:00 | 40 min | |
| TASK-002 | core | B | s | | - | x | [x] | 09:10 | 20 min | |
| TASK-003 | ui | C | s | | - | x | [x] | 09:45 | 30 min | |
| TASK-004 | ui | D | s | | - | x | [/] | 10:20 | | |
| TASK-005 | core | E | s | | - | x | [ ] | | | |
| TASK-006 | art | F | s | | - | x | [!] | | | no licence |
"""


class OwnerLoop(unittest.TestCase):
    """Estimate, timeline, questions from --ask, launch and GDD proposals, run again, LAN access."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        write(self.root, "GAME_TASKS.md", PACE)
        write(self.root, "GDD.md", "---\nparallel: 2\n---\n")
        self.rows = panel.parse_rows(PACE)

    def tearDown(self):
        self.tmp.cleanup()

    def test_estimate_from_durations(self):
        e = panel.estimate(self.root, self.rows)
        # median 30; E open costs 30, D running costs half (15); F blocked left out; 2 at once
        self.assertEqual((e["ok"], e["median"], e["open"], e["blocked"], e["parallel"], e["workMinutes"], e["wallMinutes"]), (True, 30, 2, 1, 2, 45, 22))
        self.assertNotIn("eta", e)                       # no clock time: the state stays the same while the files do
        write(self.root, "GAME_TASKS.md", PACE.replace("40 min", "").replace("20 min", ""))
        self.assertFalse(panel.estimate(self.root, panel.parse_rows(PACE.replace("40 min", "").replace("20 min", "")))["ok"])

    def test_timeline_from_journal_and_registry(self):
        now = time.time()
        iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(t))
        lines = [("TASK-001", now - 7200, "[/]"), ("TASK-001", now - 5400, "[x]"), ("TASK-006", now - 5000, "[/]"), ("TASK-006", now - 4000, "[!]"),
                 ("TASK-004", now - 600, "[/]"), ("TASK-002", now - 90000, "[/]"), ("TASK-002", now - 89000, "[x]")]
        write(self.root, panel.JOURNAL, "".join(json.dumps({"ts": iso(t), "id": i, "to": to}) + "\n" for i, t, to in lines) + "not json\n")
        tl = panel.timeline_bars(self.root, self.rows, now=now)
        self.assertEqual(tl["source"], "journal")
        self.assertEqual([(b["id"], b["end"]) for b in tl["bars"]], [("001", "done"), ("006", "blocked"), ("004", "running")])   # older than 24 h left out
        self.assertEqual((tl["bars"][0]["min"], tl["bars"][2]["b"], tl["bars"][2]["min"]), (30, None, None))
        os.remove(os.path.join(self.root, panel.JOURNAL))
        noon = panel.midnight(now) + 18 * 3600            # a fixed hour: the rows say 9-12, the test must pass after midnight too
        os.utime(panel.gp.read_path(self.root, "GAME_TASKS.md"), (noon, noon))
        tl = panel.timeline_bars(self.root, self.rows, now=noon)
        self.assertEqual(tl["source"], "registry")       # registry written today: Inizio + Durata
        self.assertEqual({b["id"]: b["end"] for b in tl["bars"]}, {"001": "done", "002": "done", "003": "done", "004": "running"})

    def test_questions_ask_answer_and_drain(self):
        qid = panel.ask(self.root, " Pixel or flat? ", ["Pixel", "Flat", " "], task="004")
        q = panel.questions(self.root)
        self.assertEqual((q[0]["id"], q[0]["question"], q[0]["options"], q[0]["task"]), (qid, "Pixel or flat?", ["Pixel", "Flat"], "004"))
        self.assertIsNone(panel.validate_command(self.root, {"type": "ask_answer", "id": qid, "text": "Flat"})[0])   # not listening
        panel.touch_heartbeat(self.root)
        cmd, err = panel.validate_command(self.root, {"type": "ask_answer", "id": qid, "text": "Flat"})
        self.assertEqual((cmd["question_id"], cmd["text"], cmd["task"]), (qid, "Flat", "004"))
        panel.enqueue(self.root, cmd)
        self.assertEqual(json.loads(panel.drain(self.root)[0])["question_id"], qid)   # the queue's own id does not overwrite it
        self.assertEqual(panel.validate_command(self.root, {"type": "ask_answer", "id": "Q-nope", "text": "x"})[1], "unknown question or empty answer")
        panel.mark_answered(self.root, [qid])
        self.assertEqual(panel.questions(self.root), [])
        w = panel.waiting(self.root, panel.tasks(self.root), [])
        self.assertEqual([x["kind"] for x in w["items"]], [])

    def test_proposals_gdd_and_rerun(self):
        panel.touch_heartbeat(self.root)
        write(self.root, "launch/TODO.md", "- [ ] 🤖 **Shorter tutorial** — P-w01-2 from wave 1\n- [ ] 🤖 Done one P-w01-3 — ok del proprietario 2026-11-07\n"
                                           "- [x] 🤖 Old P-w01-1\n- [ ] 👤 Pick the price\n")
        write(self.root, "launch/_raw/gdd_review.json", json.dumps({"dial": {"level": 1}, "proposals": [
            {"id": "P-GDD-1", "title": "Hook", "level": 1, "status": "da_decidere"}, {"id": "P-GDD-2", "title": "Loop", "level": 2},
            {"id": "P-GDD-3", "title": "Old", "level": 1, "status": "accettata"}]}))
        write(self.root, "docs/gates/g2.md", "# Gate two\nstatus: FAIL\n")
        self.assertEqual([p["id"] for p in panel.launch_proposals(self.root)], ["P-w01-2"])
        self.assertEqual([(p["id"], p["aboveDial"]) for p in panel.gdd_proposals(self.root)], [("P-GDD-1", False), ("P-GDD-2", True)])
        v = lambda body: panel.validate_command(self.root, body)
        self.assertEqual(v({"type": "approve", "id": "P-w01-2", "decision": "no", "note": " later "})[0]["note"], "later")
        self.assertIsNone(v({"type": "approve", "id": "P-w01-3", "decision": "yes"})[0])
        self.assertIsNone(v({"type": "approve", "id": "P-w01-2", "decision": "maybe"})[0])
        self.assertEqual(v({"type": "gdd_decide", "id": "P-GDD-1", "status": "accettata"})[0]["proposal"], "P-GDD-1")
        self.assertEqual(v({"type": "gdd_decide", "id": "P-GDD-2", "status": "accettata"})[1], "this proposal is above the level you chose")
        self.assertEqual(v({"type": "gdd_decide", "id": "P-GDD-2", "status": "rifiutata"})[0]["status"], "rifiutata")
        self.assertEqual(v({"type": "rerun", "kind": "task", "id": "006", "note": "free rig"})[0]["ref"], "006")
        self.assertEqual(v({"type": "rerun", "kind": "gate", "id": "g2.md"})[0]["title"], "Gate two")
        self.assertIsNone(v({"type": "rerun", "kind": "task", "id": "005"})[0])          # not blocked
        self.assertEqual(v({"type": "rerun", "kind": "task", "id": "006", "note": "x" * 2001})[1], "note too long")
        info = panel.launch(self.root)
        self.assertEqual((info["openRobot"], info["openOwner"]), (2, 1))

    def test_lan_needs_the_key_off_loopback(self):
        server = panel.make_server(self.root, 0, lan=True)
        try:
            H = server.RequestHandlerClass
            self.assertTrue(H.access and len(H.access) >= 16)
            self.assertIn("?k=" + H.access, panel.LAN[os.path.abspath(self.root)])
            self.assertEqual(server.server_address[0], "0.0.0.0")
        finally:
            server.server_close()
            panel.LAN.clear()

    def test_manual_rows_never_raise(self):
        self.assertIsInstance(panel.manual_rows(self.root), list)


if __name__ == "__main__":
    unittest.main()
