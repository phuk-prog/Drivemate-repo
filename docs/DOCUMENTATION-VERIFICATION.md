# User documentation and messages — focused verification

Scope: update the public app working tree's help, public README, user guide and actionable error messages. Existing route-avoidance/ETA changes retained. No APK, Android build, emulator, endurance, map workflow, release or remote push.

## Changes

- Settings item 13 is now “Help and about DriveMate”; its About dialog uses AppHelp.ABOUT and opens AppHelp.GUIDE through “Using DriveMate”. No new settings index or navigation capability is introduced.
- About/help describes local map/routing ownership, regional coverage, optional consented online services, traffic estimate age and screen-off navigation with process-death limits.
- USER-GUIDE.md distinguishes display maps, regional routing and optional online data. It covers setup, preview/Start, avoidance, unknown surfaces, ETA, voice/audio, background operation, privacy and troubleshooting.
- README links to that guide and explicitly distinguishes the current unbuilt working branch from an installed signed release.
- Coverage errors no longer promise that internet access supplies missing routing coverage. Missing-tag avoidance and no-allowed-route failures take precedence over generic coverage messages and give different recovery choices.
- Optional-service consent text explains restricted-request fallback behaviour and separates nearby incident reports from traffic-aware local routing.
- Map-download messages no longer promise instant rendering or measured speed improvements.

## Verification

Passed:

- `python3 -m unittest discover -s tools -p test_user_messages.py`: compiles the actual AppHelp/RouteMessages/TrafficTimingPolicy classes; 9 real Java failure-path assertions, including network-versus-coverage, avoidance precedence and no raw-error leakage.
- Public README/user-guide local-link check: 7 links resolve.
- `python3 -m unittest discover -s tools -p test_eta_traffic.py`: existing 31 timing/freshness assertions still pass after message changes.
- `python3 tools/check_native_base.py`: ownership/renderer/consented-fallback checks pass.
- `git diff --check`: passed.

The existing RouteMessagesTest JUnit file also has new coverage/avoidance cases for the later Gradle suite; that suite was not run. Manual source review compared the wording against NavigationService, NativeRegionPacks, NativeEnhancementPolicy, RoutePreferences, TrafficTimingPolicy and current UI controls.

Pending: Android compilation and actual dialog rendering, small-screen/TalkBack usability, and final wording review against the exact APK to be released. The private release repository README remains unchanged; it requires a coordinated update when these local source changes are integrated, rather than claiming an unbuilt feature is already distributed. No claim that every historical document has been revised.

## Provisional score

Documentation and user expectations: 45% → 75% (+30 percentage points). Credit is for accessible current-source help, coverage/traffic clarity and actionable failure messages. Remaining gaps are device presentation, exact-release alignment and private-release README synchronisation.

Next lowest included categories: accessibility and large text, 50%, and map freshness/publication, 50%. Accessibility is the next app-focused item; map publication is tied at the same baseline. Android Auto and battery testing remain excluded.

Rollback: revert this documentation/message change set while preserving previous routing and ETA changes. No preferences, map files or signing migration are involved.
