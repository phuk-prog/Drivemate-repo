# Using DriveMate

This guide describes the current source tree. The road-avoidance and ETA improvements on this working branch have focused host-test evidence, but no new APK or Android/device verification yet. An installed signed APK may have different capabilities; check its version and release evidence.

## Start a journey

While parked, allow precise location and search for a place, postcode or saved destination. Choose the intended result, review the route and tap **Start**. A destination pin or a visible road is not proof a route can be calculated. **Cancel** clears a preview; **End** stops navigation. Do not enter destinations while driving.

## Understand the three kinds of map data

| Data | Purpose | What it does not establish |
|---|---|---|
| Visual maps and cached tiles | Draw roads, places and buildings; installed display packs can be viewed offline | They do not install a routing graph or guarantee complete addresses |
| Regional routing areas | Calculate local routes and instructions on the phone | Routing cannot join arbitrary separate regional graphs or guarantee a legal/current route |
| Optional online results and incident reports | Supply fallback search/routing and nearby incidents with your consent | Incident proximity is not proof it affects your route or ETA |

Open **Settings → Offline maps** to inspect/download the relevant areas. An installed routing area must cover both endpoints and the route between them. Downloads may require unmetered Wi-Fi and sufficient storage. If no suitable regional graph exists, internet access alone does not guarantee a route. Offline search uses available names/addresses and may miss a place that exists. File checksums verify integrity, not road legality, completeness or physical-road acceptance.

If one installed covering region fails its integrity or data checks, DriveMate can try another independently verified region covering the same journey. If none works, routing fails with an error. This does not join separate regions or add geographic coverage.

## Check map freshness

Open **Settings → Offline maps → Map freshness and updates**. This shows the active display release, available release, source data date when supplied, catalog publication date, last attempted/successful check and installed routing areas. Dates use UTC. **Unknown** means the date was not supplied; a recent download or publication does not prove the underlying roads are recent.

**Check for updates** fetches the signed catalog only. A failed check keeps the last verified catalog and existing maps. Download display/routing updates through the existing offline map controls; a newly downloaded display release becomes active after restart. This screen does not establish road accuracy or physical driving approval.

## Choose a destination with a pin

While parked, **touch and hold the map** at the intended point. Review the pin and coordinates, then tap **Route here**. Cancel restores the previous destination marker. A pin is a coordinate, not a verified address, entrance or accessible road. Routing still needs an installed region that covers the journey and may end at a nearby mapped road. Check destination access.

With TalkBack, use the map's **long-click action** to select its current centre. Pan the map first if needed. Destination editing is blocked during navigation, searches, route calculations, downloads or a fresh location reporting movement.

You can select a pin without a GPS fix. It remains selected while the app requests a fresh position; route calculation can begin after an accepted fix arrives. Navigation still requires your separate Start action. Starting a text search or clearing navigation cancels the waiting pin request. A pending pin is held in the current screen session; it is not a persistent trip recovery feature.

## Search by voice

While parked and with navigation ended, tap the microphone. Review the speech-service notice and continue, then say a place, address or postcode. DriveMate requests UK English and offline recognition; your Android speech service may still send audio to its provider. Availability and accuracy depend on that service and installed language support.

Review the recognised text and tap **Search**, or choose the intended phrase if alternatives appear. Recognition is search text, not a verified address; review the destination search results separately. Cancel leaves the current input unchanged. If no usable text is returned, the service cannot open, or permissions block it, type the destination or try again. Voice input cannot change the destination during active navigation or route calculation. It never starts navigation automatically.

## Avoid selected roads

Before planning, open **Settings → Routes and traffic → Avoid roads**. Select **Motorways and motorway links**, **Ferries**, or **Mapped unpaved roads**, then **Save**. Cancel discards the choices. Clear a current preview or end navigation before changing them.

