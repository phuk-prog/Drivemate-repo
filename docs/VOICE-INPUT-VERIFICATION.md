# Voice input and maintainability improvement

Base: 1f2e07b3515849b91bc6d154981f778dfb812097 on development/app-improvements. No Android build, device recognition, emulator, full preflight or APK run was performed; the user requested focused checks only.

## What improves

Previously, the activity immediately searched the recognizer's first phrase. It accepted an empty/invalid first result, exposed no recognition alternatives, and had no pending-session/result guard.

The microphone flow now discloses the Android speech service's potential audio processing before launch. It requests UK English, up to five results and offline recognition, without claiming offline processing is guaranteed. No direct microphone recording, new permission or new speech provider is added. Recognition availability/accuracy and permission prompts belong to the phone's speech service.

Recognised text is reviewed before searching. A single usable hypothesis has a Search confirmation; multiple hypotheses are offered for selection. No recognition result starts a route. Text processing trims/collapses whitespace, removes case-insensitive duplicates and rejects controls, format characters, invalid surrogate characters, empty/one-character or over-100-character phrases. Processing is bounded to twenty input hypotheses and five outputs; non-string elements are ignored. Addresses are not guessed or corrected into potentially different destinations.

Launch, returned-result acceptance and final selection all check the activity's navigation/calculation/lifecycle state. Pending duplicate launches, unsolicited results, old selection dialogs and repeated selection callbacks cannot submit a query. Pending-recognition state is saved/restored through the activity Bundle. Cancellation keeps destination input unchanged. Missing service, denied launch, malformed/empty result and unrecognized result code provide a typing/retry fallback. Cancellation does not show an error.

## Maintainability scope

VoiceSearchController owns Android intent/dialog behavior behind a small Host interface. VoiceSearchPolicy owns bounded text processing and a pure Java Session. MainActivity delegates launch/result events, saves pending state and provides navigation-state/search callbacks. This isolates speech behavior from the activity's route and guidance code and allows focused tests without an APK. No broad activity rewrite is claimed; other activity responsibilities remain large.

## Evidence and limits

`python3 -m unittest discover -s tools -p test_voice_input.py` passes:

- 37 assertions exercise the production policy/session with invalid text, Unicode whitespace/control characters, bounds, duplicate hypotheses, stale/duplicate selection, pending state and recreation-state restoration.
- 35 assertions execute the actual controller against host-only Android UI adapters, covering disclosure, intent options, confirmation, alternatives, pending/unsolicited/stale/blocked results, cancellation, launch failures and restored pending state. These adapters compile the controller but do not verify actual Android APIs or lifecycle behavior on a device.

Existing host regressions pass: 78 settings/avoidance assertions and 28 freshness/storage assertions. Python syntax and whitespace checks pass. The generic repository scan still reports the twelve pre-existing binary-review findings (glyph PBFs and an MVT fixture); each flagged file's Git object matches the exact base. Those findings are not approved, suppressed or reported as a passing scan. Engineering semantic tooling tests also pass (11).

Actual Android compilation, screen recreation/recognizer-return sequencing, TalkBack/large-text dialogs, recognizer availability/permissions and spoken-address accuracy remain unverified until the requested full verification phase. No successful-voice-recognition rate or road-readiness claim follows from host fixtures. Reverting this commit restores the former flow; no destination/map data migration or release-policy change is required.

Provisional expert maturity: voice input 55% → 65% (+10 points), code maintainability 55% → 60% (+5 points). These are estimates, not measured reliability or competitor scores. Next lowest included categories: ETA/traffic, routing coverage and code maintainability, tied at 60%. Android Auto and battery testing remain excluded. Main/release integration and APK creation remain deferred.
