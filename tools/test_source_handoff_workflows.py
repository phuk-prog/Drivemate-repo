from pathlib import Path
import hashlib
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WorkflowHandoffTest(unittest.TestCase):
    def test_acceptance_keeps_all_public_and_private_selections(self):
        text = (ROOT/'tools/run_navigation_acceptance.sh').read_text()
        for name in ('run_hazard_overlay_test.sh', 'run_offline_routing_pilot.sh',
                     'run_drivemate_replay.sh', 'run_unified_zoom_test.sh', 'ui_smoke.sh'):
            self.assertIn('bash tools/' + name, text)
        self.assertNotIn('|| true', text)
        drive = (ROOT/'app/src/androidTest/java/com/drivemate/app/DriveLabTest.java').read_text()
        self.assertIn('startView.performClick()', drive)
        self.assertIn('START_DRAW_LIMIT_MS = 2500', drive)

    def test_repository_workflow_uses_handoff_without_bypassing_coverage(self):
        public = ROOT/'.github/workflows/public-tests.yml'
        if public.exists():
            text = public.read_text()
            self.assertIn('needs: [build, replay, security]', text)
            self.assertIn("if: github.event_name == 'push' && github.ref == 'refs/heads/main'", text)
            self.assertIn('script: bash tools/run_navigation_acceptance.sh', text)
            self.assertIn('python3 tools/source_handoff.py produce', text)
            self.assertIn('test_source_handoff_workflows.py', text)
            self.assertIn('report_display_benchmark.py', text)
            self.assertIn('--enforce', text)
        else:
            replay = (ROOT/'.github/workflows/navigation-tests.yml').read_text()
            self.assertIn("if: github.event_name == 'push' || github.event_name == 'pull_request'", replay)
            self.assertIn('python3 tools/source_handoff.py probe', replay)
            self.assertIn("if: steps.public_source.outputs.reusable != 'true'", replay)
            self.assertIn('script: bash tools/run_navigation_acceptance.sh', replay)
            self.assertIn('source-handoff.json', replay)
            signing = (ROOT/'.github/workflows/signed-release.yml').read_text()
            self.assertIn('python3 tools/source_handoff.py require', signing)
            self.assertEqual(signing.count('python3 tools/release_gate.py --require'), 2)
            self.assertNotIn(':app:testDebugUnitTest', signing)
            self.assertIn('environment: drivemate-release', signing)
            self.assertIn('if [[ "$CERT" != "$EXPECTED" ]]', signing)
