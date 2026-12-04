from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
class MapFreshnessTest(unittest.TestCase):
    def test_real_atomic_storage_and_status_policy(self):
        with tempfile.TemporaryDirectory() as out:
            src=ROOT/'app/src/main/java/com/drivemate/app'
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,
                str(src/'MapFreshness.java'),str(src/'VerifiedCatalogStore.java'),
                str(ROOT/'tests/java/com/drivemate/app/MapFreshnessStoreTest.java')],check=True)
            subprocess.run(['java','-Djava.io.tmpdir='+out,'-cp',out,'com.drivemate.app.MapFreshnessStoreTest'],check=True)
