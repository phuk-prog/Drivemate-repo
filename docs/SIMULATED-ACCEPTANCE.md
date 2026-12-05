# Simulated acceptance (no physical-device testing)

DriveMate is verified by simulation only: unit tests, recorded-fixture replay and emulator labs in CI. **Nothing here is road validation**, and routing and guidance data remain owner-approved, not independently road-validated. This replaces the physical-device checklist in `ROAD-ACCEPTANCE-CHECKLIST.md`, which is kept for any future device run.

| Check | Simulated coverage |
|---|---|
| Roundabout exit, approach lanes, framing | `PreferredLaneGuidanceTest`, `NativeManeuversRoundaboutTest`, `JunctionLibraryTest` (Five Ways, Sharston) |
| Motorway join, exit, merge wording | `PreferredLaneGuidanceTest`, `JunctionLibraryTest` (M56 scenarios) |
| Lane guidance only where mapped | `LaneTagsTest`, `JunctionLibraryTest` (LANE-01) |
| Parallel roads, off-route, reroute timing | `ParallelRoadMatchTest`, `HmmParallelRoadComparisonTest`, `NavigationMatchTest` |
| Speed limits never guessed | `MappedSpeedLimitsTest`, `tools/test_speed_truth_set.py`, `docs/quality-lab/speed-truth-report-wells.json` |
| GPS loss, tunnels, fix filtering | `DeadReckonerTest`, `TunnelSpansTest`, `FixQualityPolicyTest`, `LocationPipelineTest`; `GpsSystemScenarioTest` in CI |
| Crash log keeps no location | `CrashLogTest` |
| Navigation replay and soak | `replay`, `navigation-soak` workflows |

Not covered and not claimed: real GPS, real signs and markings, real traffic, device performance and thermal limits, accessibility on hardware, installing over a previous APK on a phone.
