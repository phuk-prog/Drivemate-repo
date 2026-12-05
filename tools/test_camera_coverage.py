import gzip, json, os, tempfile, unittest
import camera_coverage as cc


class CameraCoverageTest(unittest.TestCase):
    def test_counts_and_dedup(self):
        with tempfile.TemporaryDirectory() as d:
            cam = lambda i, t: [i, 1, 2, dict({"highway": "speed_camera"}, **t)]
            tile = {"roadside_nodes": [cam(1, {"maxspeed": "30 mph"}), cam(1, {}), cam(2, {"direction": "N"}),
                                       [3, 1, 2, {"highway": "crossing"}]],
                    "enforcement": [[9, {}, []]]}
            with gzip.open(os.path.join(d, "t.dmt.gz"), "wb") as f:
                f.write(json.dumps(tile).encode())
            with open(os.path.join(d, "manifest.json"), "w") as f:
                json.dump({"region_id": "r", "tiles": {"t": {"name": "t.dmt.gz"}}}, f)
            r = cc.coverage(d)
        self.assertEqual((r["speed_cameras_mapped"], r["with_direction"], r["with_maxspeed"], r["enforcement_relations"]), (2, 1, 1, 1))


if __name__ == "__main__":
    unittest.main()
