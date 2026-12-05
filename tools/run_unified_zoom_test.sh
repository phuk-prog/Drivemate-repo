#!/usr/bin/env bash
set -euo pipefail
mkdir -p unified-zoom-results
# Preserve diagnostics even if the renderer never becomes ready.
trap 'adb logcat -d -s UnifiedRegion UnifiedZoom AndroidRuntime DEBUG libc DriveMate > unified-zoom-results/render-logcat.txt || true; echo "--- map engine log ---"; adb logcat -d | grep -iE "DriveMate|EngineComparison|AndroidRuntime|THREAD_STATE|GLSurfaceView|EGL" | grep -v Mbgl-HttpRequest | tail -300 || true' EXIT
: > unified-zoom-results/instrumentation.txt
for method in searchTypingAndPickingDoNotCrash actualStockportGpuRoadsAndRouteAtEveryZoom actualLiveVectorRendererUsesSharedRoadsAtDrivingZoom nativeRegionalRouteAndSearchWithoutProvider; do
  adb shell am force-stop com.drivemate.android.mapzoom
  python3 tools/ci_runner.py instrument --name unified-zoom-test --class "com.drivemate.app.DmUnifiedZoomTest#$method" --log "unified-zoom-results/$method.txt" --timeout 900
  cat "unified-zoom-results/$method.txt" >> unified-zoom-results/instrumentation.txt
done
# NativeMainMapDeviceTest below exercises the current GPU renderer through the real app.
# The retired NativeMapRendererDeviceTest class is no longer in the source tree.
adb shell am force-stop com.drivemate.android.mapzoom
  python3 tools/ci_runner.py instrument --name unified-zoom-test --class com.drivemate.app.NativeMainMapDeviceTest --log unified-zoom-results/native-main-map.txt --timeout 900
# DriveMate's GPU engine performance figures (RESULT line, see EngineComparisonTest).
# Answer the location and notification prompts first. Until 30 Nov 2026 every benchmark screenshot
# showed the system location dialog over the map, not the map itself.
adb shell pm grant com.drivemate.android.mapzoom android.permission.ACCESS_FINE_LOCATION || true
adb shell pm grant com.drivemate.android.mapzoom android.permission.ACCESS_COARSE_LOCATION || true
adb shell pm grant com.drivemate.android.mapzoom android.permission.POST_NOTIFICATIONS || true
for engine in gpu; do
  adb shell am force-stop com.drivemate.android.mapzoom
  python3 tools/ci_runner.py instrument --name unified-zoom-test --class "com.drivemate.app.EngineComparisonTest#$engine" --log "unified-zoom-results/engine-$engine.txt" --timeout 900
done
adb logcat -d -s EngineComparison | grep RESULT || true
# GPU engine benchmark: pan + zoom, tilt + rotate, zoom sweep, detail per zoom (GpuBench RESULT line).
adb shell am force-stop com.drivemate.android.mapzoom
  python3 tools/ci_runner.py instrument --name unified-zoom-test --class com.drivemate.app.GpuEngineBenchmarkTest --log unified-zoom-results/gpu-bench.txt --timeout 900
adb logcat -d -s GpuBench | grep RESULT || true
adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/gpu-bench unified-zoom-results/
python3 tools/report_display_benchmark.py unified-zoom-results/gpu-bench --output unified-zoom-results/display-report.json
# Full visual evidence remains in artifacts; opt in to base64 log export when needed.
if [[ "${DRIVEMATE_LOG_VISUAL_EVIDENCE:-0}" == 1 ]]; then
  python3 tools/display_evidence_log.py print unified-zoom-results/gpu-bench
fi
# Birmingham uses a separate instrumentation-only asset pack and fixed camera.
adb shell am force-stop com.drivemate.android.mapzoom
  python3 tools/ci_runner.py instrument --name unified-zoom-test --class com.drivemate.app.GpuEngineBenchmarkTest --extra displayFixture five-ways --log unified-zoom-results/gpu-bench-five-ways.txt --timeout 900
adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/gpu-bench-five-ways unified-zoom-results/
python3 tools/report_display_benchmark.py unified-zoom-results/gpu-bench-five-ways --output unified-zoom-results/display-report-five-ways.json
if [[ "${DRIVEMATE_LOG_VISUAL_EVIDENCE:-0}" == 1 ]]; then
  python3 tools/display_evidence_log.py print unified-zoom-results/gpu-bench-five-ways
fi
# Accessibility audit (report-only, quality-lab B11): main screen at font scale 1.0 and 2.0.
for scale in 1.0 2.0; do
  adb shell settings put system font_scale $scale
  adb shell am force-stop com.drivemate.android.mapzoom
  python3 tools/ci_runner.py instrument --name unified-zoom-test --class com.drivemate.app.AccessibilityAuditTest --log "unified-zoom-results/a11y-$scale.txt" --timeout 900 || true
  adb logcat -d -s A11yAudit | grep -E 'RESULT|ISSUE' | tail -40 || true
done
# Landscape audit (4.2): same checks after rotating; report-only like the portrait run.
adb shell am force-stop com.drivemate.android.mapzoom
python3 tools/ci_runner.py instrument --name unified-zoom-test --class com.drivemate.app.AccessibilityAuditLandscapeTest --log "unified-zoom-results/a11y-landscape.txt" --timeout 900 || true
adb logcat -d -s A11yAudit | grep -E 'LANDSCAPE' | tail -40 || true
adb shell settings put system font_scale 1.0
adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/a11y unified-zoom-results/ || true
# Drive lab: scripted drives through the real app with driver-facing checks; frames printed for review.
adb shell pm grant com.drivemate.android.mapzoom android.permission.ACCESS_FINE_LOCATION || true
adb shell pm grant com.drivemate.android.mapzoom android.permission.ACCESS_COARSE_LOCATION || true
# Android 13+ asks for notifications when navigation starts; answered here so the pop-up never covers the map.
adb shell pm grant com.drivemate.android.mapzoom android.permission.POST_NOTIFICATIONS || true
for drive in stockportOfflineDrive missedTurnReroutes needlessUTurnIsAvoided unavoidableUTurnIsWordedPlainly; do
  adb shell am force-stop com.drivemate.android.mapzoom
  python3 tools/ci_runner.py instrument --name unified-zoom-test --class "com.drivemate.app.DriveLabTest#$drive" --log "unified-zoom-results/drive-$drive.txt" --timeout 900
  # Main-thread stack samples from a startup stall; printed now, before the 2 MB log buffer rolls over.
  adb logcat -d -s DriveLab | grep -E "STARTUP_|START_DRAW" | tail -n 20 || true
done
adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/drive-lab unified-zoom-results/ || true
adb logcat -d -s DriveLab | grep -E "SUMMARY|rerouted" || true
adb logcat -d -s DriveMateRoute || true
if [[ "${DRIVEMATE_LOG_VISUAL_EVIDENCE:-0}" == 1 ]]; then
  python3 tools/print_drive_lab.py unified-zoom-results/drive-lab || true
fi
adb pull /sdcard/Android/data/com.drivemate.android.mapzoom/files/unified-zoom unified-zoom-results/ || true
