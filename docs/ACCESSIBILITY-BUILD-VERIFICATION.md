# Accessibility and combined APK candidate

Candidate version: 2.3.16 (200043), advanced with tools/bump_release_version.py. Base: 88a62599f8a260a5773814208b92f42fd1451b80.

Changes include the earlier avoidance, ETA and user-help improvements, plus: 48dp minimum controls, a font-aware wrapping trip action grid, larger recent-delete/music/settings actions, flexible heights, clearer recent and quick-destination labels, and enforced main-screen label/target assertions. Small-text/truncation findings remain reported; this is not a claim that every screen or contrast combination is accessible.

Focused sizing/reflow policy: 10 assertions passed. The host suite before adding this new policy test passed 40 tests. Combined route/ETA graph proofs are recorded separately. Version/map pin/native architecture checks pass. Full Android build was attempted with `./gradlew --no-daemon :app:testDebugUnitTest :app:lintDebug :app:assembleDebug` and stopped before compilation: Gradle distribution download failed because the network route was unavailable. No Android SDK is installed on PATH. No APK, full Android unit/lint result, device audit, signing proof or road acceptance is claimed locally.

Official installable APKs are produced only in the private release repository from trusted main after exact-source and signing gates. Public PR tests compile/debug-check the proposed source but do not distribute APKs. No gate may be weakened, signing identity replaced or old APK represented as containing these changes.

Accessibility maturity estimate: 50% → 70%, pending Android/device proof. Next lowest included category: map freshness/publication, 50%. Android Auto and battery testing remain excluded.
