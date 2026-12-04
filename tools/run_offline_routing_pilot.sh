#!/usr/bin/env bash
set -euo pipefail
mkdir -p offline-pilot-results
# UI acceptance starts the app; grant declared runtime permissions in this ephemeral emulator.
adb install -r -g app/build/outputs/apk/debug/app-debug.apk
adb install -r app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
adb shell cmd connectivity airplane-mode enable
adb shell svc wifi disable
adb shell svc data disable
sleep 5
adb shell dumpsys connectivity > offline-pilot-results/connectivity.txt
python3 tools/ci_runner.py instrument --name offline-routing-pilot --class com.drivemate.app.TomTomFallbackDeviceTest,com.drivemate.app.OfflineRoutingPilotTest,com.drivemate.app.PublishedRoutingManifestTest,com.drivemate.app.DmTileEngineTest,com.drivemate.app.DmNavigationSessionTest,com.drivemate.app.GpsSystemScenarioTest --log offline-pilot-results/instrumentation.txt --timeout 900
adb logcat -d -s OfflineRoutingPilot:I > offline-pilot-results/route-timings.txt
