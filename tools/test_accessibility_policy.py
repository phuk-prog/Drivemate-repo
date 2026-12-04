from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
class AccessibilityPolicyTest(unittest.TestCase):
    def test_target_sizes_and_large_text_reflow(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,
                str(ROOT/'app/src/main/java/com/drivemate/app/AccessibilityPolicy.java'),
                str(ROOT/'tests/java/com/drivemate/app/AccessibilityPolicyHostTest.java')],check=True)
            subprocess.run(['java','-cp',out,'com.drivemate.app.AccessibilityPolicyHostTest'],check=True)
