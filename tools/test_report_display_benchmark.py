#!/usr/bin/env python3
"""Network-free tests for tools/report_display_benchmark.py (synthetic evidence folders)."""
import base64
import contextlib
import io
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_display_benchmark as rdb  # noqa: E402
import display_evidence_log as del_  # noqa: E402

COLS, ROWS = 48, 80


def png(width=64, height=64, shade=200):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    raw = b"".join(b"\x00" + bytes([shade]) * width * 3 for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def write_run(folder, luma=120, route=0.01, shade=200, signature=True, changed_cells=0):
    folder.mkdir(parents=True, exist_ok=True)
    detail = []
    for night in (False, True):
        for z in (12, 14, 16, 18, 20):
            for t in (0, 45):
                name = f'{"night" if night else "day"}-z{z}-t{t}.png'
                (folder / name).write_bytes(png(shade=shade))
                cells = bytearray([luma]) * (COLS * ROWS)
                for i in range(changed_cells):
                    cells[i] = (luma + 100) % 256
                d = {"zoom": z, "tilt": t, "actualTilt": t, "night": night, "segments": 100, "names": 5,
                     "width": 1080, "height": 2000, "nominalWidthMetres": 1000.0, "image": name, "quality": 1}
                if signature:
                    d["mapSignature"] = {"columns": COLS, "rows": ROWS, "luma": cells.hex(), "crop": [0, 0, 1080, 2000],
                                         "routePixelShare": route,
                                         "thumb": {"columns": 16, "rows": 8, "screen": [64, 64],
                                                   "rgbBase64": base64.b64encode(bytes(i % 251 for i in range(16 * 8 * 3))).decode()}}
                detail.append(d)
    timing = {"current": {"drawP95Ms": 10.0, "gapP95Ms": 30.0, "glSubmissionFps": 30.0}}
    result = {"fixture": "stockport-pinned-v1", "sourceSha256": "a" * 64, "centerLat": 53.4, "centerLon": -2.16,
              "checkedEdges": 10, "sourceShapes": 50, "device": "emu", "sdk": 34,
              "graphics": {"vendor": "v", "renderer": "r", "version": "1"},
              "persistentRoute": {"routeMeshRebuilds": 0}, "detail": detail,
              "panZoom": timing, "tiltRotate": timing, "zoomSweep": timing}
    (folder / "result.json").write_text(json.dumps(result))
    return folder


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def report(self, cur, base):
        return rdb.compare(rdb.read_run(cur), rdb.read_run(base))

    def test_identical_map_with_different_screen_pixels_is_unchanged(self):
        # The clock in the status bar changes the whole-screen PNG; the map-area signature does not.
        base = write_run(self.tmp / "base", shade=200)
        cur = write_run(self.tmp / "cur", shade=201)
        out = self.report(cur, base)
        self.assertEqual(out["baselineStatus"], "comparable")
        self.assertFalse(any(v["changed"] for v in out["visualChanges"]))
        self.assertEqual(out["regressions"], [])

    def test_small_noise_tolerated_and_real_change_detected(self):
        base = write_run(self.tmp / "base")
        noise = write_run(self.tmp / "noise", changed_cells=int(COLS * ROWS * .005))
        real = write_run(self.tmp / "real", changed_cells=int(COLS * ROWS * .2))
        self.assertFalse(any(v["changed"] for v in self.report(noise, base)["visualChanges"]))
        changes = self.report(real, base)["visualChanges"]
        self.assertTrue(all(v["changed"] for v in changes))
        self.assertAlmostEqual(changes[0]["changedCellShare"], .2, places=2)

    def test_route_disappearing_is_a_regression_and_enforce_exits_2(self):
        base = write_run(self.tmp / "base", route=0.01)
        cur = write_run(self.tmp / "cur", route=0.001)
        self.assertEqual(len(self.report(cur, base)["regressions"]), 20)
        slimmer = write_run(self.tmp / "slim", route=0.004)  # a thinner route is not a regression
        self.assertEqual(self.report(slimmer, base)["regressions"], [])
        tool = Path(__file__).resolve().parent / "report_display_benchmark.py"
        run = subprocess.run([sys.executable, str(tool), str(cur), "--output", str(self.tmp / "o.json"),
                              "--baseline", str(base), "--enforce"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
        self.assertIn("REGRESSION", run.stdout)
        ok = subprocess.run([sys.executable, str(tool), str(slimmer), "--output", str(self.tmp / "o2.json"),
                             "--baseline", str(base), "--enforce"], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

    def test_old_evidence_without_signature_falls_back_to_hash(self):
        base = write_run(self.tmp / "base", signature=False)
        cur = write_run(self.tmp / "cur")
        out = self.report(cur, base)
        self.assertIn("hash", out["visualChanges"][0]["method"])
        self.assertEqual(out["regressions"], [])

    def test_invalid_signature_rejected(self):
        cur = write_run(self.tmp / "cur")
        r = json.loads((cur / "result.json").read_text())
        r["detail"][0]["mapSignature"]["luma"] = "00"
        (cur / "result.json").write_text(json.dumps(r))
        with self.assertRaises(ValueError):
            rdb.read_run(cur)


class EvidenceLogTest(unittest.TestCase):
    def test_print_then_rebuild_round_trips_and_stays_comparable(self):
        tmp = Path(tempfile.mkdtemp())
        run = write_run(tmp / "run", changed_cells=7)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            del_.emit(run)
        lines = buf.getvalue().splitlines()
        self.assertTrue(all(len(l) < del_.CHUNK + 200 for l in lines))
        log = tmp / "job.log"
        log.write_text("".join(f"2026-11-30T19:00:00.0Z {l}\n" for l in lines))
        with contextlib.redirect_stdout(io.StringIO()):
            del_.rebuild(log, tmp / "out")
        rebuilt = tmp / "out" / "stockport-pinned-v1"
        self.assertTrue((rebuilt / "day-z12-t0.thumb.png").read_bytes().startswith(b"\x89PNG"))
        self.assertEqual((rebuilt / "day-z16-t0.full.png").read_bytes(), (run / "day-z16-t0.png").read_bytes())
        out = rdb.compare(rdb.read_run(rebuilt), rdb.read_run(run))
        self.assertEqual(out["baselineStatus"], "comparable")
        self.assertFalse(any(v["changed"] for v in out["visualChanges"]))


if __name__ == "__main__":
    unittest.main()
