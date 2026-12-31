#!/usr/bin/env python3
"""Tests of asset_contract.py on the game's side: a sound contract passes, every broken one is refused with the field that is wrong.
  python scripts/tests/test_asset_contract.py [-v]"""
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, SCRIPTS)
import asset_contract as ac  # noqa: E402
import direction as dr  # noqa: E402


def glb(path, parts=("Body", "Scarf"), lift=0.0, color=0.5, clip=1.0, joints=2, clips=1, skins=1, paint=None):
    """A small real export: one triangle a part, one material a part, a skeleton and one clip `run`. `paint` puts a colour on the vertices."""
    blob, views, accessors = b"", [], []

    def put(data, component, kind, count, **more):
        nonlocal blob
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob += data + b"\0" * (-len(data) % 4)
        accessors.append(dict({"bufferView": len(views) - 1, "componentType": component, "type": kind, "count": count}, **more))
        return len(accessors) - 1
    nodes, meshes, materials = [], [], []
    for i, name in enumerate(parts):
        pos = put(struct.pack("<9f", 0, lift, i, 1, 0, i, 0, 1, i), 5126, "VEC3", 3)
        idx = put(struct.pack("<3H", 0, 1, 2), 5123, "SCALAR", 3)
        tint = {} if paint is None else {"COLOR_0": put(struct.pack("<4f", *paint, 1) * 3, 5126, "VEC4", 3)}
        materials.append({"name": "M_" + name, "pbrMetallicRoughness": {"baseColorFactor": [color, 0.2, 0.1, 1]}})
        meshes.append({"primitives": [{"attributes": {"POSITION": pos, **tint}, "indices": idx, "material": i}]})
        nodes.append({"name": name, "mesh": i})
    base = len(nodes)
    nodes += [{"name": "bone%d" % i, **({"children": [base + i + 1]} if i + 1 < joints else {})} for i in range(joints)]
    bind = put(struct.pack("<16f", 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) * joints, 5126, "MAT4", joints)
    times = put(struct.pack("<2f", 0, clip), 5126, "SCALAR", 2, min=[0], max=[clip])
    moves = put(struct.pack("<6f", 0, 0, 0, 0, clip, 0), 5126, "VEC3", 2)
    doc = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": len(blob)}], "bufferViews": views, "accessors": accessors, "nodes": nodes,
           "meshes": meshes, "materials": materials, "skins": [{"joints": list(range(base, base + joints)), "inverseBindMatrices": bind}] * skins,
           "animations": [{"name": "run", "samplers": [{"input": times, "output": moves}], "channels": [{"sampler": 0, "target": {"node": base, "path": "translation"}}]}] * clips}
    text = json.dumps(doc).encode()
    text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + blob
    with open(path, "wb") as f:
        f.write(b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body)


ASK = {"kind": "character", "identity": "a small grey cat with a coral scarf", "use": "the player, seen from behind on wet roofs",
       "cameras": [{"id": "play", "fov_deg": 55, "distance_m": 3.2, "height_px": 180}], "size_m": {"height": 0.42}, "budget": {"triangles": 1000}}


