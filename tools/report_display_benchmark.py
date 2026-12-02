#!/usr/bin/env python3
"""Validate native display evidence; compare only matching fixtures/devices/cameras.

Visual change is judged from the map-area luma signature recorded on the device (48 cells across,
below the status bar), with a tolerance; whole-screen PNG hashes include the status-bar clock and
differ between identical runs, so they are kept only as a fallback for old evidence.
Gate (--enforce): against a comparable baseline, a camera where the route was visible must still
show it (route pixels may not fall below ROUTE_KEEP of the baseline). Emulator timings are diagnostic.
"""
import argparse
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path

# A cell "changed" when its luma moved by more than this (0-255); a frame changed when more than
# CHANGED_SHARE of its cells did. Identical code on the same emulator stays well below both.
CELL_TOLERANCE = 16
CHANGED_SHARE = 0.01
# Route visibility gate: baseline route share at least ROUTE_SEEN; current must keep ROUTE_KEEP of it.
ROUTE_SEEN = 0.0005
ROUTE_KEEP = 0.25

def require(ok, message):
    if not ok:
        raise ValueError(message)

def read_run(folder):
    folder = Path(folder)
    r = json.loads((folder / "result.json").read_text())
    require(r["fixture"] in ("stockport-pinned-v1","five-ways-pinned-v1"), "Unknown fixture")
    if r["fixture"] == "five-ways-pinned-v1":
        require(re.fullmatch(r"[0-9a-fA-F]{64}",r["fixtureSha256"]), "Missing local fixture identity")
        require(abs(r["centerLat"]-52.473216)<1e-8 and abs(r["centerLon"]+1.919025)<1e-8,"Wrong Five Ways centre")
    require(re.fullmatch(r"[0-9a-fA-F]{64}", r["sourceSha256"]), "Missing source identity")
    require(r["checkedEdges"] > 0 and r["sourceShapes"] > 0, "No geometry evidence")
    require(all(math.isfinite(r[k]) for k in ("centerLat", "centerLon")), "Invalid centre")
    expected = {(n,z,t) for n in (False,True) for z in (12,14,16,18,20) for t in (0,45)}
    frames = {}
    for d in r["detail"]:
        key = (d["night"],int(d["zoom"]),int(d["tilt"]))
        require(type(d["night"]) is bool and d["zoom"]==key[1] and d["tilt"]==key[2], "Invalid camera values")
        require(key in expected and key not in frames, "Unexpected/duplicate camera")
        name = f'{"night" if key[0] else "day"}-z{key[1]}-t{key[2]}.png'
        require(d["image"] == name, "Incorrect screenshot name")
        raw = (folder / name).read_bytes()
        require(raw[:8] == b'\x89PNG\r\n\x1a\n' and raw[12:16] == b'IHDR' and len(raw)>100, "Invalid PNG")
        width,height = struct.unpack(">II", raw[16:24])
        thumb = (d.get("mapSignature") or {}).get("thumb")
        if thumb and (width,height) == (thumb["columns"],thumb["rows"]):
            width,height = thumb["screen"]  # evidence rebuilt from a CI log (tools/display_evidence_log.py)
        require(width>0 and height>0 and d["width"]>0 and d["height"]>0, "Empty image")
        require(d["segments"]>0 and d["names"]>=0, "No roads / invalid labels")
        require(math.isfinite(d["nominalWidthMetres"]) and d["nominalWidthMetres"]>0, "Invalid scale")
        sig = d.get("mapSignature")
        if sig is not None:
            require(sig["columns"]>0 and sig["rows"]>0 and len(sig["luma"])==2*sig["columns"]*sig["rows"], "Invalid map signature")
            require(0 <= sig["routePixelShare"] <= 1, "Invalid route share")
        frames[key] = dict(d, sha256=hashlib.sha256(raw).hexdigest(), screenshotWidth=width, screenshotHeight=height)
    require(set(frames)==expected, "Incomplete camera matrix")
    require(r["persistentRoute"]["routeMeshRebuilds"]==0, "Route progress rebuilt geometry")
    return r,frames

def signature_change(cur, old):
    """Perceptual difference of two map-area signatures, or None if they cannot be compared."""
    if not cur or not old or (cur["columns"], cur["rows"]) != (old["columns"], old["rows"]):
        return None
    a = bytes.fromhex(cur["luma"]); b = bytes.fromhex(old["luma"])
    diffs = [abs(x - y) for x, y in zip(a, b)]
    changed = sum(d > CELL_TOLERANCE for d in diffs) / len(diffs)
    return {"meanAbsLuma": round(sum(diffs) / len(diffs), 2), "changedCellShare": round(changed, 4),
            "changed": changed > CHANGED_SHARE}

def route_regressions(out):
    bad = []
    for v in out.get("visualChanges", []):
        old, new = v.get("baselineRouteShare"), v.get("routeShare")
        if old is not None and new is not None and old >= ROUTE_SEEN and new < old * ROUTE_KEEP:
            bad.append(f'{v["image"]}: route pixels {old:.4f} -> {new:.4f}')
    return bad

