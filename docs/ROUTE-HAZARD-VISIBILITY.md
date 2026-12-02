# Hazards during active navigation

Change based on Drivemate-repo main ed66ebc55659e54a6258c54aa1845bbde1b0e500.
This is the test repository; Drivemate-apk remains the APK build repository.

Roadside hazard and live incident markers are hidden while browsing, previewing,
without a usable route, and when navigation stops. During navigation they use
confirmed route progress and the next 300 metres of the selected route, within
the existing 18 metre display tolerance. Passed points and points beyond the
lookahead are excluded. The exact polyline vertices are retained around bends.
Route changes, progress updates and navigation transitions invalidate snapshots.
Incident expiry checks remain in place. No location upload or routing change.

The proximity tolerance is a display heuristic, not proof of road identity:
a separate road within 18 metres can still share the display corridor. The
source roadside rows have no road identifiers to disambiguate those cases.
Device navigation and lifecycle validation remain necessary before release.

Validation:
- `python3 -m unittest tools.test_route_hazard_visibility`: passed. Compiles and
  executes production geometry/policy with synthetic routes, including no route,
  preview, stop/restart, reroute, passed/far/off-route markers, bends, invalid
  progress and invalid coordinates.
- `python3 tools/check_native_base.py`: passed.
- `git diff --check`: passed.
- Android compile: unavailable; Gradle distribution download failed with
  network unreachable, before compilation.
- `scripts/unified_preflight.py`: unavailable; absent from this repository.
- GitHub workflows added to this test repository for all JVM tests, Android lint,
  debug/unsigned release compilation, dependency lock and OSV checks, and API 34
  emulator navigation/map/UI tests. Execution results are pending.
- The existing unit/device test suite and map-vector fixture were restored from
  Drivemate-apk commit aa2fa571b711107d2089c00e16f468f3f3f8bbd0. Its production Java
  source matches this change's starting main commit. A new device test checks
  the actual controller-to-view GPU overlay snapshot for preview, start, cached
  state, stop/restart, progress, reroute, missing route and expired incidents.
- No APK built or released yet. Only after the test-repository gates pass should
  the production change be applied to Drivemate-apk for APK building.

Rollback: revert the hazard visibility commit. This affects map overlays only.

## GitHub verification recovery

At head 394b3270517f5f7d630ca8b093ac9a3be5c257f4, GitHub run
46988081703 passed dependency and wrapper verification (181 coordinates, no
OSV findings). Run 46988081700 passed JVM tests but lint found pre-existing
indentation, raw typeface-style and audio-device sentinel constants. Fix the
indentation and use documented constants; reject unsupported audio modes before
choosing a device type. No suppression or baseline was added.

Run 46988081706 built Android test APKs and passed the new hazard overlay device
test, four offline integration tests and initial map checks. It then failed on
a script reference to the absent NativeMapRendererDeviceTest. Remove that obsolete
invocation; the immediately following NativeMainMapDeviceTest continues to check
the current renderer in the real application. The rest of the GPU/navigation
suite remains enabled. Rerun the complete gates after these corrections.
