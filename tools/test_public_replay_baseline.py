import copy
import unittest
from unittest.mock import patch

from tools import public_replay_baseline as baseline

BASE = "a" * 40


def run(**updates):
    return dict(dict(id=12, run_attempt=1, head_sha=BASE, head_branch="main",
                     event="push", workflow_id=baseline.WORKFLOW_ID,
                     path=baseline.WORKFLOW_PATH,
                     repository={"id": baseline.REPO_ID}, head_repository={"id": baseline.REPO_ID},
                     status="completed", conclusion="success"), **updates)


def report():
    return {"baselineStatus": "comparable",
            "visualChanges": [{"image": f"{i}.png", "baselineRouteShare": 0.01, "routeShare": 0.01}
                              for i in range(20)]}


class BaselineTest(unittest.TestCase):
    def test_only_exact_same_repo_main_push(self):
        candidate = run()
        self.assertEqual(candidate, baseline.select_run([run(id=13, event="pull_request"),
                         run(id=14, head_repository={"id": 1}), candidate], BASE))

    def test_latest_failed_cannot_reuse_older_success(self):
        with self.assertRaises(ValueError):
            baseline.select_run([run(), run(run_attempt=2, conclusion="failure")], BASE)

    def test_comparable_all_cameras(self):
        expected = report()
        with patch.object(baseline.display, "compare", return_value=expected):
            self.assertIs(expected, baseline.checked_report(None, None))

    def test_incompatibility_missing_signatures_and_regression_refuse_proof(self):
        bad1, bad2, bad3, bad4 = (copy.deepcopy(report()) for _ in range(4))
        bad1["baselineStatus"] = "incompatible"
        bad2["visualChanges"][0].pop("routeShare")
        bad3["visualChanges"][2]["routeShare"] = 0
        for row in bad4["visualChanges"]:
            row["baselineRouteShare"] = 0
        for bad in (bad1, bad2, bad3, bad4):
            with self.subTest(bad=bad), patch.object(baseline.display, "compare", return_value=bad):
                with self.assertRaises(ValueError):
                    baseline.checked_report(None, None)
