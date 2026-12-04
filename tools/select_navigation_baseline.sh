#!/usr/bin/env bash
# Source-only handoff artifacts must never replace the last full camera baseline.
set -euo pipefail
workflow="${1:?workflow filename required}"
[[ "$workflow" == public-tests.yml || "$workflow" == navigation-tests.yml ]] || exit 2
branch="${BASELINE_BRANCH:-main}"
mkdir -p display-baseline
baseline_dir=$(mktemp -d)
trap 'rm -rf "$baseline_dir"' EXIT
previous=$(gh run list --workflow "$workflow" --branch "$branch" --status success --limit 20 --json databaseId,event |
  python3 -c 'import json,sys,os; print(" ".join(str(x["databaseId"]) for x in json.load(sys.stdin) if str(x["databaseId"])!=os.environ["GITHUB_RUN_ID"] and (os.environ.get("BASELINE_BRANCH","main")!="main" or x["event"] in ("push","schedule","workflow_dispatch","workflow_run"))))')
for run in $previous; do
  destination="$baseline_dir/$run"
  if gh run download "$run" --name navigation-test-evidence --dir "$destination" &&
     [[ -d "$destination/unified-zoom-results/gpu-bench" && -d "$destination/unified-zoom-results/gpu-bench-five-ways" ]]; then
    cp -R "$destination/." display-baseline/
    echo "Camera baseline: branch $branch, full replay run $run" | tee -a "$GITHUB_STEP_SUMMARY"
    exit 0
  fi
done
echo 'No retained full camera baseline; current replay is still required.' | tee -a "$GITHUB_STEP_SUMMARY"
