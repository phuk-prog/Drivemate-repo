# DriveMate repository responsibilities

- **Public app repository (this repo):** Android source, app PRs, automated app tests, and debug compile checks. No signing credentials or APK distribution.
- **Private release repository:** verifies release provenance, checks requirements, and exclusively builds, signs and distributes official APKs. Keep its existing validation and signing gates until equivalent checks on the exact source being released have been verified.
- **[DriveMate Map](https://github.com/phuk-prog/Drivemate-map):** source data, map tiles, regional packs, routing data, and their generation and verification. Use immutable dated map assets and checksum pins.

Public CI passing shows that the checked-out public source passed its checks. It does not approve a different private revision, a signed APK, or real-road use. Before using public results as a release gate, record and verify the exact public source revision and content going into the private build; missing or mismatched evidence must block release. Existing publication/version guards stay in the release repository.
