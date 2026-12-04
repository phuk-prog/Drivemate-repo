import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import source_handoff as handoff


SHA = 'a' * 40
WORKFLOW = b'name: reviewed public acceptance\n'
DIGEST = hashlib.sha256(WORKFLOW).hexdigest()


def run(ident=10, attempt=1):
    return dict(id=ident, run_attempt=attempt, head_sha=SHA, head_branch='main', event='push',
                head_repository={'full_name': handoff.PUBLIC_REPOSITORY}, path=handoff.WORKFLOW,
                status='completed', conclusion='success')


def jobs():
    return [dict(id=i, name=name, status='completed', conclusion='success')
            for i, name in enumerate(sorted(handoff.REQUIRED_JOBS), 1)]


class HandoffTest(unittest.TestCase):
    def test_public_api_fallback_is_an_unauthenticated_get_to_the_fixed_repository(self):
        from unittest.mock import MagicMock
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"ok":true}'
        with patch.object(handoff.subprocess, 'check_output', side_effect=subprocess.CalledProcessError(1, ['gh'])), \
                patch.object(handoff.urllib.request, 'urlopen', return_value=response) as opened:
            self.assertEqual(handoff.api('repos/' + handoff.PUBLIC_REPOSITORY + '/git/ref/heads/main'), {'ok': True})
            request = opened.call_args.args[0]
            self.assertEqual(request.get_method(), 'GET')
            self.assertNotIn('Authorization', request.headers)
            self.assertTrue(request.full_url.startswith('https://api.github.com/repos/' + handoff.PUBLIC_REPOSITORY + '/'))
        with self.assertRaises(handoff.HandoffError):
            handoff.api('repos/other/private/actions/runs')

    def evaluate(self, **changes):
        params = dict(run=run(), jobs=jobs(), public_sha=SHA, local={'source_digest': 'b'*64},
                      remote={'source_digest': 'b'*64}, workflow_bytes=WORKFLOW,
                      expected_workflow_digest=DIGEST)
        params.update(changes)
        return handoff.evaluate(**params)

    def test_exact_success_returns_source_run_and_attempt(self):
        result = self.evaluate()
        self.assertTrue(result['verified'])
        self.assertEqual(result['public_sha'], SHA)
        self.assertEqual(result['run_id'], 10)
        self.assertEqual(result['run_attempt'], 1)
        self.assertEqual(set(result['jobs']), handoff.REQUIRED_JOBS)

    def test_wrong_repo_branch_event_commit_or_workflow_is_rejected(self):
        for field, value in [('head_sha', 'c'*40), ('head_branch', 'feature'),
                             ('event', 'pull_request'), ('event', 'workflow_dispatch'),
                             ('path', '.github/workflows/other.yml'),
                             ('head_repository', {'full_name': 'fork/repo'})]:
            value_run = run(); value_run[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(handoff.HandoffError):
                self.evaluate(run=value_run)

    def test_every_non_success_run_and_required_job_blocks_reuse(self):
        for state in ('failure', 'cancelled', 'timed_out', 'skipped', 'neutral', None):
            bad = run(); bad['conclusion'] = state
            with self.subTest(state=state), self.assertRaises(handoff.HandoffError):
                self.evaluate(run=bad)
            for job in jobs():
                rows = jobs()
                next(j for j in rows if j['name'] == job['name'])['conclusion'] = state
                with self.subTest(job=job['name'], state=state), self.assertRaises(handoff.HandoffError):
                    self.evaluate(jobs=rows)
        for status in ('queued', 'in_progress'):
            bad = run(); bad['status'] = status
            with self.assertRaises(handoff.HandoffError):
                self.evaluate(run=bad)

    def test_missing_or_duplicate_job_is_rejected(self):
        for rows in (jobs()[1:], jobs() + [jobs()[0]]):
            with self.assertRaises(handoff.HandoffError):
                self.evaluate(jobs=rows)

    def test_different_source_map_or_workflow_cannot_reuse_tests(self):
        for changes in ({'remote': {'source_digest': 'c'*64}},
                        {'remote': {'source_digest': 'b'*64, 'map_lock_blob': 'c'*40}},
                        {'workflow_bytes': b'name: weakened tests\n'}):
            with self.assertRaises(handoff.HandoffError):
                self.evaluate(**changes)


class LiveLookupTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.contract = dict(schema=1, prefixes=['app/src/', 'gradle/', 'tests/java/'],
                             files=['release/map-lock.json', handoff.CONTRACT, 'app/build.gradle'])
        data = {handoff.CONTRACT: json.dumps(self.contract), 'release/map-lock.json': '{}',
                'app/build.gradle': 'build', 'app/src/main/AndroidManifest.xml': 'manifest',
                'gradle/wrapper.properties': 'checksum', 'tests/java/Test.java': 'test',
                handoff.WORKFLOW: WORKFLOW.decode(), 'release/public-tests-workflow.sha256': DIGEST}
        for path, content in data.items():
            target = self.root / path; target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
        self.git('init', '-q'); self.git('add', '.')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture')
        self.tree = handoff.git_tree(self.root)
        self.runs, self.rows, self.moved, self.rerun, self.truncated = [run()], jobs(), False, False, False
        self.main_reads = 0

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root)

    def reader(self, path):
        if path.endswith('/git/ref/heads/main'):
            self.main_reads += 1
            return {'object': {'sha': 'c'*40 if self.moved and self.main_reads > 1 else SHA}}
        if '/git/trees/' in path:
            return dict(truncated=self.truncated, tree=self.tree)
        if '/git/blobs/' in path:
            return dict(encoding='base64', content=base64.b64encode(WORKFLOW).decode())
        if '/runs?head_sha=' in path:
            return dict(total_count=len(self.runs), workflow_runs=self.runs)
        if '/jobs?' in path:
            return dict(total_count=len(self.rows), jobs=self.rows)
        if '/actions/runs/' in path:
            return dict(run(), run_attempt=2 if self.rerun else 1)
        raise AssertionError(path)

    def verify(self):
        return handoff.verify_public_source(self.root, self.reader)

    def test_network_free_end_to_end_git_and_api_contract(self):
        result = self.verify()
        self.assertTrue(result['verified'])
        self.assertEqual(result['input_count'], 6)

    def test_latest_failed_run_or_attempt_never_reuses_old_success(self):
        for ident, attempt in ((11, 1), (10, 2)):
            self.runs = [run(), dict(run(ident, attempt), conclusion='failure')]
            with self.assertRaises(handoff.HandoffError):
                self.verify()

    def test_source_mutation_map_mutation_and_file_addition_change_identity(self):
        for path in ('app/src/main/New.java', 'app/build.gradle', 'release/map-lock.json'):
            changed = copy.deepcopy(self.tree)
            matching = next((x for x in changed if x['path'] == path), None)
            if matching:
                matching['sha'] = 'c'*40
            else:
                changed.append(dict(path=path, mode='100644', type='blob', sha='c'*40))
            with self.assertRaises(handoff.HandoffError):
                with patch.object(self, 'tree', changed):
                    self.verify()

    def test_changed_checkout_missing_file_symlink_and_truncated_tree_block(self):
        original = self.tree
        for tree in (original[1:], original + [dict(path='app/src/link', mode='120000', type='blob', sha='c'*40)]):
            with self.assertRaises(handoff.HandoffError), patch.object(self, 'tree', tree):
                self.verify()
        self.truncated = True
        with self.assertRaises(handoff.HandoffError):
            self.verify()
        self.truncated = False
        (self.root/'app/build.gradle').write_text('changed after checkout')
        with self.assertRaises(handoff.HandoffError):
            self.verify()

    def test_moving_main_and_rerun_during_verification_block(self):
        for field in ('moved', 'rerun'):
            with patch.object(self, field, True), self.assertRaises(handoff.HandoffError):
                self.verify()
            self.main_reads = 0

    def test_probe_drops_stale_report_on_api_failure(self):
        output = self.root/'source-handoff.json'; output.write_text('{"verified":true}')
        with patch('sys.argv', ['handoff', 'probe', '--output', str(output)]), \
                patch.object(handoff, 'verify_public_source', side_effect=OSError('offline')):
            handoff.main()
        self.assertFalse(output.exists())

    def test_producer_rejects_pr_and_missing_or_failed_checks(self):
        env = dict(GITHUB_REPOSITORY=handoff.PUBLIC_REPOSITORY,
                   GITHUB_EVENT_NAME='pull_request', GITHUB_REF='refs/heads/main')
        with patch.dict(os.environ, env), patch('sys.argv', ['handoff', 'produce']), \
                self.assertRaises(SystemExit):
            handoff.main()
        env['GITHUB_EVENT_NAME'] = 'push'
        for state in ('failure', 'skipped', ''):
            with patch.dict(os.environ, dict(env, RESULT_BUILD='success', RESULT_REPLAY=state,
                                            RESULT_SECURITY='success')), \
                    patch('sys.argv', ['handoff', 'produce']), self.assertRaises(SystemExit):
                handoff.main()

    def test_producer_records_the_actual_tested_checkout(self):
        commit = self.git('rev-parse', 'HEAD').decode().strip()
        env = dict(GITHUB_REPOSITORY=handoff.PUBLIC_REPOSITORY, GITHUB_EVENT_NAME='push',
                   GITHUB_REF='refs/heads/main', GITHUB_SHA=commit, GITHUB_RUN_ID='10',
                   GITHUB_RUN_ATTEMPT='2', RESULT_BUILD='success', RESULT_REPLAY='success',
                   RESULT_SECURITY='success')
        previous = Path.cwd()
        try:
            os.chdir(self.root)
            with patch.dict(os.environ, env), patch('sys.argv', ['handoff', 'produce']):
                handoff.main()
            report = json.loads(Path('source-handoff.json').read_text())
            self.assertEqual(report['public_sha'], commit)
            self.assertEqual(report['run_attempt'], 2)
            self.assertEqual(report['source_digest'], handoff.local_identity(self.root)[0]['source_digest'])
        finally:
            os.chdir(previous)
