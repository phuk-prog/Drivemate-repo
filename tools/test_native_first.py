from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
class NativeFirstTest(unittest.TestCase):
    def test_java_policy(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,
                str(ROOT/'app/src/main/java/com/drivemate/app/NativeFirst.java'),
                str(ROOT/'tests/java/com/drivemate/app/NativeFirstPolicyTest.java')],check=True)
            subprocess.run(['java','-cp',out,'com.drivemate.app.NativeFirstPolicyTest'],check=True)

    def test_navigation_departure_policy(self):
        with tempfile.TemporaryDirectory() as out:
            java=ROOT/'app/src/main/java/com/drivemate/app'
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,
                str(java/'StartSnap.java'),str(java/'ReroutePolicy.java'),
                str(ROOT/'tests/java/com/drivemate/app/NavigationDeparturePolicyTest.java')],check=True)
            subprocess.run(['java','-cp',out,'com.drivemate.app.NavigationDeparturePolicyTest'],check=True)
