# Regional coverage recovery

Implemented on the app development integration branch, based on 0a5cecc48b8aefb7c3d2bbe458eb2c5d01d42c67. This is a limited recovery improvement, not new national coverage.

## Problem and change

Previously, loading any covering regional candidate could abort the whole candidate list. A damaged built-in manifest could hide a healthy downloaded area; a damaged downloaded manifest could hide an already opened healthy area. During planning, an I/O or malformed-data failure in one graph could also abort before another covering graph was tried.

Candidate loading now retains independently verified healthy areas when another candidate has an I/O or JSON-data failure. If none opens, an actionable routing-area error is returned. Planning can continue to another covering graph after those same data failures. Sorting has a stable area/id order. A route is recorded as successful only after conversion has completed.

Checksums, manifest contracts, source provenance, boundary checks, avoidance settings and directed road search still apply to every graph. No graph fragments are joined, no missing connections are inferred, and no network provider fallback is introduced. The existing newest-installed-per-area selection remains; the app does not silently select an older version of the same area after a damaged newest install. Unrelated programming exceptions propagate. Interruptions stop further candidate attempts.

Scope: existing installed, overlapping, independently verified regions. Installing a new area after an attempted download fails still uses the existing single-download policy. No new map data, map pins, display renderer, release gates or approval status changes.

## Focused evidence

- `python3 -m unittest discover -s tools -p test_regional_coverage.py`: 14 Java assertions pass using production candidate handling. Covers first/last damaged candidate, stable ordering, all-bad/empty lists, original failure cause, null rejection, unexpected exception propagation, cancellation and interruption.
- `python3 tools/run_route_avoidance_graph.py --json-source ../verifier-json/src/main/java --test coverage`: 6 production graph assertions pass. A real manifest-checksum failure and malformed metadata are rejected while another integrity-checked graph remains usable. Real DmTileEngine calculation excludes motorway ways, preserves edge timing and rejects a reverse route with no directed connection; interruption stops the engine. Synthetic graph fixtures and host Android clock/log adapters are used, not an Android device.
- Same graph runner with `--test avoidance`: existing 34 production graph assertions pass.
- `python3 -m unittest discover -s tools -p test_route_avoidance.py`: existing 78 policy/settings assertions pass.
- Engineering tooling semantic tests: 11 pass. Whitespace/Python syntax checks pass.
- The generic full-repository scan reports 12 binary-review findings for existing glyph PBFs and an MVT test fixture. Running it against a clean checkout of the exact baseline produces the identical 12 findings. They are not newly introduced, approved, suppressed or treated as a passing scan.

The all-repository/Android preflight, build, emulator, national data and APK runs remain deferred under the user's focused-check-only instruction. NativeRegionPacks/NativeRegionalRouter Android integration and on-device data recovery are pending; host graph/policy evidence is not proof of road readiness. Rollback: revert this development commit; no installed data migration is required.

Provisional routing-coverage maturity: 55% → 60% (+5 percentage points). This credits recovery of blocked existing coverage, not a measured increase in geographic coverage or comparison test score. Next lowest included categories: voice input and code maintainability, 55% each. Android Auto and battery testing remain excluded.
