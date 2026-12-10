"""Explicit operator admission and the same real atomic deletion refusals."""
from pathlib import Path
from types import SimpleNamespace
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import cleanup_hia_merged_branches as original
from tools import cleanup_hia_merged_branches_operator as operator
from tests import test_hia_merged_branch_cleanup as retained_tests


class OperatorAdmissionTests(unittest.TestCase):
    def test_explicit_operator_identity_and_no_actions_or_token_emulation(self):
        args = SimpleNamespace(reviewed_repository=original.REPOSITORY,
                               reviewed_main=original.REVIEWED_MAIN, normal_git_auth=True)
        with patch.dict(os.environ, {}, clear=True):
            operator.authorize_operator(args)
            for field, value in (('reviewed_repository', 'other/repo'),
                                 ('reviewed_main', 'cd' * 20), ('normal_git_auth', False)):
                changed = SimpleNamespace(**vars(args))
                setattr(changed, field, value)
                with self.subTest(field=field), self.assertRaises(ValueError):
                    operator.authorize_operator(changed)
        for env in ({'GITHUB_ACTIONS': 'true'}, {'HIA_CLEANUP_TOKEN': 'test-value'}):
            with patch.dict(os.environ, env, clear=True), self.assertRaises(ValueError):
                operator.authorize_operator(args)

    def test_batched_refs_preserve_all_eight_exact_identities_and_refuse_missing_duplicate(self):
        refs = retained_tests.preflight()['refs']
        rows = [{'ref': 'refs/heads/' + name, 'object': {'type': 'commit', 'sha': sha}}
                for name, sha in refs.items()]
        rows.append({'ref': 'refs/heads/unrelated', 'object': {'type': 'commit', 'sha': 'ef' * 20}})
        self.assertEqual(operator.checked_matching_refs(rows), refs)
        for changed in (rows[1:], rows + [rows[0]],
                        [dict(rows[0], ref='refs/tags/main'), *rows[1:]]):
            with self.assertRaises(ValueError):
                operator.checked_matching_refs(changed)

    def test_anonymous_reads_refuse_a_private_or_different_repository(self):
        value = {'id': original.REPOSITORY_ID, 'full_name': original.REPOSITORY,
                 'default_branch': original.MAIN, 'archived': False,
                 'disabled': False, 'private': False}
        operator.checked_public_repository(value)
        for changed in (dict(value, private=True), dict(value, id=9), dict(value, archived=True)):
            with self.assertRaises(ValueError):
                operator.checked_public_repository(changed)

    def test_actual_constructor_binds_both_program_git_blobs_without_a_token(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root = Path(directory)
            source, output = root / 'source', root / 'output'
            source.mkdir(); output.mkdir()
            env = {**os.environ, 'PATH': '/usr/bin:/bin', 'GIT_CONFIG_GLOBAL': '/dev/null',
                   'GIT_CONFIG_NOSYSTEM': '1'}
            def git(*args):
                result = subprocess.run(['/usr/bin/git', '-C', str(source), *args], env=env,
                                        capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr.decode())
                return result.stdout.decode().strip()
            git('init', '--quiet')
            git('config', 'user.name', 'Operator local control')
            git('config', 'user.email', 'operator-control@example.invalid')
            for name in (original.SELF, operator.SELF):
                target = source / name;target.parent.mkdir(exist_ok=True)
                target.write_bytes((operator.ROOT / name).read_bytes())
            git('add', '.')
            git('commit', '--quiet', '-m', 'actual operator source fixture')
            head = git('rev-parse', 'HEAD')
            audit = operator.OperatorAudit(source, output, head, True)
            self.assertIsNone(audit.token)
            self.assertEqual(audit.report['program']['path'], operator.SELF)
            self.assertEqual(audit.report['retained_observer']['sha256'], operator.ORIGINAL_PIN[1])
            self.assertTrue(audit.report['apply_requested'])
            self.assertFalse(audit.report['github_actions_emulated'])
            self.assertFalse(audit.report['api_token_used'])


class OperatorActualGitTests(unittest.TestCase):
    def setUp(self):
        self.git = retained_tests.RealAtomicGitTests('test_real_dry_run_then_one_atomic_delete_preserves_main_and_finalization')
        self.git.setUp()
        self.addCleanup(self.git.doCleanups)
        self.head = self.git.call(self.git.client, 'rev-parse', 'HEAD').stdout.decode().strip()
        output = self.git.root / 'operator-evidence';output.mkdir()
        self.audit = operator.OperatorAudit.__new__(operator.OperatorAudit)
        self.audit.source, self.audit.output = self.git.client, output
        self.audit.report = {'mutation_attempts': 0, 'git_commands': [],
            'expected_source_head': self.head, 'public_api_quota': {'remaining': 60},
            'preflight': {'refs': {original.FINALIZATION: self.head}, 'open_pr_count': 296},
            'immediate_preflight': {'refs': {original.FINALIZATION: self.head}, 'open_pr_count': 296}}

    def push(self, *, dry_run):
        with patch.object(original, 'ORIGIN', str(self.git.remote)), \
             patch.object(original, 'CANDIDATES', self.git.expected):
            return self.audit.push(dry_run=dry_run)

    def test_actual_operator_push_retains_explicit_atomic_leases_and_disables_client_hooks(self):
        hook = self.git.client / '.git/hooks/pre-push'
        hook.write_text('#!/bin/sh\nexit 99\n');hook.chmod(0o700)
        before = self.git.refs()
        dry = self.push(dry_run=True)
        self.assertEqual(dry['returncode'], 0)
        self.assertEqual(self.git.refs(), before)
        result = self.push(dry_run=False)
        self.assertTrue(result['terminal'])
        self.assertFalse(result['uncertain'])
        self.assertEqual(result['returncode'], 0)
        self.assertIn('core.hooksPath=/dev/null', result['argv'])
        self.assertEqual(self.git.refs(), {name: before[name] for name in
                                        (original.MAIN, original.FINALIZATION)})
        self.assertEqual(self.audit.report['mutation_attempts'], 1)
        with self.assertRaises(ValueError):
            self.push(dry_run=False)

    def test_insufficient_public_api_quota_or_changed_source_head_refuses_before_push(self):
        before = self.git.refs()
        self.audit.report['public_api_quota']['remaining'] = 24
        with self.assertRaises(ValueError):
            self.push(dry_run=False)
        self.audit.report['public_api_quota']['remaining'] = 60
        self.audit.report['immediate_preflight']['refs'][original.FINALIZATION] = 'ef' * 20
        with self.assertRaises(ValueError):
            self.push(dry_run=False)
        self.assertEqual(self.audit.report['mutation_attempts'], 0)
        self.assertEqual(self.audit.report['git_commands'], [])
        self.assertEqual(self.git.refs(), before)


if __name__ == '__main__':
    unittest.main()
