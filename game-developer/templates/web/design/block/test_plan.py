import unittest

from design.block import plan


class Block(unittest.TestCase):
    def test_it_rests_on_the_floor(self):
        self.assertEqual(plan.centre()[1] - plan.DESIGN["size"][1] / 2, 0.0)

    def test_it_stays_on_the_floor_while_it_turns(self):
        self.assertLess(plan.reach(), plan.DESIGN["floor"] / 2)

    def test_the_bevel_leaves_a_face(self):
        self.assertLess(2 * plan.DESIGN["bevel"], min(plan.DESIGN["size"]))


class PlainModel(unittest.TestCase):
    def test_the_standard_library_model_is_a_glb_of_the_designed_size(self):
        import json
        import struct
        import sys
        from pathlib import Path

        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "models"))
        import make_block_plain

        data = make_block_plain.box_glb(plan.DESIGN["size"], plan.centre(), plan.DESIGN["colour"])
        magic, version, total = struct.unpack("<III", data[:12])
        self.assertEqual((magic, version, total), (0x46546C67, 2, len(data)))
        length, kind = struct.unpack("<II", data[12:20])
        self.assertEqual(kind, 0x4E4F534A)
        doc = json.loads(data[20 : 20 + length])
        lo, hi = doc["accessors"][0]["min"], doc["accessors"][0]["max"]
        self.assertEqual([round(h - l, 6) for h, l in zip(hi, lo)], plan.DESIGN["size"])
        self.assertEqual(lo[1], 0.0)