Selected mapped road types are excluded from local search, including reroutes. Unknown surfaces may remain: the unpaved option is not a guarantee that every road is paved. Maps without road tags cannot honour the options. A restricted request never silently uses an unrestricted online fallback. If no route satisfies the choices, review them or select another destination; the app must not silently relax them. Toll avoidance and a multi-stop editor are not claimed by this implementation.

## Read ETA and traffic information

| Label | Meaning |
|---|---|
| Estimate · no live traffic | Planned local timing; no live congestion prediction |
| Traffic estimate · updated just now / N min ago | A traffic-sourced estimate fetched at the stated time; conditions may have changed |
| Traffic outdated · ETA estimated | The traffic timestamp is missing/invalid or older than the eight-minute freshness window |

Local remaining time uses timing of the road segments still ahead. It does not forecast future queues, signal delays or closures. Routes without segment timing use the provider's overall duration proportionally. Recalculating can request a newer estimate where the configured service and coverage are available; it does not guarantee a live-traffic response. Nearby incident icons are separate from route-indexed traffic. Do not interpret no icon as no congestion or hazard.

## Voice, screen off and background operation

Navigation speech uses Android text-to-speech. Install/configure a suitable voice if needed. **Voice** changes the mode; **Repeat** requests the next instruction only when the app has a confirmed, fresh position. Media volume, Bluetooth routing, calls and audio permissions can affect speech. Voice destination entry uses the phone's speech recogniser and may require a network connection.

Active navigation uses an ongoing foreground service and can continue when another app is shown or the screen is off. Screen recreation and process death are different: Android may stop the process, and the app does not silently restart navigation after it is killed. Reopen it, review any offered journey and confirm navigation is active. Background reliability still needs device and endurance validation.

## Optional TomTom services and privacy

Local search and routing work without a TomTom key when appropriate data is installed. Optional fallback and incident reports are off by default and require consent, a valid API key, a connection and applicable API permissions/quotas. Searches and location bias, routing endpoints and nearby incident-area requests can be sent to TomTom. A key is not bundled with the app; a client-stored key is not a server-side secret. Restricted route requests do not use an unrestricted provider fallback.

Home, Work, favourites, recents and parked-car records are stored privately by the app. Clearing recents preserves favourites, Home and Work. **Settings → About and diagnostics → Share diagnostics** produces a report designed to omit coordinates and destination names; review what you share. This statement is about that diagnostic report, not a claim that all online operations are location-free.

## Common problems

| Symptom | What to check |
|---|---|
| Roads visible but no route | Regional routing coverage; a visual map alone is insufficient |
| No search result | Query/postcode, installed names/addresses and optional fallback availability |
| Avoidance unavailable | Regional map tags and chosen exclusions; do not assume an unrestricted route was substituted |
| Position uncertain or GPS lost | Precise location, a fresh fix and actual road signs; do not trust a stale instruction |
| No spoken guidance | Voice mode, TTS voice, audio output and volume |
| ETA appears optimistic | Estimate source/age; unmodelled traffic and real conditions |
| No speed limit or hazard shown | Data may be missing; absence is not clearance |
| Guidance stopped after app/process termination | Reopen, review the journey and confirm navigation before continuing |

Map matching, camera and routing remain subject to physical-device and road validation. Always follow current signs, restrictions and conditions.

## Updates and releases

The public app repository contains source/tests. The private release repository alone signs and distributes official APKs; the map repository publishes data. Use the certificate-verified signed release process and exact source identity documented in [repository workflow](REPOSITORY-WORKFLOW.md). A successful build or signed artifact is not proof that all endurance/device tests passed. This branch has not been packaged or published.

## Understand GPS confidence

The location status distinguishes **Good fix**, **Low accuracy**, **Estimated · no GPS** and **GPS lost**. A smooth marker or a satellite count does not prove the correct road is matched. An estimated position is display-only; follow road signs while the app waits to confirm a real position. The app can add another available phone positioning provider when updates stall, but this cannot create satellite reception indoors or guarantee greater accuracy.
