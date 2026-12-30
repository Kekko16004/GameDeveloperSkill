#!/usr/bin/env python3
"""Tests of render_check.py and of its scene: the player is a stand-in, so every kind of false proof can be made on purpose.
  python scripts/tests/test_render_check.py [-v]"""
import contextlib
import importlib.util
import io
import json
import math
import os
import re
import struct
import sys
import tempfile
import time
import unittest
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import render_check as rc  # noqa: E402
import render_scene as scene  # noqa: E402

W, H = 24, 16
PIL = importlib.util.find_spec("PIL") is not None


def picture(path, tone):
    """A small picture with enough greys not to look empty; tone moves all of it."""
    rc.write_png(path, W, H, bytes(min(255, (x * 9 + y * 3 + tone) & 255) for y in range(H) for x in range(W) for _ in range(3)))


class Player:
    """What the engine would do: draws the pictures of the config and answers with the facts of the declared path. `lies` bends it."""

    def __init__(self, plan, lies=None, software=True):
        self.cases, self.lies, self.software = {c["id"]: c for c in plan["cases"]}, lies or {}, software

    def __call__(self, engine, project, cfg, size, log, timeout, prefix=()):
        name = cfg["dump"][:-5]
        cid, tag = name.split("_", 1)
        case, side = self.cases[cid], "b" if tag == "B" else "a"
        if self.lies.get("crash") == cid:
            raise rc.Bad("scena non pronta al fotogramma 8")
        want = {k: (5 if isinstance(v, str) and v.startswith(">") else v) for k, v in case["expect"].get(side, {}).items()}
        want.update({"switch:" + k: bool(v) and self.lies.get("switch") != cid for k, v in cfg["switches"].items()})
        tone = 60 if side == "b" else 0
        if self.lies.get("equal") == cid:
            tone = 0
        if self.lies.get("noise") == cid:
            tone = {"A": 0, "B": 3, "A2": 3}.get(tag, 0)
        if self.lies.get("faint") == cid and side == "b":
            tone = 5
        if self.lies.get("path") == cid and side == "b":
            want = {k: False for k in want}
        for i, n in enumerate(cfg["shots"].values()):
            if not (self.lies.get("still") == cid and "_f" in n):
                picture(os.path.join(cfg["out"], n), tone + i)
        shots = [n for n in cfg["shots"].values() if os.path.exists(os.path.join(cfg["out"], n))]
        with open(os.path.join(cfg["out"], cfg["dump"]), "w", encoding="utf-8") as f:
            f.write("setting\tkey=exposure\tvalue=%s\n" % (2 if self.lies.get("exposure") == cid and side == "b" else 1))
            for k, v in cfg["lighting"].items():
                f.write("setting\tkey=%s\tvalue=%s\n" % (k, json.dumps(v)))
        ms = [] if not cfg["time"] else [10.0 + (1.5 if side == "b" else 0) + (4 if i % 10 == 0 else 0) for i in range(cfg["time"])]
        return {"shots": {n: dict(want, quality="High", frame=0) for n in shots}, "ms": ms, "renderer": "test", "software": self.software, "done": True}


