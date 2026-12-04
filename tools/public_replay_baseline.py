#!/usr/bin/env python3
"""Compare public emulator display evidence against the exact tested base commit."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from . import report_display_benchmark as display
except ImportError:
    import report_display_benchmark as display

REPO = "phuk-prog/Drivemate-repo"
REPO_ID = 1481238576
WORKFLOW_ID = 440330158
WORKFLOW_PATH = ".github/workflows/public-tests.yml"
FIXTURES = ("gpu-bench", "gpu-bench-five-ways")


def select_run(rows, base):
    if not re.fullmatch(r"[0-9a-f]{40}", base) or base == "0" * 40:
        raise ValueError("Missing exact public base commit")
    matches = [
        r for r in rows if r["head_sha"] == base and r["head_branch"] == "main"
        and r["event"] == "push" and r["workflow_id"] == WORKFLOW_ID
        and r["path"] == WORKFLOW_PATH
        and r["repository"]["id"] == REPO_ID and r["head_repository"]["id"] == REPO_ID
    ]
    if not matches:
        raise ValueError("No exact public base push found")
    latest = max(matches, key=lambda r: (r["id"], r["run_attempt"]))
    if latest["status"] != "completed" or latest["conclusion"] != "success":
        raise ValueError("Latest exact public base push did not pass")
    return latest


def checked_report(current, baseline):
    report = display.compare(current, baseline)
    if report["baselineStatus"] != "comparable":
        raise ValueError("Display evidence is not comparable")
    changes = report["visualChanges"]
    if len(changes) != 20 or any(
        change.get("baselineRouteShare") is None or change.get("routeShare") is None
        for change in changes
    ):
        raise ValueError("Missing map-area signature or route visibility evidence")
    if not any(change["baselineRouteShare"] >= display.ROUTE_SEEN for change in changes):
        raise ValueError("Baseline did not show the route in any view")
    if regressions := display.route_regressions(report):
        raise ValueError("Route visibility regressed: " + "; ".join(regressions))
    return report


def api(path):
    result = subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"], timeout=90)
    return json.loads(result)


def main(base):
    if not re.fullmatch(r"[0-9a-f]{40}", base):
        raise ValueError("Missing exact public base commit")
    data = api(f"actions/workflows/{WORKFLOW_ID}/runs?branch=main&event=push&head_sha={base}&per_page=100")
    if data["total_count"] != len(data["workflow_runs"]):
        raise ValueError("Public base run lookup was incomplete")
    run = select_run(data["workflow_runs"], base)
    run_id, attempt = run["id"], run["run_attempt"]
    jobs = api(f"actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")
    replay = [j for j in jobs["jobs"] if j["name"] == "replay"]
    if (jobs["total_count"] != len(jobs["jobs"]) or len(replay) != 1
            or replay[0]["run_id"] != run_id or replay[0]["status"] != "completed"
            or replay[0]["conclusion"] != "success"):
        raise ValueError("Exact base replay did not pass")
    with tempfile.TemporaryDirectory(prefix="public-replay-baseline-") as folder:
        subprocess.run(["gh", "run", "download", str(run_id), "--repo", REPO,
                        "--name", "navigation-test-evidence", "--dir", folder],
                       check=True, timeout=180)
        current = Path("unified-zoom-results")
        for fixture in FIXTURES:
            report = checked_report(display.read_run(current / fixture),
                                    display.read_run(Path(folder) / "unified-zoom-results" / fixture))
            output = current / f"{fixture}-public-baseline.json"
            output.write_text(json.dumps({"base_commit": base, "base_run": run_id,
                                          "base_attempt": attempt, "display": report},
                                         indent=2, allow_nan=False) + "\n")
            print(f"{fixture}: all 20 camera views comparable to base run {run_id}/{attempt}")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
            summary.write(f"Both display fixtures passed route visibility against public base run {run_id}/{attempt}.\n")


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) == 2 else "")
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as e:
        raise SystemExit(f"Public display baseline could not be verified: {e}")
