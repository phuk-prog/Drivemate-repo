# GPS system pass — 2.3.17 / 200044

Base: 8ccb693f50c0f56401693b2c97997b3b14129fae. The user authorized main integration, full tests, emulator verification and a signed APK after this pass.

## Changes

Live-fix age, quality samples, smoothing, route matching, arrival confirmation, GPS-loss detection, route-update freshness, parking freshness and display-only bridge anchors now use Android elapsed-realtime measurement time. Legacy fixes without elapsed metadata use a stable process wall-to-monotonic offset and conservative wall-age fallback; a legacy provider without elapsed time cannot guarantee recovery across arbitrary clock changes. Calendar ETA, downloaded traffic metadata, saved trip dates and remembered overview areas remain wall-clock based. A valid monotonic measurement is not rejected merely because its wall date differs after a clock correction. Negative/future monotonic times and missing wall dates are rejected.

Heading fusion requires medium/high sensor accuracy, monotonic observation time no older than two seconds, and a valid learned offset. Low accuracy invalidates the learned offset; reliable measurements must relearn it. Out-of-order sensor observations do not replace newer observations. Delayed queued yaw updates are rejected. This remains display-only; it never becomes confirmed road/lane guidance.

The location UI names Good fix, Low accuracy, Estimated (no GPS) and GPS lost, retains numeric accuracy/satellite details and supplies an accessibility description. Good raw GPS does not imply a confirmed road match; the UI says when matching is still being checked. Estimated tunnel positions stay explicitly labelled and bounded.

Provider registration failures are isolated for unsupported providers. A worker-side five-second check adds network fallback after an eight-second stall in useful fixes (normally the ten-second check); a failed recovery is bounded to thirty-second retries. GPS/fused providers are not torn down simply to add network fallback. Disabled/re-enabled missing providers can be registered again. Permission revocation stops recovery and subscriptions. Existing location-quality and navigation-confidence filters still apply to fallback data; network positioning does not become verified GPS merely because it is available.

## Evidence before remote integration

- `python3 tools/run_gps_system_checks.py --json-source ../verifier-json/src/main/java`: 32 policy and 19 production integration assertions pass. Actual LocationHub registration and NavigationPositionEngine are exercised with host Android adapters. Includes stalled fused provider, one-time network fallback, no GPS restart, unsupported fused registration, monotonic samples after wall rollback and stale-fix rejection.
- Existing pin/GPS policy: 87 assertions pass. LocationHub delivery: 20 assertions pass. Source expectations now explicitly distinguish a valid monotonic timestamp after wall correction from a future monotonic timestamp.
- Canonical preflight: all repository host contracts, semantic tooling tests and whitespace checks pass; local Android build unavailable because the SDK/Gradle toolchain is absent. Generic binary-review scan still flags the twelve existing glyph/test binaries. These are recorded, not approved or represented as a passing scan. No new binaries or gate exemptions were added.
- `GpsSystemScenarioTest` is added to the real Android offline acceptance stage: synthetic monotonic-clock rollback through NavigationFixProcessor, parallel-road ambiguity, three-observation reacquisition and explicitly estimated/bounded tunnel bridging. Execution results must be taken from the exact CI run; merely adding these tests is not a pass.

Physical-phone reception/urban-canyon accuracy and a real tunnel drive remain pending. Emulator/synthetic tests cannot certify those. Android Auto and battery benchmarking are outside this change. No dependency/map pins, source-provenance checks, certificate checks or release gates are weakened.

Rollback is a revert of the integration commit with a later release version if an APK has already been distributed. No user-data migration is required. Existing pin, voice, regional recovery, avoidance and map-freshness work remains included in this release candidate.