class Flow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.keep = rc.play, scene.write, rc.board
        if not PIL:
            rc.board = lambda cases, out, cell=480: picture(out, 0)
        scene.write = self.small

    def tearDown(self):
        rc.play, scene.write, rc.board = self.keep
        self.tmp.cleanup()

    @staticmethod
    def small(folder):
        os.makedirs(os.path.join(folder, "Content", "Levels"))
        os.makedirs(os.path.join(folder, "Content", "Scripts"))
        with open(os.path.join(folder, *scene.LEVEL.split("/")), "w", encoding="utf-8") as f:
            f.write("return %s\n" % scene.lua(scene.level()))

    def do(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = rc.main(["--dir", self.d, *args])
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 1, "one JSON line per command")
        return code, json.loads(lines[0])

    def drawn(self, software=True, extra=(), **lies):
        self.assertEqual(self.do("init")[0], 0)
        rc.play = Player(rc.builtin_plan(), lies, software)
        return self.do("run", *extra)

    def judge(self, cid, state="verificato", *more):
        return self.do("judge", cid, "--state", state, "--note", "in A manca il contributo, in B si vede bene", *more)

    def report(self):
        with open(os.path.join(self.d, rc.REPORT), encoding="utf-8") as f:
            return f.read()

    def rewrite(self, change):
        text = self.report()
        self.assertNotEqual(change(text), text)
        with open(os.path.join(self.d, rc.REPORT), "w", encoding="utf-8") as f:
            f.write(change(text))

    # ------------------------------------------------------------------------- the honest way
    def test_twelve_cases_judged_and_reported(self):
        code, out = self.drawn()
        self.assertEqual((code, len(out["done"])), (0, 12))
        for cid in rc.IDS[:-1]:
            self.assertEqual(self.judge(cid)[0], 0, cid)
        self.assertEqual(self.judge("12", "parziale", "--limit", "a strip of 16 slices", "--gap", "G1")[0], 0)
        code, out = self.do("report")
        self.assertEqual((code, out["states"]["verificato"], out["states"]["parziale"]), (0, 11, 1))
        self.assertEqual(self.do("check"), (0, {"ok": True, "rows": 12, "states": {"verificato": 11, "parziale": 1, "non supportato": 0, "non verificato": 0}}))
        rows = [l for l in self.report().splitlines() if re.match(r"\| \d\d \|", l)]
        self.assertEqual(len(rows), 12)
        self.assertTrue(all("| N/D |" in r for r in rows))                      # a software renderer has no cost
        if PIL:
            self.assertEqual(rc.read_png(os.path.join(self.d, rc.BOARD))[0], 2 * (3 * 480 + 16) + 3 * 28)

    def test_an_untouched_report_has_twelve_rows_and_no_claims(self):
        self.drawn()
        self.do("report")
        self.assertEqual(self.do("check")[1]["states"]["non verificato"], 12)

    def test_the_cost_is_two_numbers_and_only_from_a_card(self):
        self.drawn(software=False, extra=("--time", "300", "--only", "04"))
        s = rc.load(self.d)
        self.assertEqual(s["cases"]["04"]["cost"], {"median_ms": 1.5, "p95_ms": 1.5, "frames": 300})
        self.assertEqual(rc.cost([1] * 300, [2] * 300, True), "N/D")
        self.assertEqual(rc.cost([1] * 20, [2] * 20, False), "N/D")             # too few frames is not a measure

    # ------------------------------------------------------------------------- false proofs
    def refused(self, cid, words):
        code, out = self.judge(cid)
        self.assertEqual((code, out["ok"]), (1, False))
        self.assertIn(words, out["error"])

    def test_a_case_that_never_ran_cannot_be_verified(self):
        self.do("init")
        self.refused("04", "mai eseguito")

    def test_equal_pictures(self):
        self.drawn(equal="04")
        self.refused("04", "stessa immagine")

    def test_a_difference_no_larger_than_the_noise(self):
        self.drawn(noise="05")
        self.refused("05", "quanto due prove uguali")

    def test_a_difference_that_only_a_meter_sees(self):
        self.drawn(faint="04")
        self.assertGreater(rc.load(self.d)["cases"]["04"]["diff"]["mean"], 4)
        self.refused("04", "si misura ma non si vede")

    def test_grain_is_not_a_visible_difference(self):
        a, b = os.path.join(self.d, "a.png"), os.path.join(self.d, "b.png")
        rc.write_png(a, W, H, bytes([100]) * (W * H * 3))
        rc.write_png(b, W, H, bytes(100 + (20 if (i // 3 + i // 3 // W) % 2 else -20) for i in range(W * H * 3)))
        d = rc.compare(a, b, os.path.join(self.d, "map.png"))
        self.assertEqual((d["mean"], d["share"], d["visible"]), (20, 1, 0))
        self.assertEqual(rc.read_png(os.path.join(self.d, "map.png"))[:2], (W, H))

    def test_another_path_in_the_player(self):
        code, out = self.drawn(path="06")
        self.assertIn("attention", next(x for x in out["done"] if x["id"] == "06"))
        self.refused("06", "percorso diverso dal dichiarato")

    def test_a_switch_that_was_asked_and_did_not_take(self):
        self.drawn(switch="02")
        self.refused("02", "switch:NC_TAA_STEADY_EDGES = false, dichiarato true")
        self.judge("03")
        self.do("report")
        rows = [l for l in self.report().splitlines() if re.match(r"\| \d\d \|", l)]
        self.assertTrue(all("in A e B: NC_TAA_FIXED_SAMPLE = 0, NC_TAA_STEADY_EDGES = 1" in r for r in rows))    # the control used is in every row

    def test_something_else_changed_too(self):
        self.drawn(exposure="10")
        self.refused("10", "non cambia solo il contributo: setting exposure")

    def test_a_movement_without_its_sequence(self):
        self.do("init")
        plan = rc.builtin_plan()
        rc.play = Player(plan)
        s = rc.load(self.d)
        next(c for c in s["plan"]["cases"] if c["id"] == "11")["series"] = {"count": 1, "stride": 4}
        rc.save(self.d, s)
        self.do("run", "--only", "11")
        self.refused("11", "manca la sequenza")

    def test_a_crash_is_one_failed_case_not_the_end(self):
        code, out = self.drawn(crash="07")
        self.assertEqual((code, len(out["done"]), out["failed"][0]["id"]), (1, 11, "07"))
        self.refused("07", "scena non pronta")
        self.assertEqual(self.judge("07", "non supportato", "--limit", "the scene never loads")[0], 0)

    def test_a_picture_changed_or_lost_after_the_judgement(self):
        self.drawn()
        self.judge("04")
        self.do("report")
        self.assertEqual(self.do("check")[0], 0)
        p = os.path.join(self.d, "foto", "04_B.png")
        picture(p, 99)
        self.assertIn("non è più l'immagine disegnata", self.do("check")[1]["error"])
        os.remove(p)
        self.assertIn("manca la prova 04_B.png", self.do("check")[1]["error"])

    def test_new_pictures_lose_the_old_judgement(self):
        self.drawn()
        self.judge("04")
        self.do("run", "--only", "04")
        self.assertIn("verdict", rc.load(self.d)["cases"]["04"])                # the same bytes: still the same proof
        rc.play = Player(rc.builtin_plan(), {"noise": "04"})
        self.do("run", "--only", "04")
        self.assertNotIn("verdict", rc.load(self.d)["cases"]["04"])

    def test_a_repeat_changes_the_noise_and_nothing_else(self):
        self.drawn()
        self.judge("04")
        before = rc.load(self.d)["cases"]["04"]
        rc.play = Player(rc.builtin_plan(), {"noise": "04"})                    # it would draw another B: a repeat never asks for it
        self.assertEqual(self.do("run", "--only", "04", "--repeat")[0], 0)
        after = rc.load(self.d)["cases"]["04"]
        self.assertEqual({k: after[k] for k in ("diff", "verdict")}, {k: before[k] for k in ("diff", "verdict")})
        self.assertEqual((before["noise"]["mean"], after["noise"]["mean"]), (0, 3))
        rc.play = Player(rc.builtin_plan(), {"crash": "04"})
        self.assertEqual(self.do("run", "--only", "04", "--repeat")[0], 1)
        self.assertIn("verdict", rc.load(self.d)["cases"]["04"])                # a repeat that failed leaves the pair alone
        picture(os.path.join(self.d, "foto", "04_A.png"), 9)
        self.assertIn("non è più la foto", self.do("run", "--only", "04", "--repeat")[1]["failed"][0]["error"])

    def test_a_case_judged_before_it_is_drawn(self):
        self.do("init")
        rc.play = Player(rc.builtin_plan())
        self.do("run", "--only", "04")
        self.assertEqual(self.do("judge", "05", "--state", "non verificato", "--note", "la coppia finale non è ancora stata scattata", "--limit", "manca la coppia")[0], 0)
        self.assertIn("mai eseguito", self.judge("05")[1]["error"])
        self.assertEqual(self.do("report")[0], 0)
        self.assertEqual(self.do("check")[1]["states"]["non verificato"], 12)
        self.assertIn("non ha ancora la coppia", self.do("run", "--only", "05", "--repeat")[1]["failed"][0]["error"])

    def test_the_board_never_writes_a_letter_its_font_lacks(self):
        class Poor:
            load_default = staticmethod(lambda size: size)

            @staticmethod
            def truetype(name, size):
                raise OSError(name)
        self.assertEqual(rc.lettering(Poor)[1]("rugosit\u00e0, pi\u00f9 fredda"), "rugosita', piu' fredda")

    def test_a_repeat_needs_a_pair(self):
        self.do("init")
        rc.play = Player(rc.builtin_plan())
        self.assertIn("non ha ancora la coppia", self.do("run", "--only", "04", "--repeat")[1]["failed"][0]["error"])

    def test_a_judgement_given_while_another_case_is_drawn_is_kept(self):
        self.drawn()
        player = rc.play

        def slow(*args):
            if "05_A.png" in str(args[2]):
                s = rc.load(self.d)
                s["cases"]["04"]["verdict"] = {"state": "verificato", "note": "x", "limit": "y"}
                rc.save(self.d, s)
            return player(*args)
        rc.play = slow
        self.do("run", "--only", "05")
        self.assertEqual(rc.load(self.d)["cases"]["04"]["verdict"]["state"], "verificato")

    # ------------------------------------------------------------------------- a report that was touched
    def test_a_missing_a_double_and_an_invented_row(self):
        self.drawn()
        self.do("report")
        whole = self.report()
        self.rewrite(lambda t: re.sub(r"\| 07 \|.*\n", "", t))
        self.assertIn("manca 07", self.do("check")[1]["error"])
        for bad in (whole + re.search(r"\| 07 \|.*\n", whole).group(), whole + "| 13 | x |\n"):
            with open(os.path.join(self.d, rc.REPORT), "w", encoding="utf-8") as f:
                f.write(bad)
            self.assertIn("esattamente dodici righe", self.do("check")[1]["error"])

    def test_a_state_written_by_hand(self):
        self.drawn()
        self.do("report")
        self.rewrite(lambda t: t.replace("| non verificato |", "| verificato |", 1))
        self.assertIn("la riga non corrisponde alle prove (Stato)", self.do("check")[1]["error"])
        self.do("report")
        self.rewrite(lambda t: t.replace("| non verificato |", "| perfetto |", 1))
        self.assertIn("stato «perfetto» sconosciuto", self.do("check")[1]["error"])

    def test_a_judgement_needs_words_and_a_reason(self):
        self.drawn()
        self.assertIn("--note", self.do("judge", "04", "--state", "verificato", "--note", "ok")[1]["error"])
        self.assertIn("--limit", self.judge("04", "parziale")[1]["error"])

    # ------------------------------------------------------------------------- the plan of another game
    def test_a_plan_with_holes(self):
        def bad(change, words):
            plan = json.loads(json.dumps(rc.builtin_plan()))
            change(plan)
            with self.assertRaises(rc.Bad) as e:
                rc.check_plan(plan)
            self.assertIn(words, str(e.exception))
        bad(lambda p: p["cases"].pop(), "dodici casi")
        bad(lambda p: p["cases"].__setitem__(1, p["cases"][0]), "dodici casi")
        bad(lambda p: p["cases"][3].update(b=p["cases"][3]["a"]), "A e B sono uguali")
        bad(lambda p: p["cases"][5].pop("series"), "sequenza")
        bad(lambda p: p["cases"][0].update(expect={"a": {}}), "expect")
        bad(lambda p: p["cases"][0].update(camera=[0, 1, 2]), "camera")
        bad(lambda p: p.pop("base"), "base")
        bad(lambda p: p.update(switches={"NC_TAA_FIXED_SAMPLE": "off"}), "valore 0 o 1")     # the engine reads a word as 0
        bad(lambda p: p["cases"][1]["b"].update(switches={"TAA": 1}), "nome NC_")

    def test_another_game_is_copied_never_touched(self):
        with tempfile.TemporaryDirectory() as game:
            for rel in ("Content/Levels/Tetto.nclevel", "Content/Scripts/hero.lua", ".gds/direction.json", "Saved/x.log", "main.lua"):
                os.makedirs(os.path.dirname(os.path.join(game, rel)), exist_ok=True)
                with open(os.path.join(game, rel), "w", encoding="utf-8") as f:
                    f.write("x")
            plan = os.path.join(self.d, "plan.json")
            with open(plan, "w", encoding="utf-8") as f:
                json.dump(rc.builtin_plan(), f)
            self.assertIn("--from e --plan", self.do("init", "--from", game)[1]["error"])
            self.assertEqual(self.do("init", "--from", game, "--plan", plan)[0], 0)
            copy = os.path.join(self.d, "progetto")
            self.assertTrue(os.path.exists(os.path.join(copy, "Content", "Scripts", "hero.lua")))
            self.assertFalse(os.path.exists(os.path.join(copy, ".gds")) or os.path.exists(os.path.join(copy, "Saved")))
            with open(os.path.join(game, "main.lua"), encoding="utf-8") as f:
                self.assertEqual(f.read(), "x")
            self.assertIn("esiste già", self.do("init")[1]["error"])


class RealRunner(unittest.TestCase):
    """play() against a small shell script in place of the engine's own."""
    def play(self, body, timeout=20, prefix=()):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "tools", "build"))
            os.makedirs(os.path.join(d, "p", "Content", "Scripts"))
            with open(os.path.join(d, "tools", "build", "linux-player.sh"), "w", encoding="utf-8") as f:
                f.write("cd '%s'\n%s\n" % (d, body))
            picture(os.path.join(d, "04_A.png"), 0)                             # an old picture of a run before this one
            cfg = rc.side_config(rc.builtin_plan(), rc.builtin_plan()["cases"][3], "a", d, "A")
            return rc.play(d, os.path.join(d, "p"), cfg, "64x64", os.path.join(d, "log.txt"), timeout, prefix)

    def fails(self, body, words):
        with self.assertRaises(rc.Bad) as e:
            self.play(body)
        self.assertIn(words, str(e.exception))

    @unittest.skipIf(os.name == "nt", "sh")
    def test_what_the_player_says_is_believed_only_with_its_picture(self):
        done = """echo '{"done":true}' >> 04_A.jsonl"""
        self.fails("exit 3", "codice 3")
        self.fails("""echo '{"error":"scena non pronta al fotogramma 8"}' > 04_A.jsonl""", "scena non pronta")
        self.fails("""echo '{"shot":"04_A.png","stats":{}}' > 04_A.jsonl; """ + done, "manca 04_A.png")      # the old picture was removed first
        ok = self.play("""echo "[nc] software rasterizer: llvmpipe (x) draws on the processor"; echo png > 04_A.png
                          echo '{"shot":"04_A.png","stats":{"ssao":false}}' > 04_A.jsonl; """ + done)
        self.assertEqual((ok["software"], ok["renderer"], ok["shots"]["04_A.png"]), (True, "llvmpipe (x)", {"ssao": False}))

    @unittest.skipIf(os.name == "nt", "sh")
    def test_the_switches_reach_the_player_as_numbers(self):
        ok = self.play("""echo png > 04_A.png; echo "{\\"shot\\":\\"04_A.png\\",\\"stats\\":{\\"env\\":\\"$NC_TAA_FIXED_SAMPLE$NC_TAA_STEADY_EDGES\\"}}" > 04_A.jsonl
                          echo '{"done":true}' >> 04_A.jsonl""")
        self.assertEqual(ok["shots"]["04_A.png"], {"env": "01"})

    @unittest.skipIf(os.name == "nt", "sh")
    def test_a_queue_goes_before_every_run(self):
        ok = self.play("""echo png > 04_A.png; echo "{\\"shot\\":\\"04_A.png\\",\\"stats\\":{\\"turn\\":\\"$TURN\\"}}" > 04_A.jsonl
                          echo '{"done":true}' >> 04_A.jsonl""", prefix=("env", "TURN=2"))
        self.assertEqual(ok["shots"]["04_A.png"], {"turn": "2"})

    @unittest.skipIf(os.name == "nt", "sh")
    def test_a_timeout_takes_the_player_with_it(self):
        with tempfile.TemporaryDirectory() as keep:
            pid = os.path.join(keep, "pid")
            with self.assertRaises(rc.Bad) as e:
                self.play("sleep 60 & echo $! > '%s'; wait" % pid, timeout=1)
            self.assertIn("non ha finito in 1 s", str(e.exception))
            with open(pid, encoding="utf-8") as f:
                child = int(f.read())
            for _ in range(50):
                try:
                    with open("/proc/%d/stat" % child, encoding="utf-8") as f:
                        gone = f.read().rsplit(")", 1)[1].split()[0] == "Z"
                except OSError:
                    gone = True
                if gone:
                    break
                time.sleep(0.1)
            self.assertTrue(gone or not os.path.isdir("/proc"), "the child of the shell is still running")

    def test_no_engine(self):
        with self.assertRaises(rc.Bad) as e:
            rc.play("/nowhere", "p", {}, "64x64", "log", 1)
        self.assertIn("--engine", str(e.exception))


class Parts(unittest.TestCase):
    def test_every_png_filter_is_read_back(self):
        w, h = 7, 5
        rows = [bytes((x * 31 + y * 17 + c * 5) & 255 for x in range(w) for c in range(3)) for y in range(h)]
        raw = b""
        for y, row in enumerate(rows):
            up = rows[y - 1] if y else bytes(w * 3)
            left = lambda i: row[i - 3] if i >= 3 else 0
            corner = lambda i: up[i - 3] if i >= 3 else 0

            def paeth(i):
                a, b, c = left(i), up[i], corner(i)
                p = a + b - c
                return min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]
            guess = [lambda i: 0, left, lambda i: up[i], lambda i: (left(i) + up[i]) // 2, paeth][y]
            raw += bytes([y]) + bytes((row[i] - guess(i)) & 255 for i in range(w * 3))
        chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.png")
            with open(p, "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
            self.assertEqual(rc.read_png(p), (w, h, b"".join(rows)))

    def test_the_built_in_plan_is_whole_and_names_real_things(self):
        plan = rc.check_plan(rc.builtin_plan())
        names = {e["name"] for e in scene.level()["entities"]}
        for c in plan["cases"]:
            used = set(c.get("hide", [])) | set(c.get("moves", {})) - {"camera"}
            self.assertTrue(all(c["expect"][x]["taa"] for x in "ab"), c["id"])
            for side in [c.get("a", {}), c.get("b", {})] + list((c.get("extra") or {}).values()):
                used |= set(side.get("materials", {})) | set(side.get("water", {})) | set(side.get("show", []))
                self.assertLessEqual({m for m in side.get("materials", {}).values()}, set(scene.MATERIALS), c["id"])
            self.assertLessEqual(used, names, c["id"])
        self.assertLessEqual({e["materials"][0]["source"].split("/")[-1][:-6] for e in scene.level()["entities"] if e["type"] == "model"}, set(scene.MATERIALS))

    def test_blended_shapes_are_closed_and_have_no_steps(self):
        ball = scene.Mesh().blend(lambda p: math.sqrt(sum(c * c for c in p)) - .3, (-.4,) * 3, (.4,) * 3, .05)
        self.assertLess(max(abs(math.sqrt(sum(c * c for c in p)) - .3) for p in ball.p), 1e-3)       # on the sphere, not on the grid
        self.assertTrue(all(sum(a * b for a, b in zip(p, n)) > .299 for p, n in zip(ball.p, ball.n)))   # normals outward
        edges = {}
        for t in ball.tri:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                edges[(a, b)] = edges.get((a, b), 0) + 1
        self.assertTrue(all(n == 1 and edges.get((b, a)) == 1 for (a, b), n in edges.items()))       # closed, one side out

    def test_lua_values(self):
        self.assertEqual(scene.lua(True), "true")
        self.assertIn('"a\\"b"', scene.lua({"k": 'a"b'}))


if __name__ == "__main__":
    unittest.main()
