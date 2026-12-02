#!/usr/bin/env python3
"""Build the Five Ways benchmark fixture from the merged, immutable map compiler.
Only androidTest assets are generated; never change signed app contents.
"""
import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = "48e1b83ec4ede7607c44b9d0033d36b981a461ce"
work = ROOT / "five-ways-benchmark-work"
out = ROOT / "app/src/androidTest/assets/dmtiles-five-ways"
work.mkdir(exist_ok=True)
out.mkdir(parents=True, exist_ok=True)
for name in ("prepare_stockport_unified.py","compile_dmtiles.py","verify_unified_geometry.py","build_uk_roads.py"):
    with urllib.request.urlopen(f"https://raw.githubusercontent.com/phuk-prog/Drivemate-map/{REF}/tools/{name}",timeout=60) as r:
        data = r.read(2_000_001)
    if len(data)>2_000_000:
        raise ValueError("Oversized pinned compiler")
    (work/name).write_bytes(data)
subprocess.run([sys.executable,str(work/"prepare_stockport_unified.py"),"--region","five-ways-birmingham","--out",str(out)],check=True)
raw = (out/"manifest.json").read_bytes()
manifest = json.loads(raw)
if manifest["region_id"]!="five-ways-birmingham":
    raise ValueError("Wrong fixture region")
(out/"manifest.sha256").write_text(hashlib.sha256(raw).hexdigest()+"\n")
for tile in out.glob("*.dmt.gz"):
    tile.rename(tile.with_name(tile.name+".bin"))
size = sum(p.stat().st_size for p in out.iterdir() if p.is_file())
if size>30_000_000:
    raise ValueError("Five Ways instrumentation fixture exceeds 30 MB")
print("Five Ways fixture bytes",size,flush=True)
