"""Audit or atomically delete only the six already-main-merged HIA branches.

The repository ID, six exact heads and reviewed main are fixed below. Default
mode is read-only. --apply is accepted only in the reviewed repository's push
or manual Actions job, using that job's explicit token and checkout credential.
No token is discovered from a user credential store. No main/finalization ref,
tag, other branch, file or protection policy is included in the push.

Git's six explicit expected-value leases and --atomic protect the ref updates.
PR state and main reachability cannot share that Git transaction: both are read
again immediately before deletion and after it, and this limitation is retained
in the report. A failed/unknown push is observed once, never retried or split.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

REPOSITORY = 'TrillionniumFoundation/Hepta'
REPOSITORY_ID = 1432132756
ORIGIN = 'https://github.com/TrillionniumFoundation/Hepta.git'
MAIN = 'main'
FINALIZATION = 'hia-native-finalization-20261209'
REVIEWED_MAIN = 'cab4183f64d60ae2517fcd57e267d195678bca8a'
CANDIDATES = {
    'codex/hia-audit-convergence-20261207': '921858b7e283c4f100e1af73617698c403e43854',
    'codex/hia-audit-deadlines-20261206-cec2f540': '81404c62c8d113d6df3cfa97ae83703f9a9605ce',
    'codex/hia-installed-byte-custody-20261205-b314': 'ed2fa6a1749c7cae6a53412442ada1e6b7abffe5',
    'codex/hia-loaded-image-binding-20261201': '3135685c772982ec78d096d2e7db62862abba6bd',
    'codex/hia-proof-source-inventory-20261208-96e358': '831d0937a9b06278331dce487ec986bdadf064f9',
    'codex/hia-qualification-binding-20261201': '3a2d243d4ec2bfebc106f85e457d4416d3afc864',
}
SELF = 'tools/cleanup_hia_merged_branches.py'
API_ROOT = 'https://api.github.com'
API_PREFIX = '/repos/' + REPOSITORY
API_VERSION = '2026-03-10'
MAXIMUM_API_BYTES = 16777216


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def unique(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate API JSON field')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite API JSON')))


def atomic_report(path, value):
    pending = path.with_name(path.name + '.pending')
    try:
        with pending.open('xb') as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(encoded(value))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, path)
    finally:
        if pending.exists():
            pending.unlink()


def git_environment():
    env = {key: value for key, value in os.environ.items()
           if key != 'HIA_CLEANUP_TOKEN' and not key.startswith(('GIT_TRACE', 'GIT_CURL_VERBOSE'))}
    env.update(GIT_TERMINAL_PROMPT='0', GIT_NO_REPLACE_OBJECTS='1', LC_ALL='C')
    return env


def git_read(source, *args):
    result = subprocess.run(['/usr/bin/git', '-C', str(source), *args], env=git_environment(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    require(result.returncode == 0, 'read-only Git observation failed')
    return result.stdout


def source_identity(source):
    head, tree = git_read(source, 'rev-parse', 'HEAD', 'HEAD^{tree}').decode().splitlines()
    return {'head': head, 'tree': tree,
            'tracked_status': git_read(source, 'status', '--porcelain=v1', '--untracked-files=no').decode()}


def checked_repository(value):
    require(type(value) is dict and value.get('id') == REPOSITORY_ID
            and value.get('full_name') == REPOSITORY and value.get('default_branch') == MAIN
            and value.get('archived') is False and value.get('disabled') is False,
            'fixed repository identity/default branch differs')


def checked_ref(name, value):
    require(type(value) is dict and value.get('ref') == 'refs/heads/' + name
            and type(value.get('object')) is dict and value['object'].get('type') == 'commit'
            and type(value['object'].get('sha')) is str
            and re.fullmatch('[0-9a-f]{40}', value['object']['sha']), 'exact branch ref response differs')
    return value['object']['sha']


def checked_ancestry(value, branch_sha, main_sha):
    require(type(value) is dict and value.get('base_commit', {}).get('sha') == branch_sha
            and value.get('merge_base_commit', {}).get('sha') == branch_sha
            and value.get('url') == API_ROOT + API_PREFIX + '/compare/' + branch_sha + '...' + main_sha
            and type(value.get('ahead_by')) is int and value['ahead_by'] >= 0
            and type(value.get('behind_by')) is int and value['behind_by'] == 0
            and value.get('status') in ('ahead', 'identical'), 'candidate is not a proven main ancestor')
    return {'base_sha': branch_sha, 'main_sha': main_sha, 'merge_base_sha': branch_sha,
            'ahead_by': value['ahead_by'], 'behind_by': value['behind_by'], 'status': value['status']}


def matching_open_prs(rows):
    require(type(rows) is list, 'complete open-PR page must be a list')
    blocked = []
    for row in rows:
        require(type(row) is dict and row.get('state') == 'open' and type(row.get('number')) is int
                and type(row.get('head')) is dict and type(row['head'].get('ref')) is str,
                'open-PR response field domain differs')
        if row['head']['ref'] not in CANDIDATES:
            continue
        repository = row['head'].get('repo')
        require(type(repository) is dict and type(repository.get('id')) is int,
                'candidate-named PR has an unknown source repository')
        if repository['id'] == REPOSITORY_ID:
            blocked.append({'number': row['number'], 'branch': row['head']['ref'],
                            'head_repository_id': repository['id']})
    return blocked


def validate_preflight(snapshot):
    require(set(snapshot['refs']) == {MAIN, FINALIZATION, *CANDIDATES}
            and snapshot['refs'][MAIN] == REVIEWED_MAIN, 'reviewed main or complete ref inventory drifted')
    require(all(snapshot['refs'][name] == sha for name, sha in CANDIDATES.items()),
            'one or more exact candidate heads drifted')
    require(snapshot['open_pr_pages_complete'] is True and snapshot['blocked_open_prs'] == []
            and set(snapshot['targeted_open_prs']) == set(CANDIDATES)
            and all(rows == [] for rows in snapshot['targeted_open_prs'].values()),
            'candidate has an open PR or the PR observation is incomplete')
    require(set(snapshot['ancestry']) == set(CANDIDATES), 'complete six-ancestor domain differs')
    for name, sha in CANDIDATES.items():
        row = snapshot['ancestry'][name]
        require(row['base_sha'] == row['merge_base_sha'] == sha and row['main_sha'] == REVIEWED_MAIN
                and row['behind_by'] == 0 and row['status'] in ('ahead', 'identical'),
                'candidate ancestry does not bind the reviewed main')


def atomic_delete_arguments(remote, expected, *, dry_run=False):
    """Build one explicit transaction; local tests use their own six commit IDs."""
    require(set(expected) == set(CANDIDATES) and not {MAIN, FINALIZATION}.intersection(expected),
            'only the six fixed candidate branch names may be deleted')
    require(all(type(sha) is str and re.fullmatch('[0-9a-f]{40}', sha) for sha in expected.values()),
            'every deletion requires one exact expected commit')
    args = ['push', '--atomic', '--porcelain', '--no-follow-tags', '--recurse-submodules=no']
    if dry_run:
        args.append('--dry-run')
    args.extend('--force-with-lease=refs/heads/' + name + ':' + expected[name] for name in sorted(expected))
    args.append(remote)
    args.extend(':refs/heads/' + name for name in sorted(expected))
    return args


def validate_push_output(raw):
    rows = {}
    for line in raw.decode('utf-8').splitlines():
        fields = line.split('\t')
        if len(fields) == 3 and len(fields[0]) == 1:
            require(fields[0] == '-' and fields[1].startswith(':refs/heads/'),
                    'push reported another kind of ref update')
            name = fields[1][len(':refs/heads/'):]
            require(name in CANDIDATES and name not in rows, 'push reported an unexpected/duplicate ref')
            rows[name] = fields[2]
    require(set(rows) == set(CANDIDATES), 'push did not report exactly six deletions')


def parse_remote_refs(raw):
    result = {}
    for line in raw.decode('ascii').splitlines():
        sha, ref = line.split('\t')
        require(ref.startswith('refs/heads/') and re.fullmatch('[0-9a-f]{40}', sha),
                'remote Git ref response differs')
        name = ref[len('refs/heads/'):]
        require(name in {MAIN, FINALIZATION, *CANDIDATES} and name not in result,
                'remote Git ref domain/uniqueness differs')
        result[name] = sha
    return result


def wait_owned_group(child, row, seconds=120):
    """Keep arbitrary wait failures uncertain and finish the launched group."""
    row['pid'] = child.pid
    deadline = time.monotonic() + seconds
    group_terminal = False
    def absent():
        try:
            os.killpg(child.pid, 0)
        except ProcessLookupError:
            return True
        return False
    try:
        child.wait(timeout=max(0, deadline - time.monotonic()))
        while not absent() and time.monotonic() < deadline:
            time.sleep(0.01)
        if not absent():
            raise subprocess.TimeoutExpired(row['argv'], seconds)
        group_terminal = True
    except BaseException as error:
        row.update(uncertain=True, wait_error=traceback.format_exc(),
                   timeout=isinstance(error, subprocess.TimeoutExpired))
    finally:
        if not group_terminal:
            try:
                for sig, budget in ((signal.SIGTERM, 2), (signal.SIGKILL, 1)):
                    deadline = time.monotonic() + budget
                    try:
                        os.killpg(child.pid, sig)
                    except ProcessLookupError:
                        pass
                    try:
                        child.wait(timeout=max(0, deadline - time.monotonic()))
                    except subprocess.TimeoutExpired:
                        pass
                    while not absent() and time.monotonic() < deadline:
                        time.sleep(0.01)
                    if child.returncode is not None and absent():
                        group_terminal = True
                        break
            except BaseException:
                row.update(uncertain=True, cleanup_error=traceback.format_exc())
        row.update(returncode=child.returncode, process_group_terminal=group_terminal,
                   terminal=child.returncode is not None and group_terminal)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        raise ValueError('GitHub API redirect refused')


class Audit:
    def __init__(self, source, output, expected_head, apply):
        self.source, self.output = source, output
        self.token = os.environ.get('HIA_CLEANUP_TOKEN')
        require(not apply or bool(self.token), 'reviewed Actions job token is required for application')
        self.opener = urllib.request.build_opener(NoRedirect())
        self.report = {'schema': 'hepta.hia.six-merged-branch-cleanup.v1', 'passed': False,
            'status': 'starting', 'repository': REPOSITORY, 'repository_id': REPOSITORY_ID,
            'reviewed_main': REVIEWED_MAIN, 'candidates': CANDIDATES,
            'protected_refspecs_excluded': [MAIN, FINALIZATION], 'apply_requested': apply,
            'expected_source_head': expected_head, 'source_before': source_identity(source),
            'source_after': None, 'api': [], 'git_commands': [], 'mutation_attempts': 0,
            'reference_updates_use_atomic_explicit_leases': True,
            'pr_and_main_state_locked_in_git_transaction': False,
            'started_utc': datetime.now(timezone.utc).isoformat()}
        require(self.report['source_before']['head'] == expected_head
                and not self.report['source_before']['tracked_status'], 'exact clean source checkout required')
        raw = (source / SELF).read_bytes()
        require(raw == git_read(source, 'show', expected_head + ':' + SELF), 'executing source differs from its Git blob')
        self.report['program'] = {'path': SELF, **digest(raw),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
        self.save()

    def save(self):
        atomic_report(self.output / 'report.json', self.report)

    def api(self, path, *, missing=False):
        require(path == API_PREFIX or path.startswith(API_PREFIX + '/'), 'API escaped the fixed repository')
        headers = {'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': API_VERSION,
                   'User-Agent': 'Hepta-six-merged-branch-cleanup', 'Cache-Control': 'no-cache'}
        if self.token:
            headers['Authorization'] = 'Bearer ' + self.token
        request = urllib.request.Request(API_ROOT + path, headers=headers, method='GET')
        row = {'method': 'GET', 'path': path, 'started_utc': datetime.now(timezone.utc).isoformat()}
        self.report['api'].append(row)
        try:
            try:
                response = self.opener.open(request, timeout=30)
            except urllib.error.HTTPError as error:
                if not (missing and error.code == 404):
                    raise ValueError('GitHub API read failed with HTTP ' + str(error.code)) from None
                row.update(status=404, absent=True)
                return None
            with response:
                require(response.status == 200, 'unexpected GitHub API status')
                raw = response.read(MAXIMUM_API_BYTES + 1)
                require(len(raw) <= MAXIMUM_API_BYTES, 'complete API response exceeded its bound')
                value = unique(raw)
                name = 'api-' + str(len(self.report['api'])).zfill(4) + '.json'
                with (self.output / name).open('xb') as stream:
                    os.fchmod(stream.fileno(), 0o600)
                    stream.write(raw)
                row.update(status=200, response={'file': name, **digest(raw)},
                           request_id=response.headers.get('X-GitHub-Request-Id'),
                           server_date=response.headers.get('Date'))
                return value
        finally:
            self.save()

    def refs(self, *, missing_candidates=False):
        result = {}
        for name in (MAIN, FINALIZATION, *sorted(CANDIDATES)):
            value = self.api(API_PREFIX + '/git/ref/heads/' + urllib.parse.quote(name, safe=''),
                             missing=missing_candidates and name in CANDIDATES)
            result[name] = None if value is None else checked_ref(name, value)
        return result

    def open_prs(self):
        blocked, seen = [], set()
        for page in range(1, 101):
            rows = self.api(API_PREFIX + '/pulls?' + urllib.parse.urlencode({
                'state': 'open', 'sort': 'created', 'direction': 'asc', 'per_page': 100, 'page': page}))
            blocked.extend(matching_open_prs(rows))
            for row in rows:
                require(row['number'] not in seen, 'open-PR pagination changed or repeated an entry')
                seen.add(row['number'])
            if len(rows) < 100:
                break
        else:
            raise ValueError('open-PR pagination did not finish')
        targeted = {}
        for name in sorted(CANDIDATES):
            rows = self.api(API_PREFIX + '/pulls?' + urllib.parse.urlencode({
                'state': 'open', 'head': REPOSITORY.split('/')[0] + ':' + name, 'per_page': 1}))
            require(type(rows) is list, 'targeted open-PR response differs')
            targeted[name] = rows
        return {'open_pr_pages_complete': True, 'open_pr_count': len(seen),
                'blocked_open_prs': blocked, 'targeted_open_prs': targeted}

    def ancestry(self, main_sha):
        result = {}
        for name, sha in CANDIDATES.items():
            value = self.api(API_PREFIX + '/compare/' + sha + '...' + main_sha + '?per_page=1')
            result[name] = checked_ancestry(value, sha, main_sha)
        return result

    def snapshot(self):
        refs = self.refs()
        result = {'refs': refs, 'ancestry': self.ancestry(refs[MAIN]), **self.open_prs(),
                  'observed_utc': datetime.now(timezone.utc).isoformat()}
        validate_preflight(result)
        return result

    def remote_refs(self):
        arguments = ['ls-remote', '--heads', ORIGIN]
        arguments.extend('refs/heads/' + name for name in (MAIN, FINALIZATION, *sorted(CANDIDATES)))
        return parse_remote_refs(git_read(self.source, *arguments))

    def push(self, *, dry_run):
        if not dry_run:
            require(self.report['mutation_attempts'] == 0, 'no mutating retry or split push is permitted')
            self.report['mutation_attempts'] = 1
        label = 'dry-run' if dry_run else 'atomic-delete'
        args = atomic_delete_arguments(ORIGIN, CANDIDATES, dry_run=dry_run)
        row = {'argv': ['/usr/bin/git', '-C', str(self.source), *args],
               'dry_run': dry_run, 'started_utc': datetime.now(timezone.utc).isoformat(),
               'terminal': False, 'uncertain': False}
        self.report['git_commands'].append(row)
        self.report['status'] = label
        self.save()
        with (self.output / (label + '.stdout')).open('xb') as out, \
             (self.output / (label + '.stderr')).open('xb') as err:
            child = subprocess.Popen(row['argv'], env=git_environment(), stdout=out, stderr=err,
                                     start_new_session=True)
            wait_owned_group(child, row)
        if row['terminal']:
            for stream in ('stdout', 'stderr'):
                row[stream] = digest((self.output / (label + '.' + stream)).read_bytes())
        self.save()
        return row

    def observe_after_attempt(self):
        """Read each independent post-state even if another observation fails."""
        errors = self.report['post_observation_errors'] = {}
        refs = self.report['post_refs'] = {}
        def observe(label, operation):
            try:
                return operation()
            except BaseException:
                errors[label] = traceback.format_exc()
                return {'observation_failed': label}
        for name in (MAIN, FINALIZATION, *sorted(CANDIDATES)):
            def read_ref(name=name):
                row = self.api(API_PREFIX + '/git/ref/heads/' + urllib.parse.quote(name, safe=''),
                               missing=name in CANDIDATES)
                return None if row is None else checked_ref(name, row)
            refs[name] = observe('ref:' + name, read_ref)
        self.report['post_transport_refs'] = observe('transport-refs', self.remote_refs)
        self.report['post_open_prs'] = observe('open-prs', self.open_prs)
        ancestry = self.report['post_ancestry'] = {}
        if type(refs.get(MAIN)) is str:
            for name, sha in CANDIDATES.items():
                def compare(sha=sha):
                    value = self.api(API_PREFIX + '/compare/' + sha + '...' + refs[MAIN] + '?per_page=1')
                    return checked_ancestry(value, sha, refs[MAIN])
                ancestry[name] = observe('ancestry:' + name, compare)
        else:
            errors['ancestry'] = 'The post-attempt main ref could not be authenticated.'
        self.report['post_final_main'] = observe('final-main', lambda: checked_ref(
            MAIN, self.api(API_PREFIX + '/git/ref/heads/main')))
        self.save()


def require_transport_matches(actual, snapshot):
    require(set(actual) == {MAIN, FINALIZATION, *CANDIDATES}, 'remote Git ref inventory differs before deletion')
    require(all(actual[name] == snapshot['refs'][name] for name in (MAIN, *CANDIDATES)),
            'remote Git candidate/main refs drifted after API observation')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
            'run the observer with Python -I -B and assertions enabled')
    source, output = args.source, args.output
    require(source.is_absolute() and output.is_absolute() and '..' not in source.parts + output.parts,
            'canonical absolute source/output paths required')
    require(source == Path(__file__).resolve().parents[1]
            and re.fullmatch('[0-9a-f]{40}', args.expected_head), 'exact executing source/head required')
    require(not output.exists() and not output.is_symlink() and not output.is_relative_to(source),
            'new evidence output outside the source is required')
    for parent in (source, *source.parents, *output.parents):
        require(stat.S_ISDIR(parent.lstat().st_mode), 'redirected source/output ancestor')
    if args.apply:
        require(os.environ.get('GITHUB_ACTIONS') == 'true'
                and os.environ.get('GITHUB_REPOSITORY') == REPOSITORY
                and os.environ.get('GITHUB_REF') == 'refs/heads/' + FINALIZATION
                and os.environ.get('GITHUB_SHA') == args.expected_head
                and os.environ.get('GITHUB_EVENT_NAME') in ('push', 'workflow_dispatch'),
                'application is restricted to the reviewed finalization Actions job')
    urls = git_read(source, 'remote', 'get-url', '--push', '--all', 'origin').decode().splitlines()
    require(len(urls) == 1 and urls[0] in (ORIGIN, ORIGIN[:-4]), 'fixed single GitHub push destination required')
    output.mkdir(mode=0o700)
    audit = Audit(source, output, args.expected_head, args.apply)
    try:
        checked_repository(audit.api(API_PREFIX))
        audit.report['main_branch_metadata'] = audit.api(API_PREFIX + '/branches/main')
        audit.report['preflight'] = audit.snapshot()
        require_transport_matches(audit.remote_refs(), audit.report['preflight'])
        audit.save()
        if not args.apply:
            audit.report.update(passed=True, status='read-only-six-ref-preflight-passed')
            return
        dry = audit.push(dry_run=True)
        require(dry['terminal'] and not dry['uncertain'] and dry['returncode'] == 0,
                'atomic dry-run failed; no deletion attempted')
        validate_push_output((output / 'dry-run.stdout').read_bytes())
        audit.report['immediate_preflight'] = audit.snapshot()
        require_transport_matches(audit.remote_refs(), audit.report['immediate_preflight'])
        result, push_error = None, None
        try:
            result = audit.push(dry_run=False)
        except BaseException:
            push_error = audit.report['mutating_call_error'] = traceback.format_exc()
        finally:
            # This executes even if launch, waiting or receipt writing failed.
            # No replacement job or additional mutating command is launched.
            audit.observe_after_attempt()
        require(not audit.report['post_observation_errors'],
                'one or more post-attempt observations failed; inspect preserved independent results')
        after = audit.report['post_refs']
        final_main = audit.report['post_final_main']
        require(final_main == after[MAIN], 'main changed during terminal reachability observation')
        require(push_error is None and result is not None and result['terminal']
                and not result['uncertain'] and result['returncode'] == 0,
                'atomic deletion failed or is uncertain; inspect post-state, no retry was made')
        validate_push_output((output / 'atomic-delete.stdout').read_bytes())
        require(all(after[name] is None for name in CANDIDATES)
                and set(audit.report['post_transport_refs']) == {MAIN, FINALIZATION}
                and audit.report['post_transport_refs'][MAIN] == after[MAIN],
                'terminal API/Git state does not show exactly the six candidate refs absent')
        post_prs = audit.report['post_open_prs']
        require(post_prs['blocked_open_prs'] == []
                and all(rows == [] for rows in post_prs['targeted_open_prs'].values()),
                'an open-PR race was observed after deletion')
        audit.report.update(passed=True, status='six-verified-merged-branches-deleted',
                            deleted=CANDIDATES, all_six_still_reachable_from_current_main=True)
    except BaseException:
        audit.report['error'] = traceback.format_exc()
        raise
    finally:
        audit.report['source_after'] = source_identity(source)
        if audit.report['source_after'] != audit.report['source_before']:
            audit.report.update(passed=False, status='source-changed-during-cleanup')
        audit.save()
        print(json.dumps({key: audit.report[key] for key in
                          ('passed', 'status', 'mutation_attempts', 'repository', 'candidates')}, sort_keys=True), flush=True)
        require(audit.report['source_after'] == audit.report['source_before'],
                'selected source changed during cleanup')


if __name__ == '__main__':
    main()
