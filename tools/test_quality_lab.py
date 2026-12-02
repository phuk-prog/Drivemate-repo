#!/usr/bin/env python3
"""Network-free tests for tools/quality_lab.py: the evidence rules and the prioritisation are deterministic."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import quality_lab as ql  # noqa: E402


class QualityLabTest(unittest.TestCase):
    def setUp(self):
        self.inv, self.mods, self.backlog = ql.load()

    def errors(self, inv=None, mods=None, backlog=None):
        return ql.validate(inv or self.inv, mods or self.mods, backlog or self.backlog)

    def test_committed_knowledge_base_is_valid_and_status_page_current(self):
        self.assertEqual([], self.errors())
        self.assertEqual(0, ql.main(["--check"]))

    def test_superior_or_equal_rating_needs_a_measurement(self):
        inv = copy.deepcopy(self.inv)
        f = next(x for x in inv["features"] if x["id"] == "voice")
        f["competitor"]["ours"] = "superior"          # voice has unit-test evidence only
        self.assertTrue(any("needs a measurement" in e for e in self.errors(inv=inv)))
        f["evidence"].append({"kind": "device", "ref": "app/src/androidTest/java/com/drivemate/app/DriveLabTest.java"})
        self.assertFalse(any("needs a measurement" in e for e in self.errors(inv=inv)))

    def test_good_needs_evidence_and_paths_and_classes_must_exist(self):
        inv = copy.deepcopy(self.inv)
        f = inv["features"][0]
        f["status"], f["evidence"] = "good", []
        f["components"] = ["NoSuchClass"]
        errs = self.errors(inv=inv)
        self.assertTrue(any("needs evidence" in e for e in errs))
        self.assertTrue(any("NoSuchClass" in e for e in errs))
        inv = copy.deepcopy(self.inv)
        inv["features"][0]["evidence"] = [{"kind": "unit", "ref": "app/src/test/java/com/drivemate/app/Missing.java"}]
        self.assertTrue(any("evidence path missing" in e for e in self.errors(inv=inv)))

    def test_status_and_scores_are_bounded(self):
        inv = copy.deepcopy(self.inv)
        inv["features"][0]["status"] = "perfect"
        self.assertTrue(any("not one of" in e for e in self.errors(inv=inv)))
        backlog = copy.deepcopy(self.backlog)
        backlog["items"][0]["scores"]["complexity"] = 0
        backlog["items"][1]["feature"] = "nope"
        errs = self.errors(backlog=backlog)
        self.assertTrue(any("complexity=0" in e for e in errs))
        self.assertTrue(any("unknown feature" in e for e in errs))

    def test_safety_critical_items_rank_first_whatever_their_score(self):
        items = [
            {"id": "A", "safety_critical": False, "scores": dict(safety=0, accuracy=3, user_benefit=3, frequency=3,
                                                                    competitive=3, evidence=3, complexity=1, risk=1)},
            {"id": "B", "safety_critical": True, "scores": dict(safety=1, accuracy=0, user_benefit=0, frequency=0,
                                                                   competitive=0, evidence=0, complexity=3, risk=3)},
        ]
        self.assertGreater(ql.priority(items[0]["scores"]), ql.priority(items[1]["scores"]))
        self.assertEqual(["B", "A"], [i["id"] for i in ql.ordered(items)])

    def test_priority_formula(self):
        s = dict(safety=3, accuracy=3, user_benefit=2, frequency=2, competitive=1, evidence=2, complexity=2, risk=1)
        # (9+6+4+2+1)=22 x (0.5+2/6) / (2+0.5)
        self.assertAlmostEqual(22 * (0.5 + 2 / 6) / 2.5, ql.priority(s), places=2)


class ScenarioLibraryTest(unittest.TestCase):
    def test_verified_scenarios_need_source_date_and_a_test(self):
        scen = {"scenarios": [{"id": "X", "title": "t", "kind": "k", "location": {}, "expected_behaviour": ["e"],
                               "known_failures": [], "verified": {"by": "me", "date": "", "source": "s"},
                               "data_source": None, "runs_in": None}]}
        errs = ql.validate_scenarios(scen)
        self.assertTrue(any("by/date/source" in e for e in errs))
        self.assertTrue(any("dated data source" in e for e in errs))
        self.assertTrue(any("needs a test" in e for e in errs))

    def test_planned_scenarios_may_lack_tests_but_not_expectations(self):
        planned = {"id": "P", "title": "t", "kind": "k", "location": {}, "expected_behaviour": ["e"],
                   "known_failures": [], "verified": None, "runs_in": None}
        self.assertEqual([], ql.validate_scenarios({"scenarios": [planned]}))
        planned["expected_behaviour"] = []
        self.assertTrue(ql.validate_scenarios({"scenarios": [planned]}))

    def test_committed_library_is_valid(self):
        self.assertEqual([], ql.validate_scenarios(ql.load_scenarios()))


if __name__ == "__main__":
    unittest.main()
