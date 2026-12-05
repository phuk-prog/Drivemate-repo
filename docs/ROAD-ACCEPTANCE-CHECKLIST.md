# Physical-device acceptance checklist (owner)

Phase 0.2. Cannot be done in CI or by code changes: run on a real phone, parked or with a passenger operating it. Record app version, device, date and a short note or screen recording for each line. A simulator or replay result is not road validation.

- [ ] Install over the previous signed APK (same certificate); settings and saved places survive.
- [ ] Roundabout: correct exit announced and drawn (single and multi-lane).
- [ ] Motorway: join, lane keep, exit wording, speed-limit display.
- [ ] GPS loss (tunnel/underpass): marker continues, recovers cleanly, no false reroute.
- [ ] Missed turn: reroute time and message.
- [ ] Route refresh / faster-route offer (Automatic and Ask first).
- [ ] Lane guidance where OSM has lane tags; nothing invented where it has none.
- [ ] Day and night styles; landscape; large font; TalkBack on guidance screen.
- [ ] Cold start: time to first map and first offline route.
- [ ] Crash reports: turn on, confirm the log shows only date, version and class names; clear it.