def compare(current, baseline):
    r,frames=current
    out={"fixture":r["fixture"],"sourceSha256":r["sourceSha256"],"center":[r["centerLat"],r["centerLon"]],
         "device":r["device"],"sdk":r["sdk"],"geometry":{"exactSharedEdges":r["checkedEdges"],"sourceShapes":r["sourceShapes"]},
         "frames":list(frames.values()),"baselineStatus":"unavailable",
         "scope":"Regional pinned source identity and rendered road presence; not independent survey accuracy or national coverage",
         "unverified":["absolute real-world positioning","lane-level accuracy","label collision visual inspection","physical GPU frame presentation","competitor superiority","battery/thermal behaviour"]}
    if baseline is None:
        return out
    b,bframes=baseline
    keys=("fixture","sourceSha256","centerLat","centerLon","device","sdk","checkedEdges","sourceShapes")
    compatible=all(r[k]==b[k] for k in keys) and r.get("fixtureSha256")==b.get("fixtureSha256") and all(
        all(frames[k][f]==bframes[k][f] for f in ("width","height","actualTilt","screenshotWidth","screenshotHeight","quality"))
        for k in frames)
    compatible=compatible and all(r["graphics"].get(k)==b["graphics"].get(k) for k in ("vendor","renderer","version"))
    if not compatible:
        out["baselineStatus"]="incompatible"
        return out
    out["baselineStatus"]="comparable"
    changes=[]
    for k,d in frames.items():
        cur,old=d.get("mapSignature"),bframes[k].get("mapSignature")
        perceptual=signature_change(cur,old)
        entry={"image":d["image"],"roadSegmentDelta":d["segments"]-bframes[k]["segments"],"labelDelta":d["names"]-bframes[k]["names"]}
        if perceptual is not None:
            entry.update(perceptual,method="map-area signature")
            entry["routeShare"]=cur["routePixelShare"];entry["baselineRouteShare"]=old["routePixelShare"]
        else:
            entry.update(changed=d["sha256"]!=bframes[k]["sha256"],method="whole-screen hash (includes clock; unreliable)")
        changes.append(entry)
    out["visualChanges"]=changes
    out["timingDiagnostic"]={}
    for scenario in ("panZoom","tiltRotate","zoomSweep"):
        a=r[scenario]["current"]; old=b[scenario]["current"]
        out["timingDiagnostic"][scenario]={k:round(a[k]-old[k],2) for k in ("drawP95Ms","gapP95Ms","glSubmissionFps")}
    out["regressions"]=route_regressions(out)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--baseline",type=Path);p.add_argument("--summary",type=Path)
    p.add_argument("--enforce",action="store_true",help="exit 2 on a route-visibility regression");a=p.parse_args()
    baseline=None
    if a.baseline and (a.baseline/"result.json").exists():
        try: baseline=read_run(a.baseline)
        except (ValueError,KeyError,OSError,TypeError) as e: print("Baseline unusable:",e)
    report=compare(read_run(a.folder),baseline)
    a.output.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    lines=[f'## Display benchmark — {report["fixture"]}',f'- Camera captures validated: {len(report["frames"])}/20',
           f'- Internally verified source route edges: {report["geometry"]["exactSharedEdges"]}',
           f'- Baseline: {report["baselineStatus"]}',f'- Scope: {report["scope"]}',
           "- Unverified: "+", ".join(report["unverified"])]
    if report["baselineStatus"]=="comparable":
        v=report["visualChanges"]
        lines.append(f'- Changed map views: {sum(x["changed"] for x in v)}/20 ({v[0]["method"]}; review, not a quality verdict)')
        if "meanAbsLuma" in v[0]:
            lines += ["","| View | Changed cells | Mean luma diff | Route px (base → now) | Roads Δ | Names Δ |","|---|---|---|---|---|---|"]
            for x in v:
                lines.append(f'| {x["image"]} | {x["changedCellShare"]:.1%} | {x["meanAbsLuma"]} | {x["baselineRouteShare"]:.4f} → {x["routeShare"]:.4f} | {x["roadSegmentDelta"]} | {x["labelDelta"]} |')
            lines.append("")
        t=report["timingDiagnostic"]
        lines.append("- Timing Δ vs baseline (diagnostic, shared runners vary up to 1.7x): "+"; ".join(
            f'{k} draw p95 {t[k]["drawP95Ms"]:+} ms, gap p95 {t[k]["gapP95Ms"]:+} ms' for k in t))
        for r in report["regressions"]: lines.append(f"- **REGRESSION** {r}")
    print("\n".join(lines))
    if a.summary:
        with a.summary.open("a") as f: f.write("\n".join(lines)+"\n")
    if a.enforce and report.get("regressions"):
        sys.exit(2)
if __name__=="__main__":
    main()
