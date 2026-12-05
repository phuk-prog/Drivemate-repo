#!/usr/bin/env python3
"""Per-region mapped speed-camera report for a drivemate-tiles-v1 pack directory (network-free).

Counts OSM speed_camera nodes, how many have a usable direction or maxspeed, and enforcement relations.
OSM camera coverage is incomplete; this measures what is mapped, not what exists on the road.
Usage: camera_coverage.py PACK_DIR [--json]
"""
import gzip, json, os, sys


def coverage(pack_dir):
    with open(os.path.join(pack_dir, "manifest.json"), "rb") as f:
        manifest = json.load(f)
    cams = with_direction = with_maxspeed = relations = 0
    seen = set()
    for info in manifest.get("tiles", {}).values():
        with gzip.open(os.path.join(pack_dir, info["name"]), "rb") as f:
            tile = json.loads(f.read().decode("utf-8"))
        for row in tile.get("roadside_nodes", []):
            tags = row[3] if len(row) > 3 and isinstance(row[3], dict) else {}
            if tags.get("highway") != "speed_camera" or row[0] in seen:
                continue
            seen.add(row[0])
            cams += 1
            if tags.get("drivemate:direction") or tags.get("direction"):
                with_direction += 1
            if tags.get("maxspeed"):
                with_maxspeed += 1
        relations += len(tile.get("enforcement", []))
    return {
        "region_id": manifest.get("region_id"),
        "speed_cameras_mapped": cams,
        "with_direction": with_direction,
        "with_maxspeed": with_maxspeed,
        "enforcement_relations": relations,
        "note": "Mapped OSM locations only; completeness against the real road is unmeasured.",
    }


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    report = coverage(argv[1])
    if "--json" in argv:
        print(json.dumps(report, indent=1, sort_keys=True))
    else:
        for k, v in report.items():
            print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
