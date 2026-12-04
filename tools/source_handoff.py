#!/usr/bin/env python3
"""Bind public acceptance to exact shared Git inputs; never execute downloaded evidence."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.request

PUBLIC_REPOSITORY = 'phuk-prog/Drivemate-repo'
WORKFLOW = '.github/workflows/public-tests.yml'
REQUIRED_JOBS = {'build', 'replay', 'security', 'handoff'}
CONTRACT = 'release/source-contract.json'
SHA = re.compile(r'[0-9a-f]{40}')


class HandoffError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise HandoffError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def inventory(tree, contract):
    require(contract.get('schema') == 1, 'Unsupported source contract')
    files, prefixes = set(contract['files']), tuple(contract['prefixes'])
    rows = []
    for entry in tree:
        path = entry['path']
        if path not in files and not path.startswith(prefixes):
            continue
        if entry.get('type') == 'tree':
            continue
        require(entry.get('type') == 'blob' and entry.get('mode') in ('100644', '100755'),
                'Shared inputs must be regular Git files')
        require(SHA.fullmatch(entry.get('sha', '')) is not None, 'Invalid input object identity')
        require(not path.startswith('/') and '..' not in path.split('/'), 'Unsafe input path')
        rows.append([path, entry['mode'], entry['sha']])
    paths = [r[0] for r in rows]
    require(len(paths) == len(set(paths)), 'Duplicate shared input path')
    require(files.issubset(paths), 'Required shared input missing')
    require(all(any(p.startswith(prefix) for p in paths) for prefix in prefixes),
            'Required shared input subtree missing')
    require('app/src/main/AndroidManifest.xml' in paths, 'Android source missing')
    rows.sort()
    return {'source_digest': hashlib.sha256(canonical(rows)).hexdigest(),
            'map_lock_blob': next(r[2] for r in rows if r[0] == 'release/map-lock.json'),
            'input_count': len(rows)}


def git_tree(root):
    raw = subprocess.check_output(['git', 'ls-tree', '-rz', 'HEAD'], cwd=root)
    result = []
    for row in raw.split(b'\0'):
        if row:
            identity, path = row.decode().split('\t', 1)
            mode, kind, sha = identity.split()
            result.append(dict(path=path, mode=mode, type=kind, sha=sha))
    return result


def local_identity(root):
    contract = json.loads((root / CONTRACT).read_text())
    scope = contract['files'] + contract['prefixes']
    require(subprocess.run(['git', 'diff', '--quiet', 'HEAD', '--', *scope], cwd=root).returncode == 0,
            'Shared tracked inputs changed after checkout')
    return inventory(git_tree(root), contract), contract


def api(path):
    require(path.startswith('repos/' + PUBLIC_REPOSITORY + '/'), 'Unexpected public API repository')
    try:
        return json.loads(subprocess.check_output(['gh', 'api', path], text=True, timeout=60,
                                                 stderr=subprocess.PIPE))
    except subprocess.CalledProcessError:
        # A repository-scoped GITHUB_TOKEN may not read another repository's Actions.
        # Public GETs require no credential. Rate limits and other errors still fail closed.
        request = urllib.request.Request('https://api.github.com/' + path,
                                         headers={'Accept': 'application/vnd.github+json',
                                                  'User-Agent': 'DriveMate-source-handoff'})
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = response.read(16_000_001)
        require(len(payload) <= 16_000_000, 'Public API response exceeds bound')
        return json.loads(payload)


def evaluate(run, jobs, public_sha, local, remote, workflow_bytes, expected_workflow_digest):
    require(SHA.fullmatch(public_sha) is not None, 'Invalid public main identity')
    require(run.get('head_sha') == public_sha and run.get('head_branch') == 'main'
            and run.get('event') == 'push'
            and (run.get('head_repository') or {}).get('full_name') == PUBLIC_REPOSITORY
            and run.get('path') == WORKFLOW, 'Untrusted public test run')
    require(run.get('status') == 'completed' and run.get('conclusion') == 'success',
            'Latest public main tests are not successful')
    require(hashlib.sha256(workflow_bytes).hexdigest() == expected_workflow_digest,
            'Public workflow differs from the private reviewed contract')
    for name in REQUIRED_JOBS:
        matches = [j for j in jobs if j.get('name') == name]
        require(len(matches) == 1 and matches[0].get('status') == 'completed'
                and matches[0].get('conclusion') == 'success',
                'Missing or unsuccessful required public job: ' + name)
    require(local == remote, 'Public tested inputs or map pins differ from the private build')
    return dict(schema=1, verified=True, repository=PUBLIC_REPOSITORY, public_sha=public_sha,
                run_id=run['id'], run_attempt=run.get('run_attempt', 1),
                workflow_sha256=expected_workflow_digest,
                jobs={j['name']: j['id'] for j in jobs if j['name'] in REQUIRED_JOBS}, **local)


def verify_public_source(root=Path('.'), reader=api):
    local, contract = local_identity(root)
    expected = (root / 'release/public-tests-workflow.sha256').read_text().strip()
    require(re.fullmatch(r'[0-9a-f]{64}', expected) is not None, 'Invalid reviewed workflow digest')
    prefix = 'repos/' + PUBLIC_REPOSITORY
    public_sha = reader(prefix + '/git/ref/heads/main')['object']['sha']
    require(SHA.fullmatch(public_sha) is not None, 'Invalid public main identity')
    tree = reader(prefix + '/git/trees/' + public_sha + '?recursive=1')
    require(tree.get('truncated') is False, 'Incomplete public input inventory')
    remote = inventory(tree['tree'], contract)
    require(local == remote, 'Public tested inputs or map pins differ from the private build')
    wf = [e for e in tree['tree'] if e['path'] == WORKFLOW and e.get('type') == 'blob']
    require(len(wf) == 1, 'Public workflow identity missing')
    blob = reader(prefix + '/git/blobs/' + wf[0]['sha'])
    require(blob.get('encoding') == 'base64', 'Unsupported public workflow encoding')
    workflow_bytes = base64.b64decode(blob['content'], validate=False)
    runs = reader(prefix + '/actions/workflows/public-tests.yml/runs?head_sha=' + public_sha + '&event=push&per_page=100')
    require(runs.get('total_count', 0) <= 100, 'Public run inventory incomplete')
    require(bool(runs['workflow_runs']), 'No exact-main public test run')
    latest = max(runs['workflow_runs'], key=lambda r: (r['id'], r.get('run_attempt', 1)))
    attempt = latest.get('run_attempt', 1)
    require(type(latest['id']) is int and latest['id'] > 0 and type(attempt) is int and attempt > 0,
            'Invalid public run identity')
    jobs = reader(prefix + f"/actions/runs/{latest['id']}/attempts/{attempt}/jobs?per_page=100")
    require(jobs.get('total_count', 0) <= 100, 'Public job inventory incomplete')
    report = evaluate(latest, jobs['jobs'], public_sha, local, remote, workflow_bytes, expected)
    # A rerun or moving main must not turn a previously passing result into authority.
    current = reader(prefix + f"/actions/runs/{latest['id']}")
    require(current.get('run_attempt', 1) == attempt and current.get('status') == 'completed'
            and current.get('conclusion') == 'success', 'Public test attempt changed during verification')
    require(reader(prefix + '/git/ref/heads/main')['object']['sha'] == public_sha,
            'Public main moved during verification')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=('produce', 'require', 'probe'))
    p.add_argument('--output', type=Path, default=Path('source-handoff.json'))
    args = p.parse_args()
    root = Path('.')
    args.output.unlink(missing_ok=True)
    try:
        if args.mode == 'produce':
            require(os.environ['GITHUB_REPOSITORY'] == PUBLIC_REPOSITORY, 'Wrong producer repository')
            require(os.environ['GITHUB_EVENT_NAME'] == 'push' and os.environ['GITHUB_REF'] == 'refs/heads/main',
                    'Only public main pushes produce acceptance evidence')
            require(all(os.environ.get('RESULT_' + job.upper()) == 'success'
                        for job in ('build', 'replay', 'security')), 'Producer checks did not all pass')
            identity, _ = local_identity(root)
            commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
            require(commit == os.environ['GITHUB_SHA'], 'Producer checkout is not the tested commit')
            report = dict(schema=1, repository=PUBLIC_REPOSITORY, public_sha=commit,
                          run_id=int(os.environ['GITHUB_RUN_ID']),
                          run_attempt=int(os.environ['GITHUB_RUN_ATTEMPT']),
                          workflow_sha256=hashlib.sha256(Path(WORKFLOW).read_bytes()).hexdigest(), **identity)
        else:
            report = verify_public_source(root)
        args.output.write_text(json.dumps(report, indent=2) + '\n')
        reusable = True
    except (HandoffError, OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        reusable = False
        # Deliberately exclude transport output, raw logs, addresses and credentials.
        print('Public source handoff unavailable: ' + (str(error) if isinstance(error, HandoffError) else type(error).__name__))
        if args.mode != 'probe':
            raise SystemExit(1)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            out.write('reusable=' + str(reusable).lower() + '\n')


if __name__ == '__main__':
    main()
