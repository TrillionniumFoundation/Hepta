"""Ordinary AgentStore calls over actual HIA SQLite main/budget connections.

These cases retain the ordinary methods and compare their complete observations
with the existing Python SQLite connection. Development selection is explicit;
this is not an installed-default or matching-source cold qualification.
"""
from __future__ import annotations
from contextlib import contextmanager, ExitStack
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_agent_store as ordinary
from hepta.hia_agent_store import AgentStore, AgentRejected
from hepta.hia_sqlite_connection_native import NativeSqliteConnection, trace_records
from hepta.hia_sqlite_connection_selection import NativeSqliteSelection
from hepta.hia_execution_budget_native import NativeExecutionBudgetStore

MANIFEST = None
OUTPUT = None
LIFECYCLE_MANIFEST = None
BUDGET_MANIFEST = None


def plain(value):
    if isinstance(value, sqlite3.Row) or hasattr(value, 'keys') and isinstance(value, tuple):
        return {'columns': list(value.keys()), 'values': [plain(v) for v in value]}
    if type(value) is bytes:
        return {'bytes': base64.b64encode(value).decode()}
    if type(value) is float:
        return {'float': value.hex()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if type(value) is dict:
        return {k: plain(v) for k, v in value.items()}
    return value


class AgentStoreConnectionTests(unittest.TestCase):
    serial = 0

    def setUp(self):
        type(self).serial += 1
        self.root = OUTPUT / ('ordinary-%03d' % self.serial)
        self.root.mkdir(mode=0o700)
        self.observations = []

    @contextmanager
    def controls(self, *, lifecycle=False, budget=False):
        env = {key: value for key, value in os.environ.items() if not key.startswith('HEPTA_HIA_')}
        if lifecycle:
            env['HEPTA_HIA_STORE_LIFECYCLE_MANIFEST'] = str(LIFECYCLE_MANIFEST)
        if budget:
            env['HEPTA_HIA_EXECUTION_BUDGET_MANIFEST'] = str(BUDGET_MANIFEST)
        with patch.dict(os.environ, env, clear=True):
            yield

    def selection(self, label):
        return NativeSqliteSelection(MANIFEST, evidence=self.root / (label + '-trace'),
                                     allow_development=True)

    def pair(self, label, actual, expected):
        observation = {'label': label, 'actual': plain(actual), 'reference': plain(expected)}
        self.observations.append(observation)
        (self.root / ('observation-%03d.json' % len(self.observations))).write_text(
            json.dumps(observation, indent=2, ensure_ascii=True) + '\n')
        self.assertEqual(observation['actual'], observation['reference'], label)

    @staticmethod
    def forbidden(*args, **kwargs):
        raise AssertionError('selected ordinary SQLite opened a Python SQLite connection')

    def test_journal_cursor_transaction_and_restart_through_ordinary_methods(self):
        for lifecycle in (False, True):
            label = 'lifecycle-' + str(int(lifecycle))
            with self.subTest(lifecycle=lifecycle), self.controls(lifecycle=lifecycle):
                reference_root, native_root = self.root / (label + '-reference'), self.root / (label + '-native')
                reference = AgentStore(reference_root)
                selection = self.selection(label)
                try:
                    with patch.object(sqlite3, 'connect', side_effect=self.forbidden):
                        actual = AgentStore(native_root, native_sqlite=selection)
                        try:
                            self.assertIs(type(actual.db), NativeSqliteConnection)
                            key, digest = 'a' * 64, 'b' * 64
                            self.pair(label + ':missing', actual.journal_lookup(key), reference.journal_lookup(key))
                            for store in (reference, actual):
                                with store.transaction():
                                    store.journal_reserve(key, digest, 'hia_artifact', '123')
                            self.pair(label + ':reserved', actual.journal_lookup(key), reference.journal_lookup(key))
                            for store in (reference, actual):
                                with self.assertRaisesRegex(ValueError, 'original rollback'), store.transaction():
                                    store.journal_complete(key, '{"discarded":true}')
                                    store.journal_cost(None, 'hia_artifact', 'discarded', '7', 'failed', '{}')
                                    raise ValueError('original rollback')
                            self.pair(label + ':rollback', actual.journal_lookup(key), reference.journal_lookup(key))
                            for store in (reference, actual):
                                with store.transaction():
                                    store.journal_complete(key, '{"retained":true}')
                                    store.journal_cost(None, 'hia_artifact', 'retained', '17', 'completed', '{}')
                                    store.cursor_retain('cursor', 'artifact', digest, 41)
                            self.pair(label + ':completed', actual.journal_lookup(key), reference.journal_lookup(key))
                            self.pair(label + ':costs', actual.context_costs(None), reference.context_costs(None))
                            self.pair(label + ':cursor', actual.cursor_lookup('cursor'), reference.cursor_lookup('cursor'))
                            actual.close()
                            actual = AgentStore(native_root, native_sqlite=selection)
                            self.pair(label + ':restarted-row', actual.journal_lookup(key), reference.journal_lookup(key))
                            self.pair(label + ':restarted-costs', actual.context_costs(None), reference.context_costs(None))
                            self.pair(label + ':restarted-cursor', actual.cursor_lookup('cursor'), reference.cursor_lookup('cursor'))
                        finally:
                            actual.close()
                finally:
                    reference.close()

    def test_artifact_and_profile_ordinary_methods_preserve_full_records(self):
        with self.controls(lifecycle=True):
            reference = AgentStore(self.root / 'reference')
            selection = self.selection('artifact')
            try:
                with patch.object(sqlite3, 'connect', side_effect=self.forbidden):
                    actual = AgentStore(self.root / 'native', native_sqlite=selection)
                    try:
                        def exercise(store):
                            ids = [SimpleNamespace(hex=format(i, '032x')) for i in range(1, 20)]
                            with patch.object(ordinary.uuid, 'uuid4', side_effect=ids) as issued:
                                ref = store.put(b'ordinary SQLite artifact\x00\xff', 'input', {'order': [2, 1]})
                                duplicate = store.put(b'ordinary SQLite artifact\x00\xff', 'input', {'order': [2, 1]})
                                value = store.get(ref, kind='input')
                                resolved = store.resolve_uri(ref['uri'])
                                profile, profile_artifact = store.profile('ordinary-profile', {'enabled': True, 'limit': 17})
                                checked = store.check_profile(profile, profile)
                            rows = [tuple(store.db.execute('SELECT * FROM artifacts WHERE id=?', (item['id'],)).fetchone())
                                    for item in (ref, profile_artifact)]
                            return {'ref': ref, 'duplicate': duplicate, 'value': value, 'resolved': resolved,
                                    'profile': profile, 'profile_artifact': profile_artifact, 'checked': checked,
                                    'artifact_rows': rows, 'uuid_calls': issued.call_count}
                        expected = exercise(reference)
                        observed = exercise(actual)
                        self.pair('ordinary-artifact-profile', observed, expected)
                        for digest in sorted(path.name for path in actual.artifacts.iterdir()):
                            self.assertEqual((actual.artifacts / digest).read_bytes(),
                                             (reference.artifacts / digest).read_bytes())
                    finally:
                        actual.close()
            finally:
                reference.close()

    def test_native_budget_uses_same_process_separate_role_and_main_identity(self):
        with self.controls(lifecycle=True, budget=True):
            reference = AgentStore(self.root / 'reference')
            selection = self.selection('budget')
            try:
                with patch.object(sqlite3, 'connect', side_effect=self.forbidden):
                    actual = AgentStore(self.root / 'native', native_sqlite=selection)
                    second = None
                    try:
                        self.assertIs(type(actual.execution_budgets), NativeExecutionBudgetStore)
                        self.assertIs(type(actual.execution_budgets.db), NativeSqliteConnection)
                        self.assertIs(actual.execution_budgets.db._transport, actual.db._transport)
                        self.assertEqual(actual.execution_budgets.db._role, 2)
                        self.assertEqual(actual.db._role, 1)
                        context, owner = 'ctx-' + '1' * 32, 'a' * 64
                        for store in (reference, actual):
                            store.execution_budgets.create(context)
                        self.pair('budget-created', actual.execution_budgets.observe(context),
                                  reference.execution_budgets.observe(context))
                        claims = [store.execution_budgets.claim(context, owner, 1000, 0) for store in (reference, actual)]
                        self.pair('budget-claimed', actual.execution_budgets.observe(context),
                                  reference.execution_budgets.observe(context))
                        second = AgentStore(self.root / 'native', native_sqlite=selection)
                        with self.assertRaises(AgentRejected) as busy:
                            second.execution_budgets.claim(context, 'b' * 64, 1000, 0)
                        self.assertEqual(busy.exception.code, 'E_HIA_BUDGET_BUSY')
                        calls = [[], []]
                        for i, claim in enumerate(claims):
                            def runner(**kwargs):
                                calls[i].append(kwargs)
                                return {'wall_ns': '17', 'termination_confirmed': True}
                            claim.run(runner, now=0, total_ms=1000)
                            claim.complete()
                        self.pair('budget-run-arguments', calls[1], calls[0])
                        self.pair('budget-completed', actual.execution_budgets.observe(context),
                                  reference.execution_budgets.observe(context))
                        self.assertEqual(second.execution_budgets.observe(context)['used_native_ns'], '17')
                        self.assertIsNone(second.execution_budgets.observe(context)['owner'])
                        trace = actual.db._transport.evidence / 'native-trace.bin'
                        records = trace_records(trace.read_bytes())
                        self.assertTrue(any(row['kind'] == 2 and row['words'][1] == 4
                                            and row['words'][4] == 2 for row in records))
                    finally:
                        if second is not None:
                            second.close()
                        actual.close()
            finally:
                reference.close()

    def test_selection_and_late_manifest_refuse_before_state_creation(self):
        with self.controls():
            with self.assertRaises(ValueError):
                NativeSqliteSelection(MANIFEST, evidence=self.root / 'no-development')
            selected = self.selection('conflict')
            with self.assertRaises(AgentRejected):
                AgentStore(self.root / 'mixed', native_store=object(), native_sqlite=selected)
            self.assertFalse((self.root / 'mixed').exists())
            source = Path(MANIFEST)
            copied = source.with_name('ordinary-late-manifest-' + str(self.serial) + '.json')
            with copied.open('xb') as stream:
                stream.write(source.read_bytes())
            try:
                late = NativeSqliteSelection(copied, evidence=self.root / 'late-trace', allow_development=True)
                with copied.open('ab') as stream:
                    stream.write(b'\n')
                with self.assertRaisesRegex(ValueError, 'selected SQLite build changed'):
                    AgentStore(self.root / 'late', native_sqlite=late)
                self.assertFalse((self.root / 'late').exists())
            finally:
                copied.unlink()
