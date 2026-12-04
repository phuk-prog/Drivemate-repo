from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
class EtaTrafficTest(unittest.TestCase):
    def test_segment_timing_and_traffic_freshness(self):
        with tempfile.TemporaryDirectory() as out:
            src=ROOT/'app/src/main/java/com/drivemate/app'
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,
                str(src/'RouteTiming.java'),str(src/'TrafficTimingPolicy.java'),str(src/'RouteMessages.java'),
                str(ROOT/'tests/java/com/drivemate/app/EtaTrafficPolicyTest.java')],check=True)
            subprocess.run(['java','-cp',out,'com.drivemate.app.EtaTrafficPolicyTest'],check=True)
