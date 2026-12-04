#!/usr/bin/env bash
set -euo pipefail
mkdir -p hazard-test-evidence
adb install -r -g app/build/outputs/apk/debug/app-debug.apk
adb install -r app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
adb shell am force-stop com.drivemate.android.mapzoom
adb logcat -c
python3 tools/ci_runner.py instrument --name hazard-overlay --class com.drivemate.app.HazardOverlayDeviceTest --log hazard-test-evidence/instrumentation.txt --timeout 300
adb logcat -d > hazard-test-evidence/logcat.txt
