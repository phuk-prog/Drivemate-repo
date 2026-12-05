import os, tempfile, unittest
import eta_report as er


class EtaReportTest(unittest.TestCase):
    def test_report(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            f.write('{"error_pct":10.0}\njunk\n{"error_pct":-5.0}\n{"error_pct":2.0}\n{"error_pct":20.0}\n')
            name = f.name
        try:
            r = er.report(er.load(name))
        finally:
            os.unlink(name)
        self.assertEqual(r["trips"], 4)
        self.assertEqual(r["p50_abs_error_pct"], 5.0)
        self.assertEqual(r["p95_abs_error_pct"], 20.0)
        self.assertEqual(er.report([])["p95_abs_error_pct"], None)


if __name__ == "__main__":
    unittest.main()
