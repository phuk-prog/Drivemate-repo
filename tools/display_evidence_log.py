#!/usr/bin/env python3
"""Carry display-benchmark evidence through the CI job log.

Chat-based sessions can read GitHub job logs but cannot download Actions artifacts, so the
benchmark's per-view evidence (map-area luma signature, route share, colour thumbnail) is also
printed to the log in short lines and can be rebuilt from it.

  print:   display_evidence_log.py print unified-zoom-results/gpu-bench
  rebuild: display_evidence_log.py rebuild job.log OUT_DIR
           -> OUT_DIR/<fixture>/result.json (+ <view>.thumb.png) usable as report --baseline/folder input
              (whole-screen PNGs are replaced by the thumbnails, so hashes there are not comparable).
"""
import base64
import json
import re
import struct
import sys
import zlib
from pathlib import Path

PREFIX = "DISPLAY-EVIDENCE"
PNG_PREFIX = "DISPLAY-PNG"
# Full-resolution screenshots printed for owner review (a few views only, to keep the log small).
KEY_VIEWS = ("day-z12-t0.png", "day-z14-t0.png", "day-z16-t0.png", "day-z18-t45.png", "night-z16-t0.png")
CHUNK = 6000


def emit(folder):
    r = json.loads((Path(folder) / "result.json").read_text())
    head = {k: r[k] for k in ("fixture", "sourceSha256", "centerLat", "centerLon", "checkedEdges", "sourceShapes",
                              "device", "sdk", "graphics", "persistentRoute", "panZoom", "tiltRotate", "zoomSweep")
            if k in r}
    if "fixtureSha256" in r:
        head["fixtureSha256"] = r["fixtureSha256"]
    for k in ("panZoom", "tiltRotate", "zoomSweep"):
        if k in head:
            head[k] = {"current": head[k]["current"]}
    records = [("head", head)] + [(d["image"], d) for d in r["detail"]]
    for name, payload in records:
        text = json.dumps(payload, separators=(",", ":"))
        parts = [text[i:i + CHUNK] for i in range(0, len(text), CHUNK)] or [""]
        for i, part in enumerate(parts):
            print(f"{PREFIX} {r['fixture']} {name} {i + 1}/{len(parts)} {part}")
    for name in KEY_VIEWS:
        path = Path(folder) / name
        if not path.exists():
            continue
        text = base64.b64encode(path.read_bytes()).decode()
        parts = [text[i:i + CHUNK] for i in range(0, len(text), CHUNK)]
        for i, part in enumerate(parts):
            print(f"{PNG_PREFIX} {r['fixture']} {name} {i + 1}/{len(parts)} {part}")


def png_rgb(width, height, rgb):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    rows = b"".join(b"\x00" + rgb[y * width * 3:(y + 1) * width * 3] for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def rebuild(log, out):
    pattern = re.compile(PREFIX + r" (\S+) (\S+) (\d+)/(\d+) (.*)$")
    parts = {}
    for line in Path(log).read_text(errors="replace").splitlines():
        m = pattern.search(line)
        if m:
            fixture, name, i, n, text = m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5)
            parts.setdefault((fixture, name), [None] * n)[i - 1] = text
    png_pattern = re.compile(PNG_PREFIX + r" (\S+) (\S+) (\d+)/(\d+) (\S*)$")
    pngs = {}
    for line in Path(log).read_text(errors="replace").splitlines():
        m = png_pattern.search(line)
        if m:
            pngs.setdefault((m.group(1), m.group(2)), [None] * int(m.group(4)))[int(m.group(3)) - 1] = m.group(5)
    fixtures = {}
    for (fixture, name), chunks in parts.items():
        if any(c is None for c in chunks):
            raise ValueError(f"Incomplete evidence for {fixture} {name}")
        fixtures.setdefault(fixture, {})[name] = json.loads("".join(chunks))
    for fixture, items in fixtures.items():
        folder = Path(out) / fixture
        folder.mkdir(parents=True, exist_ok=True)
        result = dict(items.pop("head"))
        result["detail"] = []
        for name, d in sorted(items.items()):
            t = d.get("mapSignature", {}).get("thumb")
            if t:
                image = png_rgb(t["columns"], t["rows"], base64.b64decode(t["rgbBase64"]))
                (folder / name).write_bytes(image)
                (folder / (name[:-4] + ".thumb.png")).write_bytes(image)
            result["detail"].append(d)
        for (fx, name), chunks in pngs.items():
            if fx == fixture and all(c is not None for c in chunks):
                (folder / (name[:-4] + ".full.png")).write_bytes(base64.b64decode("".join(chunks)))
        (folder / "result.json").write_text(json.dumps(result, indent=1))
        print(f"{fixture}: {len(result['detail'])} views -> {folder}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "print":
        emit(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "rebuild":
        rebuild(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
