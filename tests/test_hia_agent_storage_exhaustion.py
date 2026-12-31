"""Storage failures retain their request identity and never request source repair.

SQLite exhaustion is generated in a bounded in-memory database. No test fills a
filesystem, changes a production store, or assumes a rejection erased effects.
"""
from contextlib import closing
import errno
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected


def sqlite_full():
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('PRAGMA page_size=512')
        db.execute('PRAGMA max_page_count=4')
        db.execute('CREATE TABLE bounded_probe (value BLOB)')
        try:
            db.execute('INSERT INTO bounded_probe VALUES (zeroblob(8192))')
        except sqlite3.OperationalError as exc:
            if exc.sqlite_errorcode != sqlite3.SQLITE_FULL:
                raise
            return exc
    raise AssertionError('bounded SQLite FULL condition was not reached')


class StorageExhaustionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-storage-diagnostic-')
        self.addCleanup(self.temporary.cleanup)
        self.service = HIAAgentService(Path(self.temporary.name) / 'state')
        self.addCleanup(self.service.close)

    def args(self, key='storage-probe', text='retained bytes'):
        return {'catalog_sha256': self.service.catalog_sha256,
                'artifact_profile': self.service.profiles['artifact'],
                'request_key': key, 'source': {'kind': 'utf8', 'text': text}}

    def assert_storage_error(self, response, message):
        Draft202012Validator(self.service.tools['hia_artifact']['outputSchema']).validate(response)
        self.assertEqual(response['status'], 'rejected')
        self.assertNotIn('result', response)
        self.assertEqual(response['error'], {
            'code': 'E_HIA_STORAGE_EXHAUSTED', 'phase': 'storage',
            'message': message, 'retry_action': 'observe_original',
            'details_artifact': None})

    def test_real_bounded_sqlite_full_has_structured_storage_diagnostic(self):
        error = sqlite_full()
        self.assert_storage_error(self.service._error('storage-diagnostic', error), str(error))

    def test_discovery_explains_storage_recovery_without_source_repair(self):
        raw, _metadata = self.service.store.get(self.service.resources['diagnostics'])
        guide = json.loads(raw)
        self.assertIn('storage', guide['phases'])
        message = guide['codes']['E_HIA_STORAGE_EXHAUSTED']
        self.assertIn('observe the original request', message)
        self.assertIn('operator storage recovery', message)
        self.assertIn('do not repair source or relaunch an unknown operation', message)

    def test_extended_sqlite_full_code_preserves_primary_error_class(self):
        error = sqlite_full()
        error.sqlite_errorcode = sqlite3.SQLITE_FULL | (7 << 8)
        self.assert_storage_error(self.service._error('storage-diagnostic', error), str(error))

    def test_os_space_and_quota_errors_use_errno_not_message(self):
        codes = (errno.ENOSPC,) + ((errno.EDQUOT,) if hasattr(errno, 'EDQUOT') else ())
        for code in codes:
            with self.subTest(errno=code):
                error = OSError(code, 'opaque localized storage message')
                self.assert_storage_error(self.service._error('storage-diagnostic', error), str(error))
        with patch('hepta.hia_agent_service.errno', SimpleNamespace(ENOSPC=errno.ENOSPC), create=True):
            error = OSError(errno.ENOSPC, 'quota constant unavailable')
            self.assert_storage_error(self.service._error('storage-diagnostic', error), str(error))
            response = self.service._error('ordinary-rejection', OSError(errno.EINVAL, 'other'))
            self.assertEqual(response['error']['code'], 'E_HIA_REJECTED')

    def test_matching_message_and_unrelated_errno_do_not_reclassify_input(self):
        class UnrelatedError(ValueError):
            @property
            def sqlite_errorcode(self):
                raise AssertionError('an unrelated exception property was inspected')
        errors = [ValueError('database or disk is full'),
                  sqlite3.OperationalError('database or disk is full'),
                  OSError(errno.EINVAL, 'database or disk is full'),
                  UnrelatedError('ordinary domain failure')]
        for code in (-243, True, '13'):
            error = sqlite3.OperationalError('database or disk is full')
            error.sqlite_errorcode = code
            errors.append(error)
        for error in errors:
            with self.subTest(error=type(error).__name__):
                response = self.service._error('ordinary-rejection', error)
                self.assertEqual(response['error']['code'], 'E_HIA_REJECTED')
                self.assertEqual(response['error']['phase'], 'admission')
                self.assertEqual(response['error']['retry_action'], 'correct_input')

    def test_explicit_domain_error_contract_is_preserved(self):
        error = AgentRejected('E_HIA_PROFILE', 'selected profile unavailable',
                              'profile', retry_action='choose_supported_profile')
        response = self.service._error('domain-rejection', error)
        self.assertEqual(response['error']['code'], 'E_HIA_PROFILE')
        self.assertEqual(response['error']['phase'], 'profile')
        self.assertEqual(response['error']['retry_action'], 'choose_supported_profile')

    def test_actual_request_replays_original_failure_and_rejects_changed_arguments(self):
        args, error = self.args(), sqlite_full()
        with patch.object(self.service, '_hia_artifact', side_effect=error) as action:
            first = self.service.call('hia_artifact', args)
            self.assertEqual(action.call_count, 1)
        self.assert_storage_error(first, str(error))
        with patch.object(self.service, '_hia_artifact', side_effect=AssertionError('re-executed')):
            second = self.service.call('hia_artifact', args)
            changed = self.service.call('hia_artifact', self.args(text='changed bytes'))
        self.assertEqual(second, first)
        self.assertEqual(changed['error']['code'], 'E_HIA_REQUEST_CONFLICT')
        row = self.service.store.db.execute(
            "SELECT state,response FROM requests WHERE tool='hia_artifact'").fetchone()
        self.assertEqual(row['state'], 'completed')
        self.assertIn('E_HIA_STORAGE_EXHAUSTED', row['response'])

    def test_failure_after_artifact_retention_does_not_claim_no_effect_or_reexecute(self):
        original, retained = self.service._hia_artifact, []
        error = OSError(errno.ENOSPC, 'post-retention resource exhaustion')
        def effect(args):
            retained.append(original(args))
            raise error
        args = self.args('retained-then-failed')
        with patch.object(self.service, '_hia_artifact', side_effect=effect):
            first = self.service.call('hia_artifact', args)
        self.assert_storage_error(first, str(error))
        self.assertEqual(len(retained), 1)
        with patch.object(self.service, '_hia_artifact', side_effect=AssertionError('re-executed')):
            self.assertEqual(self.service.call('hia_artifact', args), first)
        self.assertEqual(len(retained), 1)

    def test_failed_cost_persistence_keeps_original_intent_and_prevents_reexecution(self):
        actual, full = self.service.store.db, sqlite_full()
        class CostFault:
            def __getattr__(self, name):
                return getattr(actual, name)
            def execute(self, sql, *args):
                if sql.startswith('INSERT INTO costs '):
                    raise full
                return actual.execute(sql, *args)
        self.service.store.db = CostFault()
        args = self.args('cost-persistence-failed')
        try:
            with patch.object(self.service, '_hia_artifact', side_effect=full):
                with self.assertRaises(sqlite3.OperationalError) as raised:
                    self.service.call('hia_artifact', args)
            self.assertIs(raised.exception, full)
        finally:
            self.service.store.db = actual
        row = actual.execute("SELECT state,response FROM requests WHERE tool='hia_artifact'").fetchone()
        self.assertEqual(tuple(row), ('running', None))
        with patch.object(self.service, '_hia_artifact', side_effect=AssertionError('re-executed')):
            observed = self.service.call('hia_artifact', args)
        self.assertEqual(observed['error']['code'], 'E_HIA_REQUEST_UNKNOWN')
        self.assertEqual(observed['error']['retry_action'], 'observe_original')


if __name__ == '__main__':
    unittest.main()
