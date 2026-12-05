#!/usr/bin/env python3
"""Per-region offline address coverage report for a drivemate-tiles-v1 pack directory.

Counts place rows by kind and how many mapped buildings carry a usable address
(house number or name + street). Network-free; reads only the pack folder.
Usage: address_coverage.py PACK_DIR [--json]
"""
import gzip, json, os, sys


def coverage(pack_dir):
    with open(os.path.join(pack_dir, "manifest.json"), "rb") as f:
        manifest = json.load(f)
    kinds = {"address": 0, "street": 0, "postcode": 0}
    buildings = with_number = with_street = with_postcode = 0
    for info in manifest.get("tiles", {}).values():
        with gzip.open(os.path.join(pack_dir, info["name"]), "rb") as f:
            tile = json.loads(f.read().decode("utf-8"))
        for row in tile.get("places", []):
            kinds[row[3]] = kinds.get(row[3], 0) + 1
        for feat in tile.get("features", []):
            tags = feat[1] if isinstance(feat, list) and len(feat) > 1 and isinstance(feat[1], dict) else None
            if not tags or "building" not in tags:
                continue
            buildings += 1
            if tags.get("addr:housenumber") or tags.get("addr:housename"):
                with_number += 1
            if tags.get("addr:street"):
                with_street += 1
            if tags.get("addr:postcode"):
                with_postcode += 1
    pct = lambda n: round(100.0 * n / buildings, 1) if buildings else 0.0
    return {
        "region_id": manifest.get("region_id"),
        "place_rows": kinds,
        "buildings": buildings,
        "buildings_with_number_or_name": with_number,
        "buildings_with_street": with_street,
        "buildings_with_postcode": with_postcode,
        "percent_with_number_or_name": pct(with_number),
        "percent_with_street": pct(with_street),
        "percent_with_postcode": pct(with_postcode),
        "note": "OSM-derived; addresses missing from OSM are reported as not found, never guessed.",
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
