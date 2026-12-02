#!/usr/bin/env python3
"""Verify exact immutable map release assets against committed app pins."""
import argparse,hashlib,json,subprocess,tempfile
from urllib.parse import quote
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MAP="phuk-prog/Drivemate-map"
def digest(path):
    with path.open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()
def check_metadata(pin, asset):
    tag=pin["tag"]
    if "latest" in tag.lower():raise SystemExit("Mutable map tag prohibited")
    try:
        release=json.loads(subprocess.check_output(["gh","api",f"repos/{MAP}/releases/tags/{quote(tag,safe='')}"],text=True,timeout=30))
    except (subprocess.SubprocessError,ValueError) as exc:
        raise SystemExit(f"Map preflight failed: {MAP} tag={tag} asset={asset}: {exc}") from exc
    matches=[item for item in release.get("assets",[]) if item.get("name")==asset and item.get("size",0)>0 and item.get("state")=="uploaded"]
    if release.get("draft") or len(matches)!=1:
        raise SystemExit(f"Map preflight failed: exact uploaded asset missing: {tag}/{asset}")
    print(f"Map preflight: {tag}/{asset} available ({matches[0]['size']} bytes); checksum still required")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--metadata-only",action="store_true",help="Fail early on absent pins; not a checksum verification")
    args=parser.parse_args()
    lock=json.loads((ROOT/"release/map-lock.json").read_text())
    if args.metadata_only:
        for pin,asset in ((lock["world"],lock["world"]["asset"]),(lock["ukRouting"],"uk-routing-manifest.json")):
            check_metadata(pin,asset)
        return
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        for pin,asset,sha in ((lock["world"],lock["world"]["asset"],lock["world"]["sha256"]),(lock["ukRouting"],"uk-routing-manifest.json",lock["ukRouting"]["manifestSha256"])):
            if "latest" in pin["tag"].lower():raise SystemExit("Mutable map tag prohibited")
            out=root/asset
            subprocess.run(["gh","release","download",pin["tag"],"--repo",MAP,"--pattern",asset,"--output",str(out)],check=True)
            if digest(out)!=sha:raise SystemExit("Map asset checksum mismatch: "+asset)
    print("Exact remote map assets verified; UK routing is owner-approved for driving (not independently road-validated).")
if __name__=="__main__":main()
