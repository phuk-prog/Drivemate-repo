import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
import speed_truth_set as t

def way(i, pts, **tags):
    return {"id": str(i), "tags": dict(highway="primary", **tags), "pts": pts}

ROAD = [(51.0, -2.0), (51.0, -1.99)]          # east-west, ~700 m
def rec(i, mph, lat=51.00005, lon=-1.995):
    return {"id": i, "lat": lat, "lon": lon, "limit_mph": mph}

class ParseTests(unittest.TestCase):
    def test_matches_java_rules(self):
        self.assertEqual(48, t.explicit_limit_kmh({"maxspeed": "30 mph"}))
        self.assertEqual(0, t.explicit_limit_kmh({"maxspeed": "30"}))            # unit-less: unknown
        self.assertEqual(0, t.explicit_limit_kmh({"maxspeed": "45 mph"}))        # not a posted UK limit
        self.assertEqual(0, t.explicit_limit_kmh({"maxspeed": "30 mph", "maxspeed:conditional": "20 @ x"}))
        self.assertEqual(97, t.explicit_limit_kmh({"maxspeed": "60 mph", "maxspeed:type": "GB:nsl_single"}))
        self.assertEqual(0, t.explicit_limit_kmh({"maxspeed": "national"}))
        self.assertEqual(0, t.explicit_limit_kmh({}))

class EvaluateTests(unittest.TestCase):
    def run_one(self, mph, ways, **kw):
        return t.evaluate({"records": [rec("r", mph, **kw)]}, ways)
    def test_agree(self):
        self.assertEqual(["r"], self.run_one(30, [way(1, ROAD, maxspeed="30 mph")])["agree"])
    def test_contradiction_when_every_neighbour_differs(self):
        res = self.run_one(30, [way(1, ROAD, maxspeed="40 mph")])
        self.assertEqual("r", res["contradict"][0]["id"])
    def test_zone_boundary_neighbour_is_not_a_contradiction(self):
        other = [(51.0002, -1.995), (51.0002, -1.994)]   # ~22 m away, beyond the match radius
        res = self.run_one(50, [way(1, ROAD, maxspeed="60 mph"), way(2, other, maxspeed="50 mph")])
        self.assertEqual(["r"], res["agree"]); self.assertEqual([], res["contradict"])
    def test_side_road_without_tag_makes_it_ambiguous(self):
        side = [(51.0003, -1.995), (51.0003, -1.994)]   # side road ~33 m away
        res = self.run_one(30, [way(1, ROAD, maxspeed="40 mph"), way(2, side)])
        self.assertEqual(["r"], res["ambiguous"]); self.assertEqual([], res["contradict"])
    def test_unknown_when_no_tag_shown(self):
        self.assertEqual(["r"], self.run_one(30, [way(1, ROAD, maxspeed="30")])["unknown"])
    def test_no_road_beside_sign(self):
        self.assertEqual(["r"], self.run_one(30, [way(1, ROAD, maxspeed="30 mph")], lat=51.01)["no_road"])
    def test_summary_rates(self):
        s = t.summarise({"agree": ["a", "b"], "contradict": [], "unknown": ["c", "d"], "ambiguous": [], "no_road": []})
        self.assertEqual("100.0%", s["agreement_when_shown"]); self.assertEqual("50.0%", s["unknown_rate"])

class CommittedTruthSetTests(unittest.TestCase):
    PATH = os.path.join(os.path.dirname(__file__), "..", "docs", "quality-lab", "speed-truth-set.json")
    def test_records_are_dated_and_attributed(self):
        d = json.load(open(self.PATH))
        self.assertIn("Mapillary", d["attribution"])
        self.assertTrue(d["records"])
        for r in d["records"]:
            self.assertIn(r["limit_mph"], t.POSTED_MPH)
            self.assertRegex(r["last_seen"], r"^\d{4}-\d{2}-\d{2}")
            self.assertEqual("mapillary-sign-detection", r["source"])

if __name__ == "__main__":
    unittest.main()
