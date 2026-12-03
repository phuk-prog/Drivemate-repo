# UK offline search and optional TomTom fallback

DriveMate searches its own bundled UK-wide SQLite index first. The index uses the same immutable, SHA-256-verified United Kingdom OSM PBF as the map build, including Northern Ireland. It contains mapped addresses, postcodes, streets and named places; OSM is not a complete register of every UK address. Search needs no GPS fix, key, network or installed regional routing graph. Coordinates represent mapped locations, not inferred entrances.

The APK build streams the national source through the reviewed map compiler pinned in `tools/prepare_stockport_unified_app.py`. The compressed database and manifest are bundled in the APK. At first use DriveMate verifies and unpacks it into app-private storage; it checks the installed database checksum once per process. All source attribution and source digest remain in the database and manifest. Search queries stay on the device.

Settings → TomTom fallback key opens key entry. Online use is disabled by default and requires explicit consent. Search, suggestions and routing try local computation before optional TomTom fallback. A successful local result prevents a fallback request. Nearby traffic reports remain an optional online enhancement. Disabling removes the saved key and consent. Fallback requests may send the query or route endpoints to TomTom; traffic requests send a nearby area box.

UK search coverage does not establish nationwide offline routing coverage. Local routing still requires a verified region containing the complete journey; regional graphs are not spliced. When no local route is available, the optional TomTom fallback may provide one while online.

Validation: local Java fallback-policy checks and route-hazard regressions pass. Map compiler tests execute real SQLite FTS4 queries using synthetic fixtures across four nations. GitHub runs the actual national source build, all JVM tests, lint and API 34 offline emulator acceptance. The device acceptance checks London, Edinburgh, Cardiff and Belfast without network, API key or GPS. Full source coverage and Android support are pending until those exact runs pass. `scripts/unified_preflight.py` is absent from these repositories; it cannot be reported as passed.

Rollback: restore the preceding app commit. Search assets are APK-local; this change adds no paid infrastructure, dependencies or signing identity.
