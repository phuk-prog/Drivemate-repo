from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
class PinGpsTest(unittest.TestCase):
    def test_pin_projection_and_delivery_rules(self):
        with tempfile.TemporaryDirectory() as out:
            src=ROOT/'app/src/main/java/com/drivemate/app'
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,*[str(src/name) for name in ('GeoMath.java','NativeMapProjection.java','PinDropPolicy.java','LocationDeliveryPolicy.java','FixTiming.java')],str(ROOT/'tests/java/com/drivemate/app/PinGpsPolicyTest.java')],check=True)
            subprocess.run(['java','-cp',out,'com.drivemate.app.PinGpsPolicyTest'],check=True)
