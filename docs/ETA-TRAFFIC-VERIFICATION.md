# ETA and traffic awareness — focused improvement

Scope: implementation and focused host checks only. Public app branch feature/route-avoidance; base 88a62599f8a260a5773814208b92f42fd1451b80. Previous route-avoidance changes retained. No changes to signing, map data, external services or credentials.

## Changes

- Native graph results retain cumulative real travel seconds per route node. Search penalties are excluded from this timing.
- NativeRegionalRouter builds an immutable timing profile on the exact route geometry. Route construction rejects a supplied profile whose length or total duration disagrees with the route.
- Guidance calculates remaining time by interpolating in the current segment, retaining full timing of the segments ahead. A fast road already completed cannot flatten slower roads ahead. Observed speed remains available for other guidance/camera uses but does not extrapolate current-road speed across the entire remaining journey.
- Routes with no segment timing use their provider summary proportionally. No detailed provider timing is invented. This remains an estimate, not a continuously predictive congestion ETA.
- Route comparisons use the same remaining-time model. Quantified traffic-based savings require recent traffic on both routes. Missing/stale traffic remains unverified.
- Driving summary and preview identify estimates with no live traffic, recent traffic estimates with age, and outdated traffic. The existing eight-minute expiry is centralised. Watchdog updates the label and clears stale route traffic colours on the UI thread, including when no new GPS fix arrives; GPS uncertainty controls still apply.
- Road-context traffic alerts, timeline and delayed UI decisions check actual source freshness. Online/local geometry merging retains the original traffic timestamp; constructing a merged route cannot renew stale data.
- Refresh control wording no longer promises traffic-aware routing for local-only estimates.

Example: 10 km planned at 300 seconds followed by 1 km at 300 seconds. At the 10 km point the remaining baseline is now 300 seconds, instead of the roughly 55 seconds produced by whole-route distance scaling without observed-speed adjustment. This synthetic regression illustrates model correctness, not measured real-road ETA accuracy.

## Focused evidence

Commands:

1. `python3 -m unittest discover -s tools -p test_eta_traffic.py` — passed; 31 Java timing/freshness assertions.
2. `python3 tools/run_route_avoidance_graph.py --json-source <JSON-java>/src/main/java --test eta` — passed; 12 assertions executing real route constructors and online/local route merge, including stale timestamps and invalid profiles.
3. Same graph runner without `--test eta` — passed; 34 assertions including cumulative production edge timing and the earlier avoidance regressions.
4. `python3 -m unittest discover -s tools -p test_route_avoidance.py` — passed; 77 avoidance/settings/fallback assertions.
5. `python3 tools/check_native_base.py` and `git diff --check` — passed.

Host integration uses external verification-only JSON-java source at 1582e72dc54001f5c3847f64acb3209191dbe00d. No app dependency changed. Android clock/log adapters and fail-if-called SQLite adapters are limited to the existing host runner; production routing/timing domain code is compiled and executed unchanged by the harness. New RouteTimingTest JUnit coverage is also included for the future Android/JVM suite, but that Gradle suite was not executed here.

Deferred: Android compilation, on-device layout/accessibility, UI-thread/GL expiry transitions, end-to-end reroute comparison, genuine traffic API calls, congestion calibration and real-road validation. No APK, emulator, endurance/battery run, full suite, CI dispatch or remote push. Existing main CI does not validate this working tree. Score remains provisional.

## Score update

ETA and traffic awareness: 40% → 60% (+20 percentage points). Improvement credits timing fidelity, source/freshness disclosure and regression proof. It does not claim a new live traffic feed, national congestion-aware routing or measured ETA accuracy. Next lowest included category: documentation and user expectations, 45%. Android Auto and battery testing remain excluded by the user.

Rollback: revert this ETA/timing change set; no data, preferences or signing migration required. Route avoidance is independent and should be preserved.
