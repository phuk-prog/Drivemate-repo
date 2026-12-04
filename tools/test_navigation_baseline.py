import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BaselineTest(unittest.TestCase):
    def test_source_only_newest_artifact_cannot_erase_older_camera_baseline(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            gh = root/'gh'
            gh.write_text('#!' + sys.executable + '''
import json,sys
from pathlib import Path
if sys.argv[2]=='list':
 print(json.dumps([{'databaseId':2,'event':'push'},{'databaseId':1,'event':'push'}]))
else:
 out=Path(sys.argv[sys.argv.index('--dir')+1]);out.mkdir(parents=True)
 if sys.argv[3]=='1':
  for name in ('gpu-bench','gpu-bench-five-ways'):
   (out/'unified-zoom-results'/name).mkdir(parents=True)
   (out/'unified-zoom-results'/name/'baseline.txt').write_text('full replay')
 else:(out/'source-handoff.json').write_text('{}')
''')
            gh.chmod(0o755)
            env=dict(os.environ, PATH=str(root)+os.pathsep+os.environ['PATH'], TMPDIR=str(root),
                     GITHUB_RUN_ID='3', GITHUB_STEP_SUMMARY=str(root/'summary'), BASELINE_BRANCH='main')
            subprocess.run(['bash', str(ROOT/'tools/select_navigation_baseline.sh'), 'navigation-tests.yml'],
                           cwd=root, env=env, check=True, capture_output=True)
            self.assertEqual((root/'display-baseline/unified-zoom-results/gpu-bench/baseline.txt').read_text(), 'full replay')
            self.assertIn('full replay run 1', (root/'summary').read_text())
