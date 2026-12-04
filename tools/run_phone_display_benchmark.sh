#!/usr/bin/env bash
# Display benchmark on a phone-sized emulator (nightly / on demand; quality-lab backlog B08).
# The PR replay emulator is 320x640 at density 1, where the density-corrected styling zoom equals the raw
# zoom, so how the map looks on a real phone (about 1080x2400 at 2.6x) is never exercised there.
# Same GpuEngineBenchmarkTest, same fixtures and checks; results kept separate with their own baseline.
set -euo pipefail
out=phone-display-results
mkdir -p "$out"
adb shell wm size; adb shell wm density
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb install -r app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
# First-run overlays on a fresh phone-profile emulator: the one-time full-screen hint and stray system dialogs.
adb shell settings put secure immersive_mode_confirmations confirmed || true
adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS || true
adb shell dumpsys window displays | grep -E 'mCurrentFocus|mFocusedApp' || true
for p in ACCESS_FINE_LOCATION ACCESS_COARSE_LOCATION POST_NOTIFICATIONS; do
  adb shell pm grant com.drivemate.android.mapzoom android.permission.$p || true
done
run() {
  local fixture=$1 folder=$2
  adb shell am force-stop com.drivemate.android.mapzoom
  python3 tools/ci_runner.py instrument --name phone-display-benchmark --class com.drivemate.app.GpuEngineBenchmarkTest --extra displayFixture "$fixture" --log "$out/$folder.txt" --timeout 900
  adb pull "/sdcard/Android/data/com.drivemate.android.mapzoom/files/$folder" "$out/"
  python3 tools/report_display_benchmark.py "$out/$folder" --output "$out/report-$folder.json"
  if [[ "${DRIVEMATE_LOG_VISUAL_EVIDENCE:-0}" == 1 ]]; then
    python3 tools/display_evidence_log.py print "$out/$folder"
  fi
  python3 -c "import json,sys;r=json.load(open(sys.argv[1]));[print('LABELS',d['image'],d['names'],d.get('labelState','')) for d in r['detail']]" "$out/$folder/result.json"
  adb logcat -d | grep -iE 'DriveMateGPU|name placement' | tail -40 || true
}
run stockport gpu-bench
run five-ways gpu-bench-five-ways
