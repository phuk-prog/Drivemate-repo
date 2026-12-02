#!/usr/bin/env bash
set -euo pipefail
mkdir -p unified-zoom-results
# Preserve diagnostics even if the renderer never becomes ready.
trap 'adb logcat -d -s UnifiedRegion UnifiedZoom AndroidRuntime DEBUG libc DriveMate > unified-zoom-results/render-logcat.txt || true; echo "--- map engine log ---"; adb logcat -d | grep -iE "DriveMate|EngineComparison|AndroidRuntime|THREAD_STATE|GLSurfaceView|EGL" | grep -v Mbgl-HttpRequest | tail -300 || true' EXIT
: > unified-zoom-results/instrumentation.txt
for method in searchTypingAndPickingDoNotCrash actualStockportGpuRoadsAndRouteAtEveryZoom actualLiveVectorRendererUsesSharedRoadsAtDrivingZoom nativeRegionalRouteAndSearchWithoutProvider; do
  adb shell am force-stop com.drivemate.android.mapzoom
  adb shell am instrument -w -r -e class "com.drivemate.app.DmUnifiedZoomTest#$method" com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner | tee "unified-zoom-results/$method.txt"
  cat "unified-zoom-results/$method.txt" >> unified-zoom-results/instrumentation.txt
  grep -F 'OK (1 test)' "unified-zoom-results/$method.txt"
done
adb shell am force-stop com.drivemate.android.mapzoom
adb shell am instrument -w -r -e class com.drivemate.app.NativeMapRendererDeviceTest com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner | tee unified-zoom-results/native-renderer.txt
grep -F 'OK (1 test)' unified-zoom-results/native-renderer.txt
adb shell am force-stop com.drivemate.android.mapzoom
adb shell am instrument -w -r -e class com.drivemate.app.NativeMainMapDeviceTest com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner | tee unified-zoom-results/native-main-map.txt
grep -F 'OK (1 test)' unified-zoom-results/native-main-map.txt
# DriveMate's GPU engine performance figures (RESULT line, see EngineComparisonTest).
# Answer the location and notification prompts first. Until 30 Nov 2026 every benchmark screenshot
# showed the system location dialog over the map, not the map itself.
adb shell pm grant com.drivemate.android.mapzoom android.permission.ACCESS_FINE_LOCATION || true
adb shell pm grant com.drivemate.android.mapzoom android.permission.ACCESS_COARSE_LOCATION || true
adb shell pm grant com.drivemate.android.mapzoom android.permission.POST_NOTIFICATIONS || true
for engine in gpu; do
  adb shell am force-stop com.drivemate.android.mapzoom
  adb shell am instrument -w -r -e class "com.drivemate.app.EngineComparisonTest#$engine" com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner | tee "unified-zoom-results/engine-$engine.txt"
  grep -F 'OK (1 test)' "unified-zoom-results/engine-$engine.txt"
done
adb logcat -d -s EngineComparison | grep RESULT || true
# GPU engine benchmark: pan + zoom, tilt + rotate, zoom sweep, detail per zoom (GpuBench RESULT line).
adb shell am force-stop com.drivemate.android.mapzoom
adb shell am instrument -w -r -e class com.drivemate.app.GpuEngineBenchmarkTest com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner | tee unified-zoom-results/gpu-bench.txt
grep -F 'OK (1 test)' unified-zoom-results/gpu-bench.txt
adb logcat -d -s GpuBench | grep RESULT || true
adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/gpu-bench unified-zoom-results/
python3 tools/report_display_benchmark.py unified-zoom-results/gpu-bench --output unified-zoom-results/display-report.json
# Evidence also goes to the job log (artifacts are unreachable from chat sessions); rebuild with display_evidence_log.py rebuild.
python3 tools/display_evidence_log.py print unified-zoom-results/gpu-bench
# Birmingham uses a separate instrumentation-only asset pack and fixed camera.
adb shell am force-stop com.drivemate.android.mapzoom
adb shell am instrument -w -r -e displayFixture five-ways -e class com.drivemate.app.GpuEngineBenchmarkTest com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner | tee unified-zoom-results/gpu-bench-five-ways.txt
grep -F 'OK (1 test)' unified-zoom-results/gpu-bench-five-ways.txt
adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/gpu-bench-five-ways unified-zoom-results/
python3 tools/report_display_benchmark.py unified-zoom-results/gpu-bench-five-ways --output unified-zoom-results/display-report-five-ways.json
python3 tools/display_evidence_log.py print unified-zoom-results/gpu-bench-five-ways
# Accessibility audit (report-only, quality-lab B11): main screen at font scale 1.0 and 2.0.
for scale in 1.0 2.0; do
  adb shell settings put system font_scale $scale
  adb shell am force-stop com.drivemate.android.mapzoom
  adb shell am instrument -w -r -e class com.drivemate.app.AccessibilityAuditTest com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner | tee "unified-zoom-results/a11y-$scale.txt" || true
  adb logcat -d -s A11yAudit | grep -E 'RESULT|ISSUE' | tail -40 || true
done
adb shell settings put system font_scale 1.0
adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/a11y unified-zoom-results/ || true
# Drive lab: scripted drives through the real app with driver-facing checks; frames printed for review.
adb shell pm grant com.drivemate.android.mapzoom android.permission.ACCESS_FINE_LOCATION || true
adb shell pm grant com.drivemate.android.mapzoom android.permission.ACCESS_COARSE_LOCATION || true
# Android 13+ asks for notifications when navigation starts; answered here so the pop-up never covers the map.
adb shell pm grant com.drivemate.android.mapzoom android.permission.POST_NOTIFICATIONS || true
lab_failed=0
for drive in stockportOfflineDrive missedTurnReroutes needlessUTurnIsAvoided unavoidableUTurnIsWordedPlainly; do
  adb shell am force-stop com.drivemate.android.mapzoom
  adb shell am instrument -w -r -e class "com.drivemate.app.DriveLabTest#$drive" com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner | tee "unified-zoom-results/drive-$drive.txt"
  grep -F 'OK (1 test)' "unified-zoom-results/drive-$drive.txt" || lab_failed=1
  # Main-thread stack samples from a startup stall; printed now, before the 2 MB log buffer rolls over.
  adb logcat -d -s DriveLab | grep -E "STARTUP_|START_DRAW" | tail -n 20 || true
done
adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/drive-lab unified-zoom-results/ || true
adb logcat -d -s DriveLab | grep -E "SUMMARY|rerouted" || true
adb logcat -d -s DriveMateRoute || true
python3 tools/print_drive_lab.py unified-zoom-results/drive-lab || true
test "$lab_failed" = 0
adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/unified-zoom unified-zoom-results/ || true
