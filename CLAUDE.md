# Drivemate-app (Android, Java, Gradle 8.9 wrapper)

Orientation so sessions don't need to rediscover the repo. Keep this file short.

## Where things are
- `app/src/main/java/com/drivemate/app/` — all app code. `MainActivity.java` (~3,200 lines) still holds guidance/location state; settings, destinations, parking, review, home panel, road context and guidance dialogs live in `*Controller.java` / `GuidanceDialogs.java` (they reach activity state through field `a`). Grep first, then Read with offset/limit.
- `app/src/test`, `app/src/androidTest` — unit / instrumented tests.
- `tools/` — release, version and lab scripts (Python/shell). `tools/test_*.py` are their tests.
- `docs/` — ~60 historical design notes. Read only the one named in the task; start from `docs/REPOSITORY-WORKFLOW.md`.
- `.github/workflows/` — test CI only; edit only when the task is about CI. All tests run here. APKs (temp-signed and signed releases) are built only in `phuk-prog/Drivemate-apk`, whose workflows check out this repo; nothing here may build or upload an APK.

## Rules of thumb (token saving)
- Old release notes are in `docs/HISTORY.md`; don't read them or `docs/archive/` (old RC notes) unless asked.
- Grep for the symbol first; don't open whole files or list `docs/`.
- Release versions: `python3 tools/bump_release_version.py VERSION` (preview; `--apply` to write). Never hand-edit the version register.
- Don't edit dependency lockfiles by hand; they come from CI.
- Cross-repo map data lives in Drivemate-map; pinned by hash (`check_map_lock.py`).
- Run only the narrow test you need (`./gradlew :app:testDebugUnitTest --tests <Class>`), not the full suite.
- Driving: the owner lifted the preview-only guard (`NavigationStartPolicy.LOCAL_ROUTES_PREVIEW_ONLY=false`); local routes can be started. Routing data is owner-approved, not independently road-validated. Keep the integrity checks (dependency lock, map-lock hashes, wrapper checksum, action pins, signing environment).

## Native integration note
Map display goes through the `DriveMap` interface, implemented only by DriveMate's own GPU engine (`NativeMapController` + `GlBaseView`). Owner decision (2.3.1): no MapLibre or other map SDK and no second renderer; `tools/check_native_base.py` enforces it. GPU engine draws everything (map, names, markers, car) on its GL thread and runs the driving camera there (`DriveMap.followOnRenderThread`). GPS lives in `LocationHub` (process-wide) and a trip survives screen rebuilds via `TripSession`. Routing, guidance and search stay DriveMate-owned (NativeRegionalRouter); do not reintroduce provider routing/search adapters from PR #52. Documentation archive and read-deny rules remain.
