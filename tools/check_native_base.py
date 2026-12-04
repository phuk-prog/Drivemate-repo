#!/usr/bin/env python3
"""Native base contract: DriveMate first; owner-enabled TomTom fallback and optional traffic."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/"app/src/main/java/com/drivemate/app"
assets=root/"app/src/main/assets"
main=(src/"MainActivity.java").read_text()
native=(src/"NativeRegionalRouter.java").read_text()
routing=(src/"SessionRouting.java").read_text()
assert "SessionRouting.calculate(" in main and "SessionRouting.calculate(" in (src/"DetachedNavigation.java").read_text()
assert "new NativeRegionalRouter(app,options).preview(start,end,bearing,prepareArea,progress)" in routing
assert "if(prepareArea)new NativeRegionPacks(app).prepareCoverage(from,to,progress);" in native
assert "options.choose(" in routing
preferences=(src/"RoutePreferences.java").read_text()
assert "return any()?local.run():NativeFirst.choose(local,unrestrictedFallback);" in preferences
assert routing.index("()->new NativeRegionalRouter(app,options).preview(") < routing.index("()->OnlineFirst.route(")
assert "NativeFirst.choose(()->localSearch(query,near)" in main
assert "new NativeRegionalRouter(this).search(query,near)" in main
for forbidden in ("TomTomApi.route(","TomTomApi.search(","TomTomApi.parkingNearby(","DriveMateProvider.route(","DriveMateProvider.search(","DriveMateProvider.roadContext(","api.tomtom.com"):
    assert forbidden not in main and forbidden not in routing, forbidden
assert "new NativeMapController(" in main
assert "org.osmdroid" not in main and "new VectorDriveMap(" not in main and "new MapView(" not in main
for name in ("NativeMapController.java","NativeMapView.java","NativeMvtDecoder.java","NativeMapScene.java","NativeTileSource.java","NativeMapProjection.java"):
    code=(src/name).read_text()
    assert "import org.osmdroid" not in code,name
assert "new DriveTileServer(app,false)" in (src/"NativeTileSource.java").read_text()
assert "TomTomApi.liveIncidents(key,p)" in main
assert "incident_enhancement_consent" in main and "NativeEnhancementPolicy.enabled" in main
assert "http://" not in native and "https://" not in native
for name in ("drivemate_vector_style.json","drivemate_vector_style_night.json","dm_unified_day.json","dm_unified_night.json"):
    style=json.loads((assets/name).read_text())
    assert "tomtom" not in json.dumps(style).lower(),name
    assert "https://" not in json.dumps(style),name
print("PASS: DriveMate-owned base routes/search/styles; local first; explicit optional fallback; installed offline map search")

assert 'org.osmdroid:' not in (root/'app/build.gradle').read_text()
assert 'org.osmdroid:' not in (root/'app/gradle.lockfile').read_text()
assert not any('import org.osmdroid.' in p.read_text() for p in src.glob('*.java'))

# Only DriveMate's own engine (owner decision, 2.3.1): no MapLibre or other map SDK, no second renderer.
assert 'maplibre' not in (root/'app/build.gradle').read_text().lower()
for p in src.glob('*.java'):
    assert 'org.maplibre' not in p.read_text(),p.name
assert not (src/'MapLibreMapController.java').exists() and not (src/'MapEngines.java').exists()
assert 'new NativeMapController(this,mapHealth)' in main
print("PASS: DriveMate's own GPU engine only; no external map SDK")
