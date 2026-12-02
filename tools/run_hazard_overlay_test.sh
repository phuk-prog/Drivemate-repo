#!/usr/bin/env bash
set -euo pipefail
mkdir -p hazard-test-evidence
adb install -r -g app/build/outputs/apk/debug/app-debug.apk
adb install -r app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
adb shell am force-stop com.drivemate.android.mapzoom
adb logcat -c
adb shell am instrument -w -r -e class com.drivemate.app.HazardOverlayDeviceTest com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner | tee hazard-test-evidence/instrumentation.txt
grep -F 'OK (1 test)' hazard-test-evidence/instrumentation.txt
adb logcat -d > hazard-test-evidence/logcat.txt
