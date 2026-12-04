# Map freshness and publication improvement

Status: implemented on the development integration branch; no Android build, emulator, APK, national map build or live publication run. App base: 59dff81578bbe7c9a3d7fe0e70b5cb358af87e47. Map base: 2d18647c92edeae67a2fc38a02edd5704651a934.

## App behavior

Settings → Offline maps → Map freshness and updates separates source replication time, catalog publication time, last attempted/successful catalog check, active display release and available display release. It lists installed routing areas and available regional updates. Dates absent from matching source metadata are Unknown; release names and download times are never substituted for source age. Manual checking fetches metadata, not map packs. Existing verified maps remain in use. A display update downloaded for a later run is described as active after restart.

The verified catalog and detached signature are now persisted together in a bounded envelope with a flushed, synced temporary file and atomic replacement. An unsuccessful/unsupported atomic move leaves the previous pair intact. Every stored pair is signature-verified and parsed before use. Existing separate files remain a verified migration/recovery fallback. Failed checks retain the old catalog and do not suppress the next recovery attempt for twelve hours. Clock rollback makes the next check due.

## Paired map-tool changes

The map branch carries optional actual source replication time from the restored verified source manifest through the display catalog into the signed phone catalog. It saves shard checkpoints after each leaf, retains failure reports as Actions artifacts and rejects incomplete checkpoints at both the shard guard and catalog builder. Local --resume is explicit: it requires matching source, output tag, builder fingerprint and shard identity, and checks ZIP size/hash and manifest identity/hash before reuse. It requires retained local ZIP files; this does not automatically recover ZIPs across fresh GitHub runners. Existing bounded failed-job recovery and signed publication rollback remain unchanged.

Long subprocess errors retain the beginning and end; classification examines the full output. Arbitrary process signals no longer all count as memory failures. The earlier failed job's true root cause remains unproven.

## Focused evidence

- App: `python3 -m unittest discover -s tools -p test_map_freshness.py` — passes, 28 Java assertions using production storage/status code and real host filesystem replacement. Includes injected atomic-move failure retaining both old bytes, replacement, truncation, trailing bytes and oversized envelope rejection.
- App: `python3 -m unittest discover -s tools -p test_route_avoidance.py` — passes, 78 existing settings/policy assertions, including the new settings count.
- Map (from tools/): `python3 -m unittest test_map_freshness test_uk_region_packs test_map_catalog test_map_refresh_guard test_publish_map_catalog` — 39 tests pass. Includes interrupted shard checkpoint/resume, no duplicate rebuilt pack, changed identity/missing/tampered ZIP rejection, incomplete publication rejection, timestamp validation and existing signature/publication rollback checks. Extraction/leaf subprocesses use fixtures; no full UK data processed.
- Python compilation, workflow YAML/heredoc parsing and whitespace checks pass.

Host checks do not establish Android filesystem behavior, device presentation or end-to-end publication success. Run the Android checks and full release gates when requested, then validate a real refresh before treating publication reliability as proven. No acceptance gate, map pin, signing key or road-approval status is changed.

Provisional maturity: map freshness/publication 50% → 70% (+20 percentage points). This is an assessment, not a measured reliability or competitor percentage. Next lowest baseline categories: routing coverage, voice input and code maintainability, 55% each. Android Auto and battery testing remain excluded.
