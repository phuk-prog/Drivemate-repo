# Mapped road avoidance — focused implementation

Public repository: phuk-prog/Drivemate-repo. Branch: feature/route-avoidance.
Base: 88a62599f8a260a5773814208b92f42fd1451b80. Analysis/implementation date: 4 December 2026.
Scope: implement and run focused checks only. No APK, Gradle build, emulator, endurance, map rebuild, release, push or signing operation.

## Result

Settings → Routes and traffic → Avoid roads saves independent exclusions for motorways (including links), ferries and mapped unpaved roads. Changes require the current preview/navigation to be cleared first; the Save callback rechecks that constraint. Default values are false, preserving existing unrestricted behaviour.

Existing unified regional JSON packs retain source-way tags in features. The routing engine indexes those tags by original way ID and applies exclusions both to endpoint snap eligibility and every candidate search edge. Initial routes, alternative-route penalties and reroutes use the same immutable options object. There is no graph-schema change, new app dependency, provider migration or map-pin change.

Restricted requests cannot enter the optional provider fallback, which does not accept these options. Missing way/classification tags fail explicitly; no unrestricted route is substituted. Multiple regional candidates can be tried without relaxing options. If all available roads are excluded, routing returns an error.

Unpaved means mapped surface values (including mixed surface values) or mapped grade2–grade5 tracks. Untagged/unknown surfaces may remain; the UI says “Mapped unpaved roads” and explains that limitation. This is not a claim that every remaining road is paved, passable or road-validated. Historical binary/routing-only packs without tags remain usable with default options but cannot honour restricted requests.

## Focused verification

Passed:

- `python3 -m unittest discover -s tools -p test_route_avoidance.py`: 77 real Java assertions covering independent options, links, ferry, surface/track types, unknown data, fallback failure propagation and all 40 settings-group indices.
- `python3 tools/run_route_avoidance_graph.py --json-source <JSON-java>/src/main/java`: 26 assertions executing production DmTileEngine search over tiny deterministic graphs. Covers unrestricted shortest path, each exclusion, repeat/reroute, no options leaking to default searches, no invented reverse edge, missing metadata, all-forbidden graph, combined options and alternative penalties.
- `python3 -m unittest discover -s tools -p test_native_first.py`: 2 existing native-first/departure policy tests.
- `python3 tools/check_native_base.py`: native ownership, preference-aware fallback and own-renderer contracts.
- `git diff --check`: clean.

The graph proof compiles production domain code on a host JVM with real JSON-java source at verification checkout 1582e72dc54001f5c3847f64acb3209191dbe00d. Test-only Android clock/log adapters are used. SQLite APIs throw if called; no graph search or routing policy is stubbed. The runner does not download dependencies or package an app. Pass the source directory explicitly when reproducing it. This does not establish Android device/runtime compatibility.

One initial static ownership check failed because it expected the old constructor and direct fallback call text. The check now follows the explicit options constructor and the behaviour-tested preference-aware fallback gate, retaining all ownership/consent checks. Append-only evidence is in route-avoidance-verification.jsonl.

Deferred/unavailable:

- Full Android compilation and existing JUnit suite: Gradle distribution/Android toolchain unavailable locally; not rerun.
- Device UI interactions, persistence after restart, on-device routing/performance and road acceptance: pending.
- No new remote CI evidence exists for these local changes. Existing green main evidence does not validate this branch.

## Manual acceptance remaining

Open the new setting with no route, toggle each option, Save and reopen/restart. Cancel must not persist changes. While previewing, calculating or navigating, the setting must refuse changes. Compare a real mapped motorway/local-road choice, ferry alternative and paved/unpaved choice; repeat after missed turns. A missing-tag pack must explain unavailability; restricted routing failure must never trigger the unrestricted provider. Check TalkBack, small screens and long selection labels. Confirm default journeys are unchanged.

## Rollback

Revert the route-avoidance changes on this branch. Saved booleans can remain inert; no map/data or signing migration is required. No modifications were made to the map or private APK repositories.
