# DriveMate 2.3.14: optional TomTom fallback

Settings → TomTom fallback key opens API-key entry directly. Explicit enabling saves the key and consent; disabling removes both. The key is optional. Search, suggestions and routing try DriveMate first, then TomTom only when there is no local result and online fallback is enabled. Nearby traffic remains optional. Consent explains the network data sent.

This release uses existing bundled/installed offline map search and regional routing. The separate UK-wide address index is not included: the owner requested an APK first and index development afterward. Offline routing still needs one verified region covering the journey; no graphs are spliced. This release does not claim complete UK offline address coverage.

The release preserves the route-only hazard changes and approved replacement signing identity. Version 2.3.14 / 200041. Local Java tests cover local success without fallback requests, empty local results, failure fallback and preserved errors. API 34 instrumentation checks the actual key-entry UI, enabling a synthetic key offline, and removing it. Existing routing, map and hazard replay gates remain enabled.

The canonical scripts/unified_preflight.py is absent. Local Gradle distribution download is blocked by the execution-host network; GitHub provides Android JVM/lint/build and emulator evidence before promotion to the APK repo.