class Contract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        glb(self.path("cat.glb"))
        self.file("cat.forma", "source")
        self.file("shot.png", "picture")

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, name):
        return os.path.join(self.root, name)

    def file(self, name, content):
        with open(self.path(name), "w", encoding="utf-8") as f:
            f.write(content if isinstance(content, str) else json.dumps(content))
        return self.path(name)

    def ask(self, **change):
        return ac.request(self.root, "cat", self.file("in.json", {k: v for k, v in dict(ASK, **change).items() if v is not None}))

    def deliver(self, **facts):
        return ac.deliver(self.root, "cat", "cat.forma", "cat.glb", self.file("facts.json", facts) if facts else None)

    def seen(self, **change):
        made = ac.load(self.root, "cat", "delivery")
        h = made["export"]["sha256"]
        doc = {"export_sha256": h, "engine": "NucleonEngine test", "imported": {"parts": ["Body", "Scarf"], "clips": ["run"], "joints": 2},
               "shots": [{"camera": "play", "path": "shot.png", "artifact_sha256": h, "ok": True}]}
        return ac.receipt(self.root, "cat", self.file("seen.json", {k: v for k, v in dict(doc, **change).items() if v is not None}))

    def refused(self, words, action, *a, **k):
        with self.assertRaises(ac.Refused) as e:
            action(*a, **k)
        self.assertIn(words, str(e.exception))

    # -------------------------------------------------------------------------------- the whole way
    def test_a_sound_contract_goes_from_request_to_accepted(self):
        self.assertEqual(ac.turn(self.root, "cat")["turn"], "game-developer")
        self.ask()
        self.assertEqual(ac.turn(self.root, "cat")["turn"], "master-modeller")
        made = self.deliver(events={"run": [{"name": "step", "t": 0.5}]})
        self.assertEqual((made["cost"]["triangles"], made["cost"]["joints"], made["clips"]["run"]["seconds"]), (2, 2, 1.0))
        self.assertEqual(ac.turn(self.root, "cat")["turn"], "game-developer")
        self.assertTrue(self.seen()["accepted"])
        self.assertEqual(ac.turn(self.root, "cat")["turn"], "nobody")
        self.assertEqual(ac.check(self.root, "cat"), [])

    # -------------------------------------------------------------------------------- the request
    def test_a_request_says_what_is_wrong(self):
        self.refused("request.kind", self.ask, kind="thing")
        self.refused("request.use", self.ask, use="game")
        self.refused("request.cameras", self.ask, cameras=None)
        self.refused("fov_deg", self.ask, cameras=[{"id": "play", "fov_deg": 200, "distance_m": 3}])
        self.refused("request.size_m", self.ask, size_m={"height": -1})
        self.refused("missing expected", self.ask, defects=[{"id": "D1", "where": "left ear"}])
        self.refused("asset id", ac.request, self.root, "../cat", self.file("in.json", ASK))
        self.assertFalse(os.path.exists(self.path(".gds/contract/cat.request.json")))         # nothing half written

    def test_a_reference_must_be_a_file_of_the_project(self):
        for bad in ("../cat.glb", os.path.abspath(self.path("cat.glb")), "missing.png"):
            self.refused("request.references", self.ask, references=[{"path": bad, "role": "face"}])
        self.assertEqual(len(self.ask(references=[{"path": "shot.png", "role": "face"}])["references"][0]["sha256"]), 64)

    def test_the_revision_grows_only_when_something_changed(self):
        self.assertEqual([self.ask()["revision"], self.ask()["revision"], self.ask(size_m={"height": 0.4})["revision"]], [1, 1, 2])

    def test_an_open_decision_of_the_designer_holds_the_delivery(self):
        state = dr.new_state()
        dr.ask(state, ["look"], "Realistic or stylised?")
        dr.save(self.root, state)
        self.refused("request.topics", self.ask)
        self.assertEqual(self.ask(topics=["look"])["waiting"], ["look"])
        self.assertEqual(ac.turn(self.root, "cat")["turn"], "designer")
        self.refused("waits for the designer", self.deliver)
        dr.answer(state, "Q-001", "stylised, soft fur", "chat")
        dr.save(self.root, state)
        self.assertEqual(self.ask(topics=["look"])["waiting"], [])
        self.deliver()

    def test_the_contract_reads_a_reservation_like_direction_does(self):
        state = dr.new_state()
        dr.reserve(state, ["characters"], "la protagonista la decido io")
        dr.delegate(state, ["characters.fur"], "per il pelo fai tu")
        dr.save(self.root, state)
        for topic in ("characters.fur", "characters.face"):
            self.assertEqual(ac.decisions(self.root, [topic])["topics"][topic]["status"] == "delegated", dr.is_delegated(state, topic), topic)
        self.assertTrue(dr.is_delegated(state, "characters.fur"))

    # -------------------------------------------------------------------------------- the delivery
    def test_a_delivery_is_measured_not_declared(self):
        self.ask(budget={"triangles": 1})
        self.assertEqual(self.deliver()["over_budget"], {"triangles": [2, 1]})
        self.refused("unknown fields", self.deliver, triangles=1)
        self.refused("no clip", self.deliver, events={"walk": [{"name": "step", "t": 0}]})
        self.refused("inside the clip", self.deliver, events={"run": [{"name": "step", "t": 3}]})
        self.refused("missing or empty", self.deliver, evidence=[{"id": "V1", "path": "view.png"}])
        self.refused("nobody asked about", self.deliver, fixed=["D9"])

    def test_a_damaged_export_is_refused(self):
        with open(self.path("cat.glb"), "rb") as f:
            data = f.read()
        for bad, words in ((data[:-8], "truncated"), (b"JUNK" + data[4:], "not a glTF")):
            with open(self.path("cat.glb"), "wb") as f:
                f.write(bad)
            self.refused(words, self.deliver)

    # -------------------------------------------------------------------------------- the receipt
    def test_a_receipt_is_bound_to_the_delivered_bytes(self):
        self.refused("no delivery", ac.receipt, self.root, "cat", self.file("seen.json", {}))
        self.ask()
        old = self.deliver()["export"]["sha256"]
        glb(self.path("cat.glb"), lift=0.1)
        self.deliver()
        self.refused("another file was imported", self.seen, export_sha256=old)
        self.refused("another version", self.seen, shots=[{"camera": "play", "path": "shot.png", "artifact_sha256": old, "ok": True}])

    def test_what_the_engine_lost_must_be_said(self):
        self.ask()
        self.deliver()
        short = {"parts": ["Body"], "clips": ["run"], "joints": 1}
        self.refused("parts: Scarf", self.seen, imported=short)
        ok = self.seen(imported=short, lost=[{"what": "parts", "effect": "no scarf"}, {"what": "joints", "effect": "stiff tail"}])
        self.assertTrue(ok["accepted"])
        self.assertTrue(self.seen(imported={"parts": ["Corpo", "Scarf"]}, renamed={"Corpo": "Body"})["accepted"])

    def test_a_camera_nobody_looked_through_is_not_accepted(self):
        self.ask(cameras=ASK["cameras"] + [{"id": "closeup", "fov_deg": 35, "distance_m": 0.6}])
        self.deliver()
        doc = self.seen()
        self.assertEqual((doc["accepted"], doc["cameras_not_judged"]), (False, ["closeup"]))
        self.assertIn("closeup", ac.turn(self.root, "cat")["next"])

    def test_the_same_defect_does_not_bounce_forever(self):
        defect = [{"id": "D1", "where": "left ear, play camera", "expected": "no gap"}]
        for i in range(ac.ROUNDS + 1):
            self.ask(defects=defect, use="the player, seen from behind, round %d" % i)
            if i < ac.ROUNDS:
                self.assertEqual(ac.turn(self.root, "cat")["turn"], "master-modeller")
                self.deliver(fixed=["D1"])
        card = ac.turn(self.root, "cat")
        self.assertEqual(card["turn"], "designer")
        self.assertIn("D1", card["next"])

    # -------------------------------------------------------------------------------- after the fact
    def test_check_finds_files_changed_behind_the_contract(self):
        self.ask(references=[{"path": "shot.png", "role": "face"}])
        self.deliver()
        self.seen()
        self.assertEqual(ac.check(self.root, "cat"), [])
        glb(self.path("cat.glb"), color=0.9)
        self.assertTrue(any("cat.glb changed" in p for p in ac.check(self.root, "cat")))
        self.deliver()
        self.assertTrue(any("confirms delivery 1" in p for p in ac.check(self.root, "cat")))
        self.file("shot.png", "another picture")
        self.assertTrue(any("shot.png changed" in p for p in ac.check(self.root, "cat")))

    def test_a_change_keeps_the_evidence_it_does_not_touch(self):
        evidence = [{"id": "SHAPE", "kind": "geometry", "shows": ["*"]}, {"id": "RUN", "shows": ["Body"], "clip": "run"}, {"id": "SCARF", "shows": ["Scarf"]}]
        first = ac.describe(self.path("cat.glb"))
        self.assertEqual(ac.impact(first, first, evidence)["evidence_dropped"], [])
        glb(self.path("cat.glb"), color=0.9)
        painted = ac.impact(first, ac.describe(self.path("cat.glb")), evidence)
        self.assertEqual(painted["evidence_kept"], ["SHAPE"])                    # paint never reaches a measurement
        self.assertNotIn("weights", painted["redo"])
        glb(self.path("cat.glb"), clip=2.0)
        moved = ac.impact(first, ac.describe(self.path("cat.glb")), evidence)
        self.assertEqual((moved["changed"], moved["evidence_kept"]), ({"(clip) run": ["clip"]}, ["SHAPE", "SCARF"]))

    def test_a_coat_painted_again_is_not_unchanged(self):
        glb(self.path("cat.glb"), paint=(0.6, 0.4, 0.2))
        self.ask()
        self.deliver()
        self.ask(keep=[{"parts": ["Body"], "aspects": ["material"], "why": "the colour of the coat is approved"}])
        glb(self.path("cat.glb"), paint=(0.1, 0.1, 0.4))
        with self.assertRaisesRegex(ac.Refused, "Body: paint"):
            self.deliver()

    def test_twice_the_same_clip_or_skeleton_never_leaves(self):
        for change, word in (({"clips": 2}, "clip 'run' is in the file 2 times"), ({"skins": 2}, "2 skeletons with the same bones")):
            glb(self.path("cat.glb"), **change)
            with self.assertRaisesRegex(ac.Refused, word):
                self.deliver()
        glb(self.path("cat.glb"))
        self.deliver()

    def test_a_part_named_like_a_bone_is_said_and_does_not_stop_the_delivery(self):
        said = self.deliver()["warnings"]   # the parts of this file have one flat colour, and that is said alone
        self.assertEqual(len(said), 1)
        self.assertIn("2 parts have one flat colour: Body, Scarf.", said[0])
        glb(self.path("cat.glb"), parts=("bone1", "Scarf"))
        self.assertRegex(self.deliver()["warnings"][0], "^bone1: a bone and a part")

    def test_a_kept_part_that_disappears_is_refused_with_the_example_of_the_guide(self):
        self.ask()
        self.deliver()
        self.ask(keep=[{"parts": ["*"], "aspects": ["shape", "topology", "skeleton", "weights"], "why": "silhouette and rig approved"}])
        glb(self.path("cat.glb"), parts=("Body",))
        with self.assertRaisesRegex(ac.Refused, "Scarf: removed"):
            self.deliver()

    def test_a_delivery_recorded_before_is_read_the_way_it_was_written(self):
        """Digests written by the script of 30 December 2026 for this same cat: the file still holds, and a new colour is a new colour."""
        old = {"Body": ("f3fc77b632afd85b", "d8b87038ed2ace74", "66a0d2990afe1024"), "Scarf": ("f3fc77b632afd85b", "815465f3673f7dbe", "68e4830e0e1b161f")}
        self.deliver()
        p = self.path(".mm/contract/cat.delivery.json")
        with open(p, encoding="utf-8") as f:
            made = json.load(f)
        del made["digests"]
        nothing = "e3b0c44298fc1c14"
        for name, (topology, shape, material) in old.items():
            made["parts"][name]["digest"] = {"topology": topology, "shape": shape, "uv": nothing, "weights": nothing, "morphs": nothing, "material": material, "placement": "9318536c7a8f9758"}
        with open(p, "w", encoding="utf-8") as f:
            json.dump(made, f)
        self.assertEqual(ac.check(self.root, "cat"), [])
        glb(self.path("cat.glb"), color=0.9)                                        # written over the old file: only its old digests are left
        self.assertEqual(self.deliver()["impact"]["changed"], {"Body": ["material"], "Scarf": ["material"]})

    def test_the_command_line_ends_with_one_json_line_and_the_right_code(self):
        def run(*a):
            p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "asset_contract.py"), "--project", self.root, *a], capture_output=True, text=True, encoding="utf-8")
            return p.returncode, json.loads(p.stdout.splitlines()[-1])
        code, out = run("request", "cat", "--from", self.file("in.json", ASK))
        self.assertEqual((code, out["ok"], out["revision"]), (0, True, 1))
        code, out = run("request", "cat", "--from", self.file("in.json", dict(ASK, kind="thing")))
        self.assertEqual((code, out["ok"]), (1, False))
        self.assertIn("request.kind", out["error"])
        self.deliver()
        glb(self.path("cat.glb"), lift=0.2)
        code, out = run("check")
        self.assertEqual((code, out["ok"], list(out["problems"])), (1, False, ["cat"]))


if __name__ == "__main__":
    unittest.main()
