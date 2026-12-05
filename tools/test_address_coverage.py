import gzip, json, os, tempfile, unittest
import address_coverage as ac


class AddressCoverageTest(unittest.TestCase):
    def test_counts(self):
        with tempfile.TemporaryDirectory() as d:
            tile = {"places": [["1 A St", 1, 2, "address", "X1 1AA"], ["A St", 1, 2, "street", None]],
                    "features": [[1, {"building": "yes", "addr:housenumber": "1", "addr:street": "A St", "addr:postcode": "X1 1AA"}, []],
                                 [2, {"building": "yes"}, []], [3, {"highway": "primary"}, []]]}
            with gzip.open(os.path.join(d, "t.dmt.gz"), "wb") as f:
                f.write(json.dumps(tile).encode())
            with open(os.path.join(d, "manifest.json"), "w") as f:
                json.dump({"region_id": "r", "tiles": {"t": {"name": "t.dmt.gz"}}}, f)
            r = ac.coverage(d)
        self.assertEqual(r["buildings"], 2)
        self.assertEqual(r["buildings_with_number_or_name"], 1)
        self.assertEqual(r["percent_with_street"], 50.0)
        self.assertEqual(r["place_rows"]["address"], 1)


if __name__ == "__main__":
    unittest.main()
