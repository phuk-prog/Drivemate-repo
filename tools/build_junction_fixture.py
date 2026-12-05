#!/usr/bin/env python3
"""Build a difficult-junction fixture (quality-lab B04) from real OpenStreetMap data.

  python3 tools/build_junction_fixture.py SPEC.json OUT.json [--osm CACHED.osm]

SPEC: {"id","title","bbox":[west,south,east,north],"start":P,"end":P,"via":[P,...]} where P is [lat,lon] or {"way":id,"end":"first"|"last"}
The tool downloads the bbox from the OSM API (ODbL), builds the directed drivable graph (one-way,
roundabout and motorway rules), routes shortest-distance through the via points, and writes the exact inputs of
NativeManeuvers.steps: points, one way id per segment, those ways' tags, and the number of legal exits at every node.
It also records the data date (newest object timestamp) so the scenario names its geometry source and age.
"""
import heapq, json, math, sys, urllib.request, xml.etree.ElementTree as ET

DRIVABLE = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary",
            "secondary_link", "tertiary", "tertiary_link", "unclassified", "residential", "living_street", "service"}
KEEP_TAGS = ("highway", "name", "ref", "oneway", "junction", "lanes", "turn:lanes", "turn:lanes:forward",
             "destination", "destination:ref", "destination:to", "maxspeed", "surface", "lanes:forward")


def fetch(bbox):
    w, s, e, n = bbox
    url = f"https://api.openstreetmap.org/api/0.6/map?bbox={w},{s},{e},{n}"
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def oneway(tags):
    v = tags.get("oneway", "")
    if v in ("yes", "true", "1"): return 1
    if v == "-1": return -1
    if v in ("no", "false", "0"): return 0
    if tags.get("junction") in ("roundabout", "circular"): return 1
    if tags.get("highway") in ("motorway", "motorway_link"): return 1
    return 0


def load(xml_bytes):
    root = ET.fromstring(xml_bytes)
    nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.iter("node")}
    stamps = [e.get("timestamp") for e in root.iter() if e.get("timestamp")]
    ways = {}
    for w in root.iter("way"):
        tags = {t.get("k"): t.get("v") for t in w.findall("tag")}
        if tags.get("highway") not in DRIVABLE or tags.get("access") in ("no", "private") and tags.get("highway") == "service":
            continue
        refs = [nd.get("ref") for nd in w.findall("nd") if nd.get("ref") in nodes]
        if len(refs) >= 2:
            ways[w.get("id")] = {"tags": tags, "refs": refs}
    return nodes, ways, (max(stamps) if stamps else "")


def dist(a, b):
    return math.hypot((a[0] - b[0]) * 111195, (a[1] - b[1]) * 111195 * math.cos(math.radians(a[0])))


def graph(nodes, ways):
    adj = {}
    for wid, w in ways.items():
        d = oneway(w["tags"])
        for a, b in zip(w["refs"], w["refs"][1:]):
            if a == b: continue
            if d >= 0: adj.setdefault(a, []).append((b, wid))
            if d <= 0: adj.setdefault(b, []).append((a, wid))
    return adj


def nearest(nodes, adj, pt):
    return min((n for n in adj), key=lambda n: dist(nodes[n], pt))


