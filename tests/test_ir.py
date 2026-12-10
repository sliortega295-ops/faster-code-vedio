"""CPU-only standard-library checks on the exact frozen v4.2 compiler."""
import copy
import json
from pathlib import Path
import sys
import unittest

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "experiments/20261207-p15-v42-beat-cvm/scripts"))
from ir_v42 import lower, CompilerError, temporal

def scene():
    return tuple(json.loads((R / "examples/synthetic" / (k+".json")).read_text())
                 for k in ("inventory", "plan"))

class CompilerContract(unittest.TestCase):
    def test_lower_deterministic(self):
        inv, plan = scene()
        self.assertEqual(lower(inv, plan), lower(copy.deepcopy(inv), copy.deepcopy(plan)))

    def test_optional_temporal_predecessor(self):
        inv, plan = scene()
        for sentinel in ("none", "null", "", None):
            q = copy.deepcopy(plan)
            q["events"][0]["after"] = sentinel
            _, meta = lower(inv, q)
            self.assertNotIn("after", meta["events"][0])
        q = copy.deepcopy(plan)
        q["events"].append({**q["events"][1], "id": "none"})
        c, _ = temporal(q, inv)
        self.assertEqual(c["events"][0]["after"], "none")

    def test_unbound_actor_rejected(self):
        inv, plan = scene()
        inv["entities"].append({"id":"ghost","label":"unbound body","role":"hero","shape":"box","size":[1,1,1]})
        with self.assertRaises(CompilerError) as e:
            lower(inv, plan)
        self.assertEqual(e.exception.diagnostic["code"], "unbound_foreground_actor")

    def test_ambiguous_plane_rejected(self):
        inv, plan = scene()
        inv["entities"][0]["shape"] = "plane"
        with self.assertRaises(CompilerError) as e:
            lower(inv, plan)
        self.assertEqual(e.exception.diagnostic["code"], "ambiguous_planarity")

    def test_airborne_ground_disabled(self):
        inv, plan = scene()
        for p in plan["placements"]:
            p["support"] = "free"
            p["pos"][1] += 2
        for track in plan["tracks"]:
            for k in track["keys"]:
                k["pos"][1] += 2
        ir, _ = lower(inv, plan)
        self.assertFalse(ir["environment"]["ground"])

    def test_all_frozen_delivered_scenes_lower(self):
        s = json.loads((R / "examples/frozen_scenes.json").read_text())
        self.assertEqual(len(s["scenes"]), 32)
        for row in s["scenes"]:
            with self.subTest(task=row["task"]):
                a, b = (json.loads((R / row[k]["path"]).read_text()) for k in ("final_inventory","final_plan"))
                ir, meta = lower(a,b)
                self.assertTrue(ir["objects"])

if __name__ == "__main__":
    unittest.main()
