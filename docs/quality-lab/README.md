# DriveMate quality laboratory

The permanent testing, benchmarking and improvement system for the existing app. It **extends** what was already here (unit tests, device tests, drive lab, display benchmark, F-Droid competitor replay lab, map-data verification workflows) rather than adding a parallel system.

Start here in any new session, then read `STATUS.md` (generated).

## Records (machine-readable, checked on every PR)
| File | What it holds |
|---|---|
| `inventory.json` | Every feature: components, how it works, status class, evidence, weaknesses, rating against the strongest competitor, next step |
| `modules.json` | The 43 requested specialist roles plus additions, each mapped to a real test/workflow or marked partial/missing, with inputs, outputs, success criterion and schedule |
| `backlog.json` | Improvement items with integer scores and an acceptance test |
| `STATUS.md` | Generated tables: `python3 tools/quality_lab.py --write` |

`tools/quality_lab.py --check` (run in `release-readiness.yml`) enforces these rules:
- Status is one of: excellent, good, adequate, poor, broken, incomplete, missing, unverified. "Excellent" or "good" needs evidence.
- A competitor rating of **superior** or **equal** needs a measurement (device, benchmark or owner-drive evidence). Marketing claims and code existence don't count.
- Every cited test or workflow path and every named class must exist. Drivemate-map paths are written `Drivemate-map:tools/...`.
- Backlog scores are integers 0–3 (complexity and risk 1–3). Safety-critical items rank first, whatever their score.

## Improvement cycle (every change)
1. Pick the top backlog item (`STATUS.md`). Safety-critical items come first.
2. Reproduce it and record evidence: a failing test, a measurement or an owner recording.
3. Find the root cause; compare at least two approaches when more than one is plausible.
4. Implement on a branch. Every confirmed defect becomes a permanent regression test.
5. Verify independently. CI gates must pass, and nothing may be relaxed to pass. The display benchmark compares against the base branch, and its route-visibility gate fails if the route vanishes. Safety-relevant changes need the owner's approval before release.
6. Keep the change only if the measurements say it is better. Update `inventory.json`/`backlog.json`, then `--write`.
7. Record decisions and rejected approaches below.

## Evidence sources
- **Unit:** `app/src/test` (pure Java), `tools/test_*.py`.
- **Device (emulator, CI):**
  - `DriveLabTest`: scripted drives with per-second checks, missed turn, U-turns, 2-hour soak.
  - `GpuEngineBenchmarkTest`: 20 fixed cameras × Stockport and Five Ways; map-area signatures, route share, timings. Since #123 the home panel is hidden during captures.
  - `NativeMapRendererDeviceTest`, `EngineComparisonTest`.
- **Reading results from a chat session:** artifacts can't be downloaded, so use `gh api .../actions/jobs/ID/logs` and then `python3 tools/display_evidence_log.py rebuild job.log OUT`, which gives per-view results, thumbnails and full-size PNGs of 5 key views.
- **Competitors:** `navigation-comparison-lab.yml` replays one trace through OsmAnd, Organic Maps, CoMaps, Navit and Navi (verified F-Droid APKs only). Commercial apps (Google, Waze) are compared only through the owner's own screenshots and recordings, never by scraping.
- **Map data (Drivemate-map):** UK graph and route verification, Valhalla build checks, and `compare_reference_lines.py` for metres-level geometry against a separately licensed reference.

## Measurement noise (A/A calibration, 30 Nov 2026)
Two benchmark runs of identical app code (#123 vs #124) gave:
- 0/20 changed views in both fixtures; at most 0.2% of signature cells moved (the limit is 1%);
- route pixels within 8% (the gate fires at a 75% drop);
- draw-time p95 up to +8 ms apart.

So: treat timing differences under ~9 ms as noise, and use 3-run medians on the same machine for performance claims.

## Decisions and rejected approaches (why)
- **Own GPU engine only (2.3.1).** No MapLibre or other map SDK, enforced by `check_native_base.py`. On the same CI phone it reached first roads within MapLibre's measured range.
- **Rejected: keeping extra routing tiles cached after route scans** (tried 12, then 4). It ran the 192 MB heap out of memory, so it was reverted. Fix the data format instead (binary road graph).
- **Correction:** the "5–7 ms faster" draw time reported for #122 is within timing noise (see above). It is not an improvement claim.
- **Rejected: whole-screen screenshot hashes as a visual-change signal.** The status-bar clock made 20/20 views "change" between identical runs. Replaced by map-area signatures (#119).
- **Found 30 Nov:** every benchmark capture from #115 until #119 showed the location-permission dialog. Permissions are now granted, and each capture asserts that the map window has focus.
- **Width-based (not alpha-based) road fading (#120).** With alpha, overlapping segments and round joints double-blend into dark spots.
- **All `highway=service` drawn thin (#122)** after the owner compared screenshots against OpenStreetMap. Display only; routing is unaffected.
- **Street names come from Shortbread `street_labels` (#122).** Shortbread `streets` features carry no names.
- **Privacy:** no analytics. The owner's comparison screenshots show their home, so they are never committed; findings are recorded as "residential Cheadle".

## Scope of the owner's master instruction (30 Nov 2026)
Received: sections 1–15 and the end of 31 to part of 48. Sections 16–30 (simulation/GPS replay system onward) and the rest of 48 were cut off in the paste; ask the owner for them before acting on those areas. What is in place now: audit (§3), lab structure (§5), module mapping (§6), improvement cycle (§7), feature ratings (§43, evidence-gated), prioritisation (§45), acceptance rules (§46) and knowledge base (§47). Statistical benchmarking (§44) exists for rendering (3-run medians, same-machine comparison); other areas still need it.
