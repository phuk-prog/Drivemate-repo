from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
class UserMessagesTest(unittest.TestCase):
    def test_failure_guidance_and_help_compilation(self):
        with tempfile.TemporaryDirectory() as out:
            src=ROOT/'app/src/main/java/com/drivemate/app'
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,
                str(src/'AppHelp.java'),str(src/'RouteMessages.java'),str(src/'TrafficTimingPolicy.java'),
                str(ROOT/'tests/java/com/drivemate/app/UserMessagesPolicyTest.java')],check=True)
            subprocess.run(['java','-cp',out,'com.drivemate.app.UserMessagesPolicyTest'],check=True)
