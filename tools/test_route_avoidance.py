from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT = Path(__file__).resolve().parents[1]
class RouteAvoidanceTest(unittest.TestCase):
    def test_policy_and_settings_contract(self):
        with tempfile.TemporaryDirectory() as out:
            src = ROOT / 'app/src/main/java/com/drivemate/app'
            subprocess.run(['java', '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-d', out,
                            str(src / 'RoutePreferences.java'), str(src / 'NativeFirst.java'), str(src / 'SettingsGroups.java'),
                            str(ROOT / 'tests/java/com/drivemate/app/RouteAvoidancePolicyTest.java')], check=True)
            subprocess.run(['java', '-cp', out, 'com.drivemate.app.RouteAvoidancePolicyTest'], check=True)
