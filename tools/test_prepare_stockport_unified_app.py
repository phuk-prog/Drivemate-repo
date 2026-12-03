"""Exercise the preparation command orchestration without multi-GB network downloads."""
import io
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

class PreparationTest(unittest.TestCase):
    def test_all_commands_are_executable_and_search_is_included(self):
        original=Path(__file__).with_name('prepare_stockport_unified_app.py').read_text()
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);tool=root/'tools/prepare_stockport_unified_app.py'
            tool.parent.mkdir();tool.write_text(original)
            commands=[]
            def run(command,**kwargs):
                self.assertTrue(all(isinstance(arg,str) for arg in command))
                commands.append(command)
                if '--search-out' in command:
                    out=Path(command[command.index('--out')+1]);out.mkdir(exist_ok=True,parents=True)
                    (out/'manifest.json').write_text('{}')
                    Path(command[command.index('--signals-out')+1]).write_bytes(bytes(8040))
                    Path(command[command.index('--roadside-out')+1]).write_bytes(bytes(9040))
            with patch('urllib.request.urlopen',side_effect=lambda *a,**k:io.BytesIO(b'# pinned compiler\n')),patch('subprocess.run',side_effect=run):
                runpy.run_path(str(tool))
            self.assertTrue(any(len(c)==2 and c[1].endswith('/test_roadside_points.py') for c in commands))
            self.assertTrue(any('--search-out' in c for c in commands))
            self.assertTrue(any('test_build_uk_search' in c for c in commands))
