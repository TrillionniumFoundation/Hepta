"""Refusal tests and actual atomic Git deletion tests in temporary local repos."""
from copy import deepcopy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import cleanup_hia_merged_branches as cleanup


def preflight():
    return {'refs': {cleanup.MAIN: cleanup.REVIEWED_MAIN,
                     cleanup.FINALIZATION: 'ab' * 20, **cleanup.CANDIDATES},
            'ancestry': {name: {'base_sha': sha, 'merge_base_sha': sha,
                                'main_sha': cleanup.REVIEWED_MAIN, 'ahead_by': 1,
                                'behind_by': 0, 'status': 'ahead'}
                         for name, sha in cleanup.CANDIDATES.items()},
            'open_pr_pages_complete': True, 'blocked_open_prs': [],
            'targeted_open_prs': {name: [] for name in cleanup.CANDIDATES}}


class MergedBranchRefusalTests(unittest.TestCase):
    def test_exact_six_preflight_and_all_explicit_lease_arguments(self):
        cleanup.validate_preflight(preflight())
        args = cleanup.atomic_delete_arguments(cleanup.ORIGIN, cleanup.CANDIDATES)
        self.assertIn('--atomic', args)
        self.assertNotIn('--force', args)
        self.assertNotIn('--mirror', args)
        self.assertNotIn('--all', args)
        self.assertEqual(len([a for a in args if a.startswith('--force-with-lease=')]), 6)
        self.assertEqual(len([a for a in args if a.startswith(':refs/heads/')]), 6)
        for name, sha in cleanup.CANDIDATES.items():
            self.assertIn('--force-with-lease=refs/heads/' + name + ':' + sha, args)
            self.assertIn(':refs/heads/' + name, args)
        for name in (cleanup.MAIN, cleanup.FINALIZATION):
            self.assertNotIn(':refs/heads/' + name, args)

    def test_exact_head_main_inventory_or_ancestry_drift_refuse(self):
        for field in ('candidate', 'main', 'inventory', 'ancestry', 'incomplete'):
            changed = preflight()
            name = next(iter(cleanup.CANDIDATES))
            if field == 'candidate':
                changed['refs'][name] = 'cd' * 20
            elif field == 'main':
                changed['refs'][cleanup.MAIN] = 'cd' * 20
            elif field == 'inventory':
                changed['refs']['unreviewed-branch'] = 'cd' * 20
            elif field == 'ancestry':
                changed['ancestry'][name]['merge_base_sha'] = 'cd' * 20
            else:
                changed['open_pr_pages_complete'] = False
            with self.subTest(field=field), self.assertRaises(ValueError):
                cleanup.validate_preflight(changed)

    def test_open_pr_blocks_from_complete_or_immediate_head_query(self):
        name = next(iter(cleanup.CANDIDATES))
        for field in ('blocked_open_prs', 'targeted_open_prs'):
            changed = preflight()
            if field == 'blocked_open_prs':
                changed[field] = [{'number': 9, 'branch': name}]
            else:
                changed[field][name] = [{'number': 9}]
            with self.subTest(field=field), self.assertRaises(ValueError):
                cleanup.validate_preflight(changed)

    def test_same_named_fork_pr_is_distinguished_by_actual_repository_id(self):
        name = next(iter(cleanup.CANDIDATES))
        row = {'number': 9, 'state': 'open', 'head': {'ref': name, 'repo': {'id': 99}}}
        self.assertEqual(cleanup.matching_open_prs([row]), [])
        row['head']['repo']['id'] = cleanup.REPOSITORY_ID
        self.assertEqual(cleanup.matching_open_prs([row])[0]['branch'], name)
        row['head']['repo'] = None
        with self.assertRaises(ValueError):
            cleanup.matching_open_prs([row])

    def test_unmerged_or_wrong_comparison_identity_refuses(self):
        sha = next(iter(cleanup.CANDIDATES.values()))
        original = {'base_commit': {'sha': sha}, 'merge_base_commit': {'sha': sha},
                    'url': cleanup.API_ROOT + cleanup.API_PREFIX + '/compare/' + sha + '...' + cleanup.REVIEWED_MAIN,
                    'ahead_by': 3, 'behind_by': 0, 'status': 'ahead'}
        cleanup.checked_ancestry(original, sha, cleanup.REVIEWED_MAIN)
        for key in ('base_commit', 'merge_base_commit', 'behind_by', 'status', 'url'):
            changed = deepcopy(original)
            changed[key] = {'sha': 'cd' * 20} if key.endswith('_commit') else (
                1 if key == 'behind_by' else 'diverged' if key == 'status' else 'https://example.invalid/compare')
            with self.subTest(key=key), self.assertRaises(ValueError):
                cleanup.checked_ancestry(changed, sha, cleanup.REVIEWED_MAIN)

    def test_command_builder_rejects_any_extra_or_protected_ref(self):
        for name in (cleanup.MAIN, cleanup.FINALIZATION, 'unreviewed-branch'):
            changed = dict(cleanup.CANDIDATES, **{name: 'cd' * 20})
            with self.subTest(name=name), self.assertRaises(ValueError):
                cleanup.atomic_delete_arguments(cleanup.ORIGIN, changed)
        changed = dict(cleanup.CANDIDATES)
        changed[next(iter(changed))] = ''
        with self.assertRaises(ValueError):
            cleanup.atomic_delete_arguments(cleanup.ORIGIN, changed)

    def test_porcelain_cannot_claim_partial_or_additional_updates(self):
        correct = b''.join(('-\t:refs/heads/' + name + '\t[deleted]\n').encode()
                           for name in sorted(cleanup.CANDIDATES))
        cleanup.validate_push_output(correct)
        for wrong in (correct.split(b'\n', 1)[1], correct + b'-\t:refs/heads/main\t[deleted]\n',
                      correct.replace(b'-\t', b'!\t', 1)):
            with self.assertRaises(ValueError):
                cleanup.validate_push_output(wrong)

    def test_arbitrary_wait_exception_finishes_a_real_blocking_child_and_stays_uncertain(self):
        argv = [sys.executable, '-I', '-B', '-c', 'import time; time.sleep(60)']
        child = subprocess.Popen(argv, start_new_session=True)
        original_wait = child.wait
        first = True
        def interrupted_wait(*args, **kwargs):
            nonlocal first
            if first:
                first = False
                raise RuntimeError('injected wait failure on an actual live child')
            return original_wait(*args, **kwargs)
        row = {'argv': argv, 'uncertain': False}
        try:
            with patch.object(child, 'wait', side_effect=interrupted_wait):
                cleanup.wait_owned_group(child, row)
            self.assertTrue(row['uncertain'])
            self.assertTrue(row['terminal'])
            self.assertTrue(row['process_group_terminal'])
            self.assertIsNotNone(child.returncode)
            with self.assertRaises(ProcessLookupError):
                os.killpg(child.pid, 0)
        finally:
            if child.poll() is None:
                child.kill()
                original_wait(timeout=3)

    def test_one_post_read_error_does_not_drop_other_independent_observations(self):
        audit = cleanup.Audit.__new__(cleanup.Audit)
        audit.report = {}
        calls = []
        def api(path, *, missing=False):
            calls.append(path)
            if path.endswith('/git/ref/heads/main'):
                raise ValueError('injected unavailable main read')
            if '/git/ref/heads/' in path:
                name = cleanup.urllib.parse.unquote(path.split('/git/ref/heads/', 1)[1])
                if name in cleanup.CANDIDATES:
                    return None
                return {'ref': 'refs/heads/' + name, 'object': {'type': 'commit', 'sha': 'ab' * 20}}
            raise AssertionError(path)
        audit.api = api
        audit.remote_refs = lambda: {cleanup.MAIN: cleanup.REVIEWED_MAIN, cleanup.FINALIZATION: 'ab' * 20}
        audit.open_prs = lambda: {'open_pr_pages_complete': True, 'blocked_open_prs': [],
                                 'targeted_open_prs': {name: [] for name in cleanup.CANDIDATES}}
        audit.save = lambda: None
        audit.observe_after_attempt()
        self.assertEqual(len(calls), 9)
        self.assertTrue(all(audit.report['post_refs'][name] is None for name in cleanup.CANDIDATES))
        self.assertEqual(audit.report['post_transport_refs'][cleanup.MAIN], cleanup.REVIEWED_MAIN)
        self.assertIn('ref:main', audit.report['post_observation_errors'])
        self.assertIn('final-main', audit.report['post_observation_errors'])
        self.assertTrue(audit.report['post_open_prs']['open_pr_pages_complete'])


class RealAtomicGitTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.client, self.remote = self.root / 'client', self.root / 'remote.git'
        self.env = cleanup.git_environment()
        self.env.update(GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1')
        self.call(self.root, 'init', '--quiet', '--bare', str(self.remote))
        self.call(self.root, 'init', '--quiet', '--initial-branch=main', str(self.client))
        self.call(self.client, 'config', 'user.name', 'Local atomic gate')
        self.call(self.client, 'config', 'user.email', 'local-atomic-gate@example.invalid')
        self.expected = {}
        for index, name in enumerate(sorted(cleanup.CANDIDATES)):
            self.call(self.client, 'commit', '--quiet', '--allow-empty', '-m', 'Local ancestor ' + str(index))
            head = self.call(self.client, 'rev-parse', 'HEAD').stdout.decode().strip()
            self.call(self.client, 'branch', name, head)
            self.expected[name] = head
        self.call(self.client, 'commit', '--quiet', '--allow-empty', '-m', 'Local final main')
        self.call(self.client, 'branch', cleanup.FINALIZATION, 'HEAD')
        self.call(self.client, 'remote', 'add', 'origin', str(self.remote))
        self.call(self.client, 'push', '--quiet', 'origin', cleanup.MAIN, cleanup.FINALIZATION,
                  *sorted(cleanup.CANDIDATES))

    def call(self, cwd, *args, check=True):
        result = subprocess.run(['/usr/bin/git', '-C', str(cwd), *args], env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        if check:
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        return result

    def refs(self):
        raw = self.call(self.client, 'ls-remote', '--heads', 'origin').stdout
        return cleanup.parse_remote_refs(raw)

    def push(self, *, dry_run=False):
        return self.call(self.client, *cleanup.atomic_delete_arguments('origin', self.expected,
                                                                      dry_run=dry_run), check=False)

    def test_real_dry_run_then_one_atomic_delete_preserves_main_and_finalization(self):
        before = self.refs()
        dry = self.push(dry_run=True)
        self.assertEqual(dry.returncode, 0, dry.stderr.decode())
        cleanup.validate_push_output(dry.stdout)
        self.assertEqual(self.refs(), before)
        applied = self.push()
        self.assertEqual(applied.returncode, 0, applied.stderr.decode())
        cleanup.validate_push_output(applied.stdout)
        self.assertEqual(self.refs(), {name: before[name] for name in (cleanup.MAIN, cleanup.FINALIZATION)})

    def test_one_raced_head_rejects_all_six_explicit_leases_atomically(self):
        name = next(iter(self.expected))
        newer = self.call(self.client, 'rev-parse', 'HEAD').stdout.decode().strip()
        self.call(self.remote, 'update-ref', 'refs/heads/' + name, newer)
        before = self.refs()
        failed = self.push()
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(self.refs(), before)

    def test_one_server_side_rejection_preserves_every_ref(self):
        name = sorted(self.expected)[2]
        hook = self.remote / 'hooks/update'
        hook.write_text('#!/bin/sh\nif [ "$1" = "refs/heads/' + name + '" ]; then\n'
                        '  echo "local test rejects this deletion" >&2\n  exit 1\nfi\nexit 0\n')
        hook.chmod(0o700)
        before = self.refs()
        failed = self.push()
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(self.refs(), before)

    def test_server_without_atomic_capability_refuses_without_fallback(self):
        self.call(self.remote, 'config', 'receive.advertiseAtomic', 'false')
        before = self.refs()
        failed = self.push()
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn(b'atomic', failed.stderr.lower())
        self.assertEqual(self.refs(), before)


if __name__ == '__main__':
    unittest.main()
