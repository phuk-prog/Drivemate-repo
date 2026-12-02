# GPU X — combined engineering candidate

This branch layers the performance, streaming, visual-quality, adaptive-performance
and validation phases in order on the existing DriveMate OpenGL ES 3 renderer.
No external map SDK or additional map renderer, routing engine, map-data pin,
signing gate or road-approval policy is introduced or changed.

## 1. Core rendering
Persistent full route geometry and cumulative distance attributes; progress
is a uniform and indexed range, not a new mesh. Traffic/route identity
changes still rebuild the mesh. CPU-side submission timings, upload bytes,
mesh-build counts, soft byte budgets, bounded tile work and staging-buffer reuse.

## 2. Map streaming
Actual route points at approximately 20 and 50 seconds ahead, bounded at
250–1000 m and 650–2400 m, requested at most every eight seconds from
confirmed navigation state. One speculative worker, one replacement request,
route/lifecycle invalidation; foreground map loading does not wait behind
the speculative queue. The shared viewport fetch queue is bounded at 64,
duplicate viewport fetches are coalesced, and pack-generation cache keys
prevent stale decoded data from being reused. Existing pinned PMTiles/range
disk caching and installed packs remain the offline source. Predictive
decoded groups are pre-tessellated in memory. Actual display tiles can also reuse
compiled road/area/building geometry from a disposable, content-addressed 64 MiB
disk cache (8 MiB per entry). The key includes tile coordinates, raw tile SHA-256
and format version; CRC and structural checks reject damaged entries. Source
tile retrieval and verification remain required; route overlays are not cached.
The roads-only first pass is reused when area and building geometry is completed.
Partial scene updates retain previous coverage; complete scenes retire stale
base layers while the GL renderer retains GPU-ready fallback tiles.
Neither network coverage nor full-detail offline coverage is guaranteed.

## 3. Visual quality
One outstanding label placement on a dedicated worker. The render thread
reprojects the returned anchors and rechecks current collision boxes,
viewport insets, car and next-turn exclusion. Incompatible placement snapshots
are not drawn. Navigation symbols have their own atlas page, isolated from
two selectively recycled label pages; batches flush in painter order before
a page is replaced. Existing antialiased text and UK road shields remain.
Building height now affects both projected height and depth; use near-first
depth testing with the existing projection and sourced building geometry.
No invented lane, road, building or restriction data.

## 4. Adaptive performance
Reuse GL vertex-array layouts per mesh, uniform location caches and
immutable scene-list snapshots. Limit optional distant buildings and fades
under pressure, never remove the route/car/guidance to improve an FPS number.
Display refresh sampled during rendering; interactive targets can use
60/90/120 Hz when the active display supports them. Integral swap intervals,
30 FPS cruise and 20 FPS battery/severe thermal caps are requests, not a
guarantee of presentation cadence. CPU-time quality hysteresis adjusts every
two seconds. Verify the driver honours interval requests on real devices.

Vulkan is a feasibility decision, not an implemented backend. Profile first:
record actual GPU execution, vertex/fragment costs, texture uploads, frame
presentation, power and heat on at least Adreno and Mali. Only prototype a
Vulkan backend if the GL results show a material driver/CPU bottleneck;
keep geometry, projection and guidance shared, and require visual and
performance parity. Do not add another mapping SDK. Signed-distance-field
glyph rendering and cross-tile geometry
multi-draw are separate experiments, not delivered by this candidate.
The atlas uses rasterised antialiased labels, not SDF.

## 5. Validation
- Run `./gradlew :app:testDebugUnitTest --tests com.drivemate.app.GpuRoutePolicyTest --tests com.drivemate.app.GpuXPolicyTest --tests com.drivemate.app.GpuMeshDiskCacheTest`.
- Run standard PR validation, dependency/security, pinned-map and replay
  gates. The GPU benchmark is now a required replay step; failures are not
  ignored. The benchmark records three fixed-duration repeats, per-run and
  median statistics, device/GL details and errors, screenshots, progress-only
  mesh rebuild count and peak job count. The old A/B flag is not a complete
  GPU X comparison. Compare the same replay and map on the same device using
  the original and candidate builds. CPU submission times are not completed
  GPU execution or display presentation.
- Inspect map/route alignment, overlapping loops, route progress (including
  backward progress and arrival), traffic, lane boards, dense labels, 3D
  occlusion, day/night, zoom/pan/rotation, context loss and offline/poor
  network. Confirm no blank frames where valid cached coverage exists.
- Record actual frame presentation via Perfetto and GPU execution with a
  compatible hardware profiler. Compare low/mid/high-end devices; run a
  two-hour simulated drive for thermal, memory and battery results. Candidate
  goals: 60 FPS interactive on capable hardware, under 1% missed deadlines,
  zero progress-only route rebuilds, no blank cached-coverage frames.
- Verify Android lifecycle and physical-road navigation separately; no
  real-road approval or signed APK follows from successful compilation.

This is a draft engineering candidate, not a claim of benchmark superiority.
Do not merge/sign until the required checks and device acceptance are reviewed.
