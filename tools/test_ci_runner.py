import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import ci_runner


def output(methods=('first', 'second'), code=0):
    rows = []
    for method in methods:
        for status in (1, code):
            rows += ['INSTRUMENTATION_STATUS: class=example.Tests',
                     f'INSTRUMENTATION_STATUS: test={method}',
                     f'INSTRUMENTATION_STATUS: numtests={len(methods)}',
                     f'INSTRUMENTATION_STATUS_CODE: {status}']
    return '\n'.join(rows + [f'OK ({len(methods)} tests)', 'INSTRUMENTATION_CODE: -1', ''])


class InstrumentationContractTest(unittest.TestCase):
    def test_counts_follow_discovery_including_single_test(self):
        for methods in (('single',), ('a', 'b', 'c')):
            self.assertEqual(ci_runner.parse_instrumentation(output(methods)),
                             [('example.Tests', m) for m in methods])

    def test_failures_skips_and_assumptions_are_not_success(self):
        for code in (-1, -2, -3, -4):
            with self.subTest(code=code), self.assertRaises(ValueError):
                ci_runner.parse_instrumentation(output(code=code))

    def test_incomplete_empty_and_inconsistent_output_rejected(self):
        valid = output()
        bad = ['', output(()), valid.replace('INSTRUMENTATION_CODE: -1', ''),
               valid.replace('OK (2 tests)', 'OK (1 test)'),
               valid.replace('numtests=2', 'numtests=3', 1),
               valid.replace('INSTRUMENTATION_STATUS_CODE: 0', '', 1),
               valid.replace('class=example.Tests', 'class=', 1),
               valid + '\nINSTRUMENTATION_FAILED: crashed']
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                ci_runner.parse_instrumentation(text)


class RunnerProcessTest(unittest.TestCase):
    def test_silent_process_times_out_and_retains_partial_log(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / 'raw.txt'
            began = time.monotonic()
            with self.assertRaises(TimeoutError):
                ci_runner.stream([sys.executable, '-u', '-c',
                                  'import time; print("started"); time.sleep(10)'],
                                 log, .2, 'silent', heartbeat=.05)
            self.assertLess(time.monotonic() - began, 3)
            self.assertEqual(log.read_text(), 'started\n')

    def test_nonzero_stage_cannot_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / 'stage.txt'
            result = subprocess.run([sys.executable, ci_runner.__file__, 'stage',
                                     '--name', 'failure', '--log', str(log), '--',
                                     sys.executable, '-c', 'raise SystemExit(7)'], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(json.loads(Path(str(log)+'.json').read_text())['status'], 'failed')

    def test_real_cli_compares_discovery_identities_and_keeps_logs(self):
        # Fake only the adb transport; exercise the real CLI/parser/process/evidence path.
        for mode in ('pass', 'different', 'incomplete'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                adb = root / 'adb'
                adb.write_text('#!'+sys.executable+'\nimport sys\n'
                               'if "instrument" not in sys.argv: sys.exit(0)\n'
                               'discovery = "log" in sys.argv\n'
                               f'a = {output()!r}\nb = {output(("other", "second"))!r}\n'
                               f'mode = {mode!r}\n'
                               'print(a if discovery or mode == "pass" else (b if mode == "different" else "incomplete"))\n')
                adb.chmod(0o755)
                log = root / 'tests.txt'
                env = dict(os.environ, PATH=str(root)+os.pathsep+os.environ['PATH'],
                           GITHUB_SHA='test-commit', GITHUB_STEP_SUMMARY=str(root/'summary'))
                result = subprocess.run([sys.executable, ci_runner.__file__, 'instrument',
                                         '--name', 'tests', '--class', 'example.Tests',
                                         '--log', str(log), '--timeout', '5'], env=env, capture_output=True)
                record = json.loads(Path(str(log)+'.json').read_text())
                self.assertEqual(result.returncode, 0 if mode == 'pass' else 1, result.stdout)
                self.assertEqual(record['head_sha'], 'test-commit')
                self.assertEqual(record['status'], 'passed' if mode == 'pass' else 'failed')
                self.assertTrue(Path(str(log)+'.discovery').exists())
                self.assertTrue(log.exists())


class WiringTest(unittest.TestCase):
    def test_all_instrumentation_scripts_use_checked_runner(self):
        root = Path(__file__).resolve().parents[1]
        for name in ('run_drivemate_replay', 'run_offline_routing_pilot', 'run_unified_zoom_test',
                     'run_phone_display_benchmark', 'run_navigation_soak', 'run_drivemate_soak'):
            path = root / 'tools' / (name + '.sh')
            text = path.read_text()
            self.assertIn('ci_runner.py instrument', text)
            self.assertNotIn('adb shell am instrument', text)
            self.assertNotRegex(text, r'grep .*OK \(')
            self.assertNotIn('|| true --', text)
            subprocess.run(['bash', '-n', str(path)], check=True)
