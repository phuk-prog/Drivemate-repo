# DriveMate repository responsibilities

- **Public app repository (this repo):** Android source, app PRs, automated app tests, and debug compile checks. No signing credentials or APK distribution.
- **Private release repository:** verifies release provenance, checks requirements, and exclusively builds, signs and distributes official APKs. Keep its existing validation and signing gates until equivalent checks on the exact source being released have been verified.
- **[DriveMate Map](https://github.com/phuk-prog/Drivemate-map):** source data, map tiles, regional packs, routing data, and their generation and verification. Use immutable dated map assets and checksum pins.

Public CI passing shows that the checked-out public source passed its checks. It does not approve a different private revision, a signed APK, or real-road use. Before using public results as a release gate, record and verify the exact public source revision and content going into the private build; missing or mismatched evidence must block release. Existing publication/version guards stay in the release repository.

The public check is **DriveMate public tests** (`.github/workflows/public-tests.yml`). Its `build`, `replay` and `security` jobs cover the Android build, unit/host checks, lint, emulator navigation replay, reviewed dependency locking and OSV scanning. Use the results of the exact successful **push to public main** for release evidence; a PR, manual run or staging-branch result is not a substitute. Public CI uploads only test evidence, never APKs.

The emulator replay measures an explicit tap on Start after the route preview draws. Keep the existing 2.50-second startup budget; if it fails, compare preview draw, Start handling and driving draw timings in the replay log before changing app behaviour.

## Efficient CI and failure feedback

CI failure learning uses trusted default-branch code and read-only permissions. It compares hashed stage fingerprints with up to 30 retained reviews, deduplicates attempts of the same run, and reports unavailable history. Only JSON metadata is retained for 90 days; no raw logs, job/step names, journeys or credentials. A recurring stage is a diagnostic hint, not a confirmed cause. Fixes still require a minimal executable regression; the system never weakens tests or retries blindly. The learning workflow becomes active after merge.

All existing acceptance checks remain required. Changes are reversible by reverting this PR. Runtime improvements must be measured on comparable CI runs; no timing improvement is claimed from local host checks.
