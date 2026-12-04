# Routing data, lane guidance and departure recovery

## Diagnosed from source

The owner reported installing only APK 2.3.14. The 2.3.14 source revision 7d7d3dd and current reviewed public main 229e4aaf both refresh the signed map catalog and update **already installed** routing areas, but do not install a missing one. The built-in regional pin list is empty; only the bundled Stockport graph is available without downloads. Display tiles do not supply the routing graph or lane instructions. A failed catalog fetch also wrote the normal twelve-hour refresh timestamp, delaying recovery after connectivity returned.

RoadGuidanceSnapshot treated the actual local provider name as remote and expired local lane guidance after eight minutes. Verified local lane tags now remain available for the journey while traffic freshness remains independently bounded. A provider label without source provenance cannot bypass expiry.

LaneTags also ignored directional turn:lanes and lanes counts on one-way roads. Missing or inconsistent OSM tags remain unknown; this change does not manufacture lane data or claim lane coverage everywhere. These source findings do not prove which condition occurred on the owner's phone: no device logs or journey were collected.

## Behavior

A fresh idle position now prepares one available verified routing area on validated unmetered Wi-Fi. Initial route calculation also prepares an available single area covering both endpoints before planning. Reroutes use installed data and do not wait for downloads. A failed catalog refresh no longer starts the twelve-hour success cache. An initial route requested during background area preparation resumes when it finishes. The existing signed catalog, immutable release URLs, size/hash checks, atomic install and last-good offline copies remain required. No joining separate regional graphs; a missing full-journey pack is reported explicitly. The optional consented network fallback is retained. The multi-GB UK display archive is not downloaded by this bootstrap.

Normal moving departures retain three independent fixes and a three-second confirmation. Confirmed lost matching reuses its existing four-second evidence window instead of starting another timer. Reliable opposite-heading travel is an explicit departure reason and confirms after two seconds/two fixes. Poor accuracy and gaps do not authorize rapid reroutes; existing attempt cooldowns and failure backoff remain. These are detection targets, **not a guaranteed end-to-end calculation time**.

A reliable moving heading constrains the actual first graph edge as well as start-junction ranking. Junctions more than 25 m behind are penalised, even if they have another forward exit. If the graph has no allowed departure it fails rather than fabricating a reverse edge. Unknown heading keeps ordinary routing; an old track bearing is not used while stopped. Subsequent legal turns are still determined by graph connectivity and turn rules: this does not ban all later U-turns when the road network requires one.

## Evidence and rollout

Network-free policy checks cover forward/reverse departure, north wrapping, invalid bearings/accuracy, independent fix confirmation and cooldown. Existing lane JVM tests add directional one-way and reverse-one-way cases and reject count mismatch. The mandatory offline-routing emulator class adds a synthetic directed graph whose cheapest route initially heads backwards, plus active guidance checks for off-route, wrong-way, lost-match and fix-gap handling, plus a failed catalog fetch/retry regression with an injected offline transport and a nine-minute local-lane/expired-traffic case. The existing runners include these tests without reducing other checks.

Local host tests pass; local Android/Gradle execution is unavailable because the Gradle distribution network is blocked. scripts/unified_preflight.py is absent, so canonical preflight is unavailable, not passed. GitHub exact-head build, security and emulator replay remain required before merge. No APK has been signed, published, installed or physical-device verified for this change. The private production-source pin and pre-sign materialization/recheck are not changed. Roll back by reverting this change; installed hash-verified maps remain usable.
