#!/usr/bin/env bash
# Same acceptance suite for PR/main/release; quick interaction regressions run before display benchmarks.
set -euo pipefail
mkdir -p ci-results
python3 tools/ci_runner.py stage --name hazard-overlay --log ci-results/hazard-overlay.txt --timeout 360 -- bash tools/run_hazard_overlay_test.sh
python3 tools/ci_runner.py stage --name offline-routing --log ci-results/offline-routing.txt --timeout 600 -- bash tools/run_offline_routing_pilot.sh
python3 tools/ci_runner.py stage --name driving-ui --log ci-results/driving-ui.txt --timeout 900 -- bash tools/run_drivemate_replay.sh
python3 tools/ci_runner.py stage --name maps-and-driving --log ci-results/maps-and-driving.txt --timeout 1800 -- bash tools/run_unified_zoom_test.sh


python3 tools/ci_runner.py stage --name ui-smoke --log ci-results/ui-smoke.txt --timeout 120 -- bash tools/ui_smoke.sh
