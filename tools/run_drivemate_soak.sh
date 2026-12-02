#!/usr/bin/env bash
set -euo pipefail
mkdir -p navigation-soak-results
trap 'adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/drive-lab/soak navigation-soak-results/ || true; adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/drive-lab/soak-trip navigation-soak-results/ || true; adb logcat -d -s DriveLab DriveMateGPU AndroidRuntime > navigation-soak-results/logcat.txt || true' EXIT
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb install -r app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
adb shell pm grant com.drivemate.android.mapzoom android.permission.ACCESS_FINE_LOCATION
adb shell pm grant com.drivemate.android.mapzoom android.permission.ACCESS_COARSE_LOCATION
adb shell pm grant com.drivemate.android.mapzoom android.permission.POST_NOTIFICATIONS
adb shell cmd connectivity airplane-mode enable
adb shell svc wifi disable
adb shell svc data disable
adb shell am instrument -w -r -e class 'com.drivemate.app.DriveLabTest#twoHourNavigationSoak' com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner | tee navigation-soak-results/instrumentation.txt
grep -F 'OK (1 test)' navigation-soak-results/instrumentation.txt
