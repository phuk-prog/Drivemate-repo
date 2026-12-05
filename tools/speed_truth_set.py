#!/usr/bin/env python3
"""Speed-limit truth set (quality-lab B03).

Builds a dated truth set of independently observed UK speed-limit signs and measures how the app's
mapped-limit rule (a faithful port of MappedSpeedLimits.explicitLimit) agrees with it.

  fetch    python3 tools/speed_truth_set.py fetch S W N E OUT.json   (Mapillary sign detections; needs network)
  evaluate python3 tools/speed_truth_set.py evaluate TRUTH.json OSM.osm [--json REPORT.json]

Records are *observations* (computer-vision detections of regulatory speed signs, CC BY-SA, Mapillary),
not surveyed truth: the report is evidence about agreement, and the owner promotes records to "verified"
by adding "verified_by". Exit status is 1 if any limit the app would SHOW contradicts a record.
"""
import json, math, re, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone

POSTED_MPH = {5, 10, 15, 20, 25, 30, 40, 50, 60, 70}
MATCH_METRES = 20.0     # a way must pass this close to the sign to count as its road
CONTEXT_METRES = 45.0   # neighbouring ways considered when the sign is near a boundary or junction
SIGN_RE = re.compile(r"^regulatory--maximum-speed-limit-(\d{1,3})--")
ATTRIBUTION = "Sign detections © Mapillary contributors, CC BY-SA 4.0 (https://www.mapillary.com)"


def explicit_limit_kmh(tags):
    """Port of MappedSpeedLimits.explicitLimit for the UK region; 0 means unknown (not shown)."""
    for k in tags:
        if k.startswith("maxspeed:") and k not in ("maxspeed:type", "maxspeed:source"):
            return 0
    raw = tags.get("maxspeed", "").strip().lower()
    if not re.fullmatch(r"[0-9]{1,3}(?:\s*(?:mph|km/h|kmh))?", raw):
        return 0
    mph = raw.endswith("mph")
    unit = mph or raw.endswith("km/h") or raw.endswith("kmh")
    if not unit:
        return 0
    v = int(re.sub(r"[^0-9]", "", raw))
    if mph and v not in POSTED_MPH:
        return 0
    kmh = int(math.floor(v * 1.609344 + 0.5)) if mph else v
    return kmh if 5 <= kmh <= 140 else 0


def mph_to_kmh(v):
    return int(math.floor(v * 1.609344 + 0.5))


def _get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def fetch(south, west, north, east, step=0.01):
    """Sign detections in the box, tiled so no request is truncated."""
    found, seen = [], set()
    lat = south
    while lat < north:
        lon = west
        while lon < east:
            _cell(lat, lon, min(lat + step, north), min(lon + step, east), found, seen)
            lon += step
        lat += step
    return found


def _cell(s, w, n, e, found, seen, depth=0):
    url = ("https://graph.mapillary.com/map_features?fields=id,object_value,first_seen_at,last_seen_at,geometry"
           f"&bbox={w:.6f},{s:.6f},{e:.6f},{n:.6f}&limit=1000")
    data = _get(url).get("data", [])
    if len(data) >= 1000 and depth < 4:   # possibly truncated: split
        ms, mw = (s + n) / 2, (w + e) / 2
        for a, b, c, d in ((s, w, ms, mw), (s, mw, ms, e), (ms, w, n, mw), (ms, mw, n, e)):
            _cell(a, b, c, d, found, seen, depth + 1)
        return
    for f in data:
        m = SIGN_RE.match(f.get("object_value", ""))
        if not m or f["id"] in seen:
            continue
        seen.add(f["id"])
        lon, lat = f["geometry"]["coordinates"]
        found.append({"id": "mly-" + f["id"], "lat": round(lat, 6), "lon": round(lon, 6),
                      "limit_mph": int(m.group(1)), "source": "mapillary-sign-detection",
                      "first_seen": f.get("first_seen_at", ""), "last_seen": f.get("last_seen_at", "")})