def shortest(nodes, adj, src, dst):
    best, prev, heap = {src: 0.0}, {}, [(0.0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == dst: break
        if d > best.get(u, 1e18): continue
        for v, wid in adj.get(u, ()):
            nd = d + dist(nodes[u], nodes[v])
            if nd < best.get(v, 1e18):
                best[v] = nd; prev[v] = (u, wid); heapq.heappush(heap, (nd, v))
    if dst not in prev and src != dst: raise SystemExit("no route between the points")
    path, ways, cur = [dst], [], dst
    while cur != src:
        cur, wid = prev[cur][0], prev[cur][1]
        ways.append(wid); path.append(cur)
    return path[::-1], ways[::-1]


COUNTABLE = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary",
             "secondary_link", "tertiary", "tertiary_link", "unclassified", "residential", "living_street"}
IGNORABLE = {"service", "track", "path", "footway", "cycleway", "bridleway", "steps", "pedestrian", "corridor"}


def bearing(a, b):
    y = math.sin(math.radians(b[1] - a[1])) * math.cos(math.radians(b[0]))
    x = math.cos(math.radians(a[0])) * math.sin(math.radians(b[0])) - math.sin(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.cos(math.radians(b[1] - a[1]))
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def details(nodes, ways, adj, path, wlist):
    """Port of DmTileEngine.junctionDetails: other legal exits, forks, slips and the lanes of a joined carriageway."""
    ends = {}
    for wid, w in ways.items():
        if w["tags"].get("highway") == "motorway":
            last = w["refs"][-1] if oneway(w["tags"]) >= 0 else w["refs"][0]
            ends.setdefault(last, []).append(wid)
    out = [None]
    for i in range(1, len(path) - 1):
        here, rb = path[i], bearing(nodes[path[i]], nodes[path[i + 1]])
        countable, unknown, fl, fr, sl, sr = 0, False, False, False, False, False
        for v, wid in adj.get(here, ()):
            if v == path[i - 1] or (v == path[i + 1] and wid == str(wlist[i])): continue
            t = ways[wid]["tags"]
            cls = "roundabout" if t.get("junction") in ("roundabout", "circular") else t.get("highway", "")
            if cls in COUNTABLE:
                countable += 1
                rel = ((bearing(nodes[here], nodes[v]) - rb) % 360 + 540) % 360 - 180
                if 15 <= abs(rel) <= 60:
                    fr, fl = (True, fl) if rel > 0 else (fr, True)
                if cls in ("motorway_link", "trunk_link") and abs(rel) <= 60:
                    sr, sl = (True, sl) if rel > 0 else (sr, True)
            elif cls != "roundabout" and cls not in IGNORABLE:
                unknown = True
        main = ends.get(here, [])
        lanes = 0
        if len(main) == 1 and main[0] not in (str(wlist[i - 1]), str(wlist[i])):
            lanes = int(ways[main[0]]["tags"].get("lanes", 0) or 0)
        out.append([countable, unknown, fl, fr, sl, sr, lanes])
    out.append(None)
    return out


def build(spec, xml_bytes):
    nodes, ways, stamp = load(xml_bytes)
    adj = graph(nodes, ways)
    def stop(p):
        # [lat, lon] snaps to the nearest drivable node; {"way": id, "end": "first"|"last"} names an exact node.
        if isinstance(p, dict):
            refs = ways[str(p["way"])]["refs"]
            return refs[0] if p.get("end", "first") == "first" else refs[-1]
        return nearest(nodes, adj, p)
    ids = [stop(p) for p in [spec["start"]] + spec.get("via", []) + [spec["end"]]]
    path, wlist = [ids[0]], []
    for a, b in zip(ids, ids[1:]):
        p, w = shortest(nodes, adj, a, b); path += p[1:]; wlist += w
    # Legal exits at each node: distinct next nodes, never straight back where we came from.
    choices = [1]
    for i in range(1, len(path) - 1):
        choices.append(len({v for v, _ in adj.get(path[i], ()) if v != path[i - 1]}))
    choices.append(1)
    used = sorted(set(wlist))
    return {"id": spec["id"], "title": spec.get("title", ""),
            "source": {"name": "OpenStreetMap API 0.6 map call", "licence": "ODbL 1.0",
                       "attribution": "© OpenStreetMap contributors", "bbox_wsen": spec["bbox"], "data_date": stamp[:10]},
            "points": [list(nodes[n]) for n in path], "ways": [int(w) for w in wlist],
            "tags": {w: {k: v for k, v in ways[w]["tags"].items() if k in KEEP_TAGS} for w in used},
            "choices": choices, "details": details(nodes, ways, adj, path, [str(w) for w in wlist])}


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    xml = open(sys.argv[sys.argv.index("--osm") + 1], "rb").read() if "--osm" in sys.argv else fetch(spec["bbox"])
    out = build(spec, xml)
    json.dump(out, open(sys.argv[2], "w"), indent=1)
    names = []
    for w in out["ways"]:
        t = out["tags"][str(w)]; lab = t.get("ref") or t.get("name") or t["highway"]
        if not names or names[-1] != lab: names.append(lab)
    print(out["id"], len(out["points"]), "points; data", out["source"]["data_date"], "|", " > ".join(names))
