import unittest
from pathlib import Path
from bump_release_version import advance

# signed-release.yml lives in phuk-prog/Drivemate-apk. Its release job checks out this repository and
# copies that workflow in before running these tests; in a plain Drivemate-repo checkout they are skipped.
SIGNED_RELEASE=Path(__file__).resolve().parents[1]/'.github/workflows/signed-release.yml'
needs_signed_release=unittest.skipUnless(SIGNED_RELEASE.exists(),'signed-release.yml lives in Drivemate-apk')

class VersionTest(unittest.TestCase):
    def setUp(self):
        self.v={"versionName":"2.0.2","versionCode":200014,"lastLegacyDistributedCode":200013}
        self.g="    versionCode 200014\n    versionName '2.0.2'\n"
    def test_advance(self):
        v,g=advance(self.v,self.g,"2.0.3")
        self.assertEqual(v["versionCode"],200015)
        self.assertIn("versionName '2.0.3'",g)
        self.assertEqual(self.v["versionCode"],200014)
    def test_reject_duplicate_or_old(self):
        for name in ("2.0.2","1.9.9","2.0.3-rc"):
            with self.assertRaises(ValueError):advance(self.v,self.g,name)
    def test_reject_drift(self):
        with self.assertRaises(ValueError):advance(self.v,self.g.replace("200014","200015"),"2.0.3")

@needs_signed_release
class ConsolidationSigningTest(unittest.TestCase):
    def test_release_requires_explicit_dispatch(self):
        from pathlib import Path
        source=(Path(__file__).resolve().parents[1]/'.github/workflows/signed-release.yml').read_text()
        trigger=source.split('\non:\n',1)[1].split('\nconcurrency:',1)[0]
        self.assertIn('workflow_dispatch:',trigger)
        self.assertNotIn('push:',trigger)
        self.assertIn("github.ref == 'refs/heads/main' && github.event_name == 'workflow_dispatch'",source)
        self.assertIn('environment: drivemate-release',source)

@needs_signed_release
class EmulatorGateReuseTest(unittest.TestCase):
    def test_gate_skipped_only_for_passed_replay_of_same_commit(self):
        from pathlib import Path
        source=(Path(__file__).resolve().parents[1]/'.github/workflows/signed-release.yml').read_text()
        prior=source.split('id: prior',1)[1].split('- name:',1)[0]
        self.assertIn('repos/$SOURCE_REPO/actions/workflows/navigation-tests.yml/runs?head_sha=$SOURCE_SHA&event=push',prior)
        self.assertIn('select(.head_sha == env.SOURCE_SHA)',prior)
        self.assertIn('.conclusion == "success"',prior)
        gate=source.split('- name: Offline emulator acceptance gate',1)[1].split('- name:',1)[0]
        self.assertIn("if: steps.prior.outputs.passed != 'true'",gate)
        self.assertIn('run_drivemate_replay.sh',gate)
        replay=(Path(__file__).resolve().parents[1]/'.github/workflows/navigation-tests.yml').read_text()
        # The reused run must execute the same emulator scripts as the release gate.
        script=gate.split('script:',1)[1].strip().splitlines()[0]
        self.assertIn(script,replay)
        self.assertIn('branches: [main]',replay)

class WorkflowEfficiencyTest(unittest.TestCase):
    @needs_signed_release
    def test_replay_reuse_skips_only_test_preparation(self):
        from pathlib import Path
        source=(Path(__file__).resolve().parents[1]/'.github/workflows/signed-release.yml').read_text()
        self.assertLess(source.index('id: prior'),source.index('Prepare offline instrumentation only'))
        prepare=source.split('- name: Prepare offline instrumentation only',1)[1].split('- name:',1)[0]
        self.assertIn("if: steps.prior.outputs.passed != 'true'",prepare)
        self.assertIn(':app:assembleDebug :app:assembleDebugAndroidTest',prepare)
        release=source.split('- name: Build unsigned release APK',1)[1].split('- name:',1)[0]
        self.assertNotIn('if:',release)
        self.assertIn(':app:assembleRelease',release)
    def test_endurance_follows_successful_signing_on_exact_commit(self):
        from pathlib import Path
        source=(Path(__file__).resolve().parents[1]/'.github/workflows/navigation-tests.yml').read_text()
        self.assertIn('workflows: [DriveMate verified signed release]',source)
        self.assertIn("github.event.workflow_run.conclusion == 'success'",source)
        self.assertIn("github.event.workflow_run.event == 'workflow_dispatch'",source)
        self.assertIn('github.event.workflow_run.head_repository.full_name == github.repository',source)
        self.assertIn("github.event.workflow_run.head_branch == 'main'",source)
        self.assertIn('ref: ${{ github.event.workflow_run.head_sha || github.sha }}',source)
        self.assertIn('navigation-endurance-',source)
        self.assertIn("github.event_name != 'workflow_run' &&",source)
    def test_map_preflight_fails_for_missing_asset(self):
        from unittest.mock import patch
        import json
        from verify_release_map_assets import check_metadata
        for assets in ([],[{"name":"wrong","size":5,"state":"uploaded"}],[{"name":"map","size":0,"state":"uploaded"}]):
            with patch('verify_release_map_assets.subprocess.check_output',return_value=json.dumps({"assets":assets})):
                with self.assertRaises(SystemExit):check_metadata({"tag":"fixed"},"map")
        with patch('verify_release_map_assets.subprocess.check_output',return_value=json.dumps({"assets":[{"name":"map","size":5,"state":"uploaded"}]})):
            check_metadata({"tag":"fixed"},"map")
