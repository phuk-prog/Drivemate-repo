# Destination pins and GPS delivery hardening

Base: cfc0246d0df1d20b135e53d2ef16882822e36e37. Collected on development/app-improvements. No large test suite, emulator, Android build, APK or real-location collection was run.

## Destination pin behavior

The DriveMap interface now exposes a pin callback through the existing NativeMapController/NativeMapView; the app's sole renderer remains unchanged. Touch-and-hold converts the touched ground point using the same Mercator, bearing and tilt camera projection used for rendering. Bounds, non-finite inputs and invalid ground projection are rejected. Ordinary panning/pinching retain their existing handling. The map's accessibility long-click action offers the camera's centre.

The app shows the candidate marker and a confirmation with coordinates and access limitations. Cancel restores the original marker when the original destination/map/request generation still matches. Confirmation is rejected if that identity has changed. Active navigation, fresh reported movement, pending navigation start, searches, routing, downloads and destroyed/finishing screens block pin selection. A selected pin has no inferred address or main entrance. Existing route search, source verification, avoidance, boundary and endpoint-snapping constraints remain.

A pin can be selected without a fresh origin fix. It stays selected, requests GPS and waits for an accepted fresh fix before planning a preview. It never starts navigation automatically. New text search, selecting another destination or clearing navigation removes the waiting request. Pending pin state is screen-session state, not newly persisted process-recovery state.

## GPS improvements implemented

1. Reject stale (> existing 20-second navigation-age limit), future wall/elapsed timestamps and invalid coordinates before advancing the hub's delivery watermark or cache. Invalid updates cannot poison ordering and block the next valid measurement.
2. Order and deduplicate provider measurements by Android elapsed-realtime nanoseconds when both measurements supply them. Wall-clock-only measurements must strictly advance; the hub no longer treats a delayed rewind of over a minute as a clock reset.
3. Keep ordering across browse/navigation provider re-subscriptions, preventing duplicate cached measurements from being delivered again after a mode change.
4. Recheck cache age when a newly attached screen's queued replay actually executes (existing 3-second replay limit). Recheck live screen delivery age before executing queued prepared work.
5. Copy Location objects at cache, export and screen/engine boundaries. A consumer modifying its delivery cannot change the hub cache or another consumer's fix.

These changes harden provider/cache delivery, not satellite reception or physical accuracy. Existing FixQualityPolicy, source ranking, approximate-permission handling, map matching, arrival and guidance-confidence checks remain independent. Downstream components still use wall-clock timestamps in several places; this is not a complete navigation-clock migration or a claim of uninterrupted guidance after clock changes. Actual provider registration, radio behavior, GNSS reacquisition, permissions and background/device lifecycle need device evidence.

## Focused evidence

- `python3 -m unittest discover -s tools -p test_pin_gps.py`: 87 assertions pass using production pin projection and GPS delivery policy. Tests projection round trips at multiple rotations/tilts, invalid coordinates/pixels, timestamp bounds, duplicates/reordered fixes, monotonic ordering after wall rollback, legacy wall-only ordering, freshness and future-watermark poisoning.
- `python3 -m unittest discover -s tools -p test_location_hub.py`: 20 assertions pass against the actual LocationHub with deterministic host Android adapters. Covers isolated mutable deliveries, cache export copies, duplicate/future/invalid/old measurements, stale queued replay, recovery after rejected measurements, fresh screen replay and duplicate preservation across mode changes. Providers/handlers are simulated; this is not actual Android execution.
- Existing focused regressions: 72 voice policy/controller assertions and 78 settings/avoidance assertions pass. Total: 257 assertions.
- Python syntax and whitespace checks pass. Engineering semantic tooling tests pass (11). The generic repository scan still reports twelve pre-existing binary-review findings; all flagged files' Git object hashes match the exact base. This is not a passing full scan, and no binary approval or suppression was added.

Android compilation, physical long-press/pinch/accessibility behavior, rendered-pin alignment, pending-pin lifecycle and real GPS/provider/service behavior remain pending. No new maps, accuracy claim, battery test, Android Auto change or release/signing gate change. Rollback: revert this development commit; no stored-data migration is required.

No new percentage is assigned without a prior pin/GPS baseline or device evidence. Existing provisional category scores remain unchanged; next lowest included categories remain ETA/traffic, routing coverage and code maintainability at 60%.
