"""Run the Android-independent hazard display regression checks with a local JDK."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class RouteHazardVisibilityTest(unittest.TestCase):
    def test_java_policy(self):
        with tempfile.TemporaryDirectory() as out:
            source = ROOT / 'app/src/main/java/com/drivemate/app'
            subprocess.run(['java', '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-d', out,
                            str(source / 'GeoMath.java'), str(source / 'RouteHazardVisibility.java'),
                            str(ROOT / 'tests/java/com/drivemate/app/RouteHazardVisibilityTest.java')], check=True)
            subprocess.run(['java', '-cp', out, 'com.drivemate.app.RouteHazardVisibilityTest'], check=True)

if __name__ == '__main__':
    unittest.main()
