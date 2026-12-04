# DriveMate Android: public source and tests

This repository is the public home for the DriveMate Android source, changes to the app, and automated app tests. The separate private release repository alone builds and distributes official signed APKs. The [DriveMate map repository](https://github.com/phuk-prog/Drivemate-map) publishes map data and the tooling that produces it.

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
