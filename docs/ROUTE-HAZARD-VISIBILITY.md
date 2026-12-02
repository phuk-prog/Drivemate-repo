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
- No CI workflow is configured in this test repository; no APK built or released.

Rollback: revert the hazard visibility commit. This affects map overlays only.
