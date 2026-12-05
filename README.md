# DriveMate Android: public source and tests

This repository is the public home for the DriveMate Android source, changes to the app, and automated app tests. The separate private release repository alone builds and distributes official signed APKs. The [DriveMate map repository](https://github.com/phuk-prog/Drivemate-map) publishes map data and the tooling that produces it.

## Using the app

Start with the [user guide](docs/USER-GUIDE.md), also summarised in **Settings → About and diagnostics → Help and about DriveMate → Using DriveMate**.

- DriveMate uses its own map renderer and local regional routing. Visual map downloads and routing areas serve different purposes.
- Offline search and routing depend on installed coverage. Internet access alone does not guarantee a missing regional route becomes available.
- Active navigation can continue with the screen off or another app in front; Android process termination can interrupt it.
- Opt-in crash log (Settings → Crash reports) keeps only date, version and code names on the phone; nothing is sent.
- Local ETA is an estimate without live congestion prediction. Optional TomTom fallback/incidents require explicit configuration and consent.

The current working-branch road-avoidance and ETA changes have focused host checks only. No new APK has been built or published; Android/device verification remains pending. See the [improvement ledger](docs/APP-IMPROVEMENT-SCORES.md) and [ETA evidence](docs/ETA-TRAFFIC-VERIFICATION.md). These descriptions must not be taken as capabilities verified in an already installed APK.

## Development

Use JDK 17 and Android SDK platform 35. The Gradle wrapper pins the build toolchain. From the checkout:

```sh
python3 tools/check_release_version.py
python3 tools/check_map_lock.py
python3 tools/fetch_pinned_map.py
./gradlew --no-daemon :app:testDebugUnitTest :app:assembleDebug
```

The public GitHub Actions workflow runs the build, unit tests, Android lint, navigation replay and dependency checks on pull requests and main. It uses no signing credentials and does not publish APKs. See the [repository workflow](docs/REPOSITORY-WORKFLOW.md) for the release handoff and [historical notes](docs/HISTORY.md) for earlier changes.

Automated results are engineering evidence, not physical-road validation. Do not rely on a test build for driving.

## Licence

Original DriveMate app code is proprietary and source-visible; see [LICENSE.md](LICENSE.md). The separate map repository documents its OpenStreetMap data licensing and attribution.
