from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
class RegionalCoverageTest(unittest.TestCase):
    def test_recovery_and_cancellation(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,
                str(ROOT/'app/src/main/java/com/drivemate/app/RegionCandidates.java'),
                str(ROOT/'tests/java/com/drivemate/app/RegionCandidatesTest.java')],check=True)
            subprocess.run(['java','-cp',out,'com.drivemate.app.RegionCandidatesTest'],check=True)