def build_truth(records, bbox):
    records = sorted(records, key=lambda r: r["id"])
    return {"description": "Independently observed UK speed-limit signs (mph). Observations, not surveyed truth.",
            "attribution": ATTRIBUTION, "bbox_swne": bbox,
            "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "records": records}


def load_ways(path):
    root = ET.parse(path).getroot()
    nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.iter("node")}
    ways = []
    for w in root.iter("way"):
        tags = {t.get("k"): t.get("v") for t in w.findall("tag")}
        if "highway" not in tags:
            continue
        pts = [nodes[nd.get("ref")] for nd in w.findall("nd") if nd.get("ref") in nodes]
        if len(pts) >= 2:
            ways.append({"id": w.get("id"), "tags": tags, "pts": pts})
    return ways


def _xy(lat, lon, lat0):
    return lon * 111195 * math.cos(math.radians(lat0)), lat * 111195


def distance_to_way(lat, lon, pts):
    px, py = _xy(lat, lon, lat)
    best = 1e12
    for (a, b) in zip(pts, pts[1:]):
        ax, ay = _xy(a[0], a[1], lat); bx, by = _xy(b[0], b[1], lat)
        dx, dy = bx - ax, by - ay
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - (ax + t * dx), py - (ay + t * dy)))
    return best


def evaluate(truth, ways):
    """Compare every observation with the limit the app would show on the way(s) beside it."""
    out = {"agree": [], "contradict": [], "unknown": [], "ambiguous": [], "no_road": []}
    for rec in truth["records"]:
        dist = [(distance_to_way(rec["lat"], rec["lon"], w["pts"]), w) for w in ways]
        if not any(d <= MATCH_METRES for d, _ in dist):
            out["no_road"].append(rec["id"]); continue
        near = [w for d, w in dist if d <= CONTEXT_METRES]
        want = mph_to_kmh(rec["limit_mph"])
        shown = [explicit_limit_kmh(w["tags"]) for w in near]
        # A sign beside a zone boundary or a side-road junction can belong to a neighbouring way, so only
        # call it a contradiction when EVERY way around it shows a known limit and none matches.
        if want in shown:
            out["agree"].append(rec["id"])
        elif all(shown):
            out["contradict"].append({"id": rec["id"], "observed_kmh": want, "shown_kmh": sorted(set(shown))})
        elif not any(shown):
            out["unknown"].append(rec["id"])
        else:
            out["ambiguous"].append(rec["id"])   # some neighbours unknown, the rest differ
    return out


def summarise(res):
    decided = len(res["agree"]) + len(res["contradict"]) + len(res["unknown"])
    shown = len(res["agree"]) + len(res["contradict"])
    pct = lambda a, b: "n/a" if b == 0 else f"{100.0 * a / b:.1f}%"
    return {"records": sum(len(v) for v in res.values()), "decided": decided,
            "agree": len(res["agree"]), "contradict": len(res["contradict"]),
            "unknown": len(res["unknown"]), "ambiguous": len(res["ambiguous"]), "no_road": len(res["no_road"]),
            "agreement_when_shown": pct(len(res["agree"]), shown),
            "unknown_rate": pct(len(res["unknown"]), decided)}


def main(argv):
    if len(argv) >= 7 and argv[1] == "fetch":
        s, w, n, e = map(float, argv[2:6])
        json.dump(build_truth(fetch(s, w, n, e), [s, w, n, e]), open(argv[6], "w"), indent=1)
        print("wrote", argv[6]); return 0
    if len(argv) >= 4 and argv[1] == "evaluate":
        truth, ways = json.load(open(argv[2])), load_ways(argv[3])
        res = evaluate(truth, ways); summ = summarise(res)
        print(json.dumps(summ, indent=1))
        for c in res["contradict"]:
            print("CONTRADICTION", c)
        if "--json" in argv:
            json.dump({"summary": summ, "contradictions": res["contradict"]}, open(argv[argv.index("--json") + 1], "w"), indent=1)
        return 1 if res["contradict"] else 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
