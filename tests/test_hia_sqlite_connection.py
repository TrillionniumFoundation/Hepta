"""Actual native connection differential over AgentStore's fixed SQL vocabulary."""
from __future__ import annotations
import base64
import json
import os
from pathlib import Path
import sqlite3
import struct
import unittest

from hepta.hia_sqlite_connection_native import NativeSqliteConnection, trace_records
from hepta.hia_store_lifecycle_native import SCHEMA_SQL

MANIFEST = None
OUTPUT = None


def observed(connection, sql, parameters=()):
    cursor = connection.execute(sql, parameters)
    rows = cursor.fetchall()
    return {
        'columns': None if cursor.description is None else [item[0] for item in cursor.description],
        'rowcount': cursor.rowcount,
        'rows': [tuple(row) for row in rows],
    }


def plain(value):
    if type(value) in (bytes, bytearray, memoryview):
        return {'type':'bytes','base64':base64.b64encode(bytes(value)).decode()}
    if type(value) is float:
        return {'type':'float','hex':value.hex()}
    if type(value) in (list, tuple):
        return [plain(x) for x in value]
    if type(value) is dict:
        return {k:plain(v) for k,v in value.items()}
    return value


class OrdinaryConnectionTests(unittest.TestCase):
    serial = 0

    def setUp(self):
        type(self).serial += 1
        self.root = OUTPUT / ('case-%03d' % self.serial)
        self.root.mkdir(mode=0o700)
        self.native_root, self.reference_root = self.root / 'native', self.root / 'reference'
        self.native_root.mkdir(mode=0o700)
        self.reference_root.mkdir(mode=0o700)
        self.native = NativeSqliteConnection(MANIFEST, self.native_root / 'state.sqlite3',
            evidence=self.root / 'native-evidence', allow_development=True)
        self.addCleanup(self.native.close)
        self.native.row_factory = sqlite3.Row
        self.pairs = 0
        self.reference = sqlite3.connect(self.reference_root / 'state.sqlite3', isolation_level=None,
                                         timeout=10, check_same_thread=False)
        os.chmod(self.reference_root / 'state.sqlite3', 0o600)
        self.reference.row_factory = sqlite3.Row
        self.reference.execute('PRAGMA journal_mode=WAL')
        self.reference.execute('PRAGMA synchronous=FULL')
        self.reference.executescript(SCHEMA_SQL)
        self.reference.execute('SELECT name FROM sqlite_master LIMIT 1').fetchone()
        self.reference_budget = sqlite3.connect(self.reference_root / 'state.sqlite3', isolation_level=None,
                                                timeout=10, check_same_thread=False)
        self.reference_budget.row_factory = sqlite3.Row
        self.reference_budget.execute('PRAGMA journal_mode')
        self.reference_budget.execute('PRAGMA synchronous=FULL')
        self.reference_budget.execute('SELECT name FROM sqlite_master LIMIT 1').fetchone()
        self.budget = self.native.budget_connection()

    def tearDown(self):
        try:
            self.budget.close()
            self.native.close()
        finally:
            self.reference_budget.close()
            self.reference.close()
        self.assertIsNotNone(self.native._transport.process.returncode)
        self.assertEqual(self.native._transport.process.returncode, 0)

    def pair(self, sql, values=(), *, budget=False):
        actual = observed(self.budget if budget else self.native, sql, values)
        expected = observed(self.reference_budget if budget else self.reference, sql, values)
        self.pairs += 1
        record = {'sql':sql,'parameters':plain(values),'budget_role':budget,
                  'native':plain(actual),'reference':plain(expected)}
        (self.root / ('pair-%04d.json' % self.pairs)).write_text(json.dumps(record,sort_keys=True)+'\n')
        self.assertEqual(actual, expected, (sql, values))
        return actual

    def seed(self):
        self.pair('INSERT OR IGNORE INTO artifacts VALUES (?,?,?,?,?,?)',
                  ('artifact', 'a'*64, 'hia://artifact', 'json', '{"a":1}', 'content'))
        self.pair('INSERT INTO contexts VALUES (?,?,?,?,0)', ('context', 'b'*64, '{}', '123'))
        self.pair("INSERT INTO execution_budgets VALUES (?,'0',NULL)", ('context',))
        self.pair('INSERT INTO requests VALUES (?,?,?,?,?,?)',
                  ('request', 'c'*64, 'tool', 'started', None, '124'))
        self.pair('INSERT INTO slots VALUES (?,?,?,?,?)',
                  ('slot', 'context', '1', 'epoch', 'd'*64))
        self.pair('INSERT INTO versions VALUES (?,?,?)', ('slot', '1', 'artifact'))
        self.pair('INSERT INTO leases VALUES (?,?,?,?,1)', ('lease', 'slot', '1', 'artifact'))
        self.pair('INSERT OR IGNORE INTO profiles VALUES (?,?,?)', ('profile', 'e'*64, 'artifact'))
        self.pair('INSERT OR IGNORE INTO cursors VALUES (?,?,?,?)', ('cursor', 'artifact', 'a'*64, 0))
        self.pair('INSERT INTO costs (context_id,tool,request_id,wall_ns,status,details) VALUES (?,?,?,?,?,?)',
                  ('context', 'tool', 'request', '17', 'ok', '{}'))
        self.pair('INSERT INTO main.execution_budgets(context_id,used_native_ns,owner) VALUES (?,?,NULL)',
                  ('other', '0'), budget=True)

    def test_all_37_original_statements(self):
        self.seed()
        queries = (
            ('SELECT * FROM artifacts WHERE content_key=?', ('content',)),
            ('SELECT * FROM artifacts WHERE id=?', ('artifact',)),
            ('SELECT * FROM artifacts WHERE uri=?', ('hia://artifact',)),
            ('SELECT * FROM contexts WHERE id=?', ('context',)),
            ('SELECT * FROM costs WHERE context_id=? OR context_id IS NULL ORDER BY sequence LIMIT 10001', ('context',)),
            ('SELECT * FROM cursors WHERE id=?', ('cursor',)),
            ('SELECT * FROM execution_budgets WHERE context_id=?', ('context',)),
            ('SELECT * FROM leases WHERE id=?', ('lease',)),
            ('SELECT * FROM requests WHERE key=?', ('request',)),
            ('SELECT * FROM slots WHERE name=?', ('slot',)),
            ('SELECT COUNT(*) FROM leases WHERE slot=? AND active=1', ('slot',)),
            ('SELECT artifact FROM profiles WHERE id=? AND sha256=?', ('profile', 'e'*64)),
            ('SELECT artifact FROM versions WHERE slot=? AND generation=?', ('slot', '1')),
            ('SELECT context_id,used_native_ns,owner FROM main.execution_budgets WHERE context_id=?', ('other',)),
            ('SELECT created_ns FROM contexts WHERE id=?', ('context',)),
            ('SELECT generation FROM versions WHERE slot=?', ('slot',)),
            ('SELECT id,attempts FROM main.contexts WHERE id=?', ('context',)),
        )
        self.assertEqual(len(queries), 17)
        for sql, values in queries:
            with self.subTest(sql=sql):
                self.pair(sql, values)
        updates = (
            ("UPDATE requests SET state='completed',response=? WHERE key=?", ('{"ok":true}', 'request')),
            ('UPDATE slots SET generation=?,epoch=?,context_id=? WHERE name=?', ('2', 'next', 'context', 'slot')),
            ('UPDATE leases SET active=0 WHERE id=?', ('lease',)),
            ('UPDATE execution_budgets SET owner=NULL,used_native_ns=? WHERE context_id=? AND owner=?', ('10', 'context', 'unowned')),
            ('UPDATE execution_budgets SET owner=? WHERE context_id=?', ('owner', 'context')),
            ('UPDATE main.execution_budgets SET owner=? WHERE context_id=? AND used_native_ns=? AND owner IS NULL', ('budget-owner', 'other', '0')),
            ('UPDATE main.execution_budgets SET owner=NULL,used_native_ns=? WHERE context_id=? AND used_native_ns=? AND owner=?', ('4', 'other', '0', 'budget-owner')),
            ('UPDATE main.contexts SET attempts=? WHERE id=? AND attempts=?', (1, 'context', 0)),
            ('UPDATE contexts SET attempts=attempts+1 WHERE id=? AND attempts<?', ('context', 3)),
        )
        self.assertEqual(len(updates), 9)
        for sql, values in updates:
            with self.subTest(sql=sql):
                self.pair(sql, values)
        for sql, values in queries:
            with self.subTest(after=True, sql=sql):
                self.pair(sql, values)

    def test_transaction_rollback_commit_and_real_budget_role(self):
        self.seed()
        for command in ('BEGIN IMMEDIATE',):
            self.pair(command)
        self.assertTrue(self.native.in_transaction)
        self.assertEqual(self.native.in_transaction, self.reference.in_transaction)
        self.pair('UPDATE contexts SET attempts=attempts+1 WHERE id=? AND attempts<?', ('context', 10))
        with self.assertRaises(sqlite3.OperationalError):
            self.budget.execute('SELECT * FROM execution_budgets WHERE context_id=?', ('context',))
        self.pair('ROLLBACK')
        self.pair('SELECT id,attempts FROM main.contexts WHERE id=?', ('context',))
        self.pair('BEGIN IMMEDIATE')
        self.pair('UPDATE contexts SET attempts=attempts+1 WHERE id=? AND attempts<?', ('context', 10))
        self.pair('COMMIT')
        self.assertFalse(self.native.in_transaction)
        self.pair('BEGIN IMMEDIATE', budget=True)
        self.pair('UPDATE main.execution_budgets SET owner=? WHERE context_id=? AND used_native_ns=? AND owner IS NULL',
                  ('held', 'other', '0'), budget=True)
        self.pair('COMMIT', budget=True)
        self.pair('SELECT context_id,used_native_ns,owner FROM main.execution_budgets WHERE context_id=?',
                  ('other',), budget=True)
        events = trace_records((self.root / 'native-evidence/native-trace.bin').read_bytes())
        self.assertTrue(any(row['kind'] == 2 and row['words'][1] == 4 and row['words'][4] == 2
                            for row in events if row['kind'] != 5))

    def test_bindings_affinity_duplicates_and_error_recovery(self):
        self.seed()
        sql = 'INSERT OR IGNORE INTO artifacts VALUES (?,?,?,?,?,?)'
        for index, value in enumerate((None, False, True, -(1<<63), (1<<63)-1, -0.0, 1.5,
                                       'a\u0000b', b'\0x\xff', bytearray(b'abc'), memoryview(b'xyz'))):
            # metadata is NOT NULL, so both implementations must preserve the
            # actual SQLite error before a later normal request can proceed.
            values = ('value-'+str(index), 'a'*64, 'hia://'+str(index), 'json', value, 'key-'+str(index))
            if value is None:
                # OR IGNORE intentionally ignores the NOT NULL violation.
                self.pair(sql, values)
            else:
                self.pair(sql, values)
            self.pair('SELECT * FROM artifacts WHERE id=?', ('value-'+str(index),))
        for value in (1<<63, -(1<<63)-1):
            with self.subTest(overflow=value):
                for connection in (self.native, self.reference):
                    with self.assertRaises(OverflowError):
                        connection.execute('SELECT * FROM contexts WHERE id=?', (value,))
        for connection in (self.native, self.reference):
            with self.assertRaises(sqlite3.ProgrammingError):
                connection.execute('SELECT * FROM contexts WHERE id=?', ())
            with self.assertRaises(sqlite3.ProgrammingError):
                connection.execute('SELECT * FROM contexts WHERE id=?', (object(),))
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute('INSERT INTO contexts VALUES (?,?,?,?,0)', ('context', 'b'*64, '{}', '125'))
        self.pair('SELECT * FROM contexts WHERE id=?', ('context',))

    def test_native_script_and_unknown_statement_refusal(self):
        self.native.executescript(SCHEMA_SQL)
        self.reference.executescript(SCHEMA_SQL)
        self.pair('BEGIN IMMEDIATE')
        self.native.executescript(SCHEMA_SQL)
        self.reference.executescript(SCHEMA_SQL)
        self.assertEqual(self.native.in_transaction, self.reference.in_transaction)
        before = (self.root / 'native-evidence/native-trace.bin').read_bytes()
        with self.assertRaises(sqlite3.ProgrammingError):
            self.native.execute('DROP TABLE contexts')
        after = (self.root / 'native-evidence/native-trace.bin').read_bytes()
        added = trace_records(after[len(before):])
        self.assertFalse(any(row['kind'] == 2 and row['words'][1] == 4 for row in added if row['kind'] != 5))
        self.pair('SELECT * FROM contexts WHERE id=?', ('missing',))

    def test_restart_creation_and_complete_row_growth(self):
        self.seed()
        self.budget.close()
        self.native.close()
        for path in (self.native_root / 'state.sqlite3', self.reference_root / 'state.sqlite3'):
            connection = sqlite3.connect(path, isolation_level=None)
            rows = [('context', 'tool', 'bulk-'+str(i), str(i), 'ok', ('long-' + str(i))*2000)
                    for i in range(150)]
            connection.executemany(
                'INSERT INTO costs (context_id,tool,request_id,wall_ns,status,details) VALUES (?,?,?,?,?,?)', rows)
            connection.close()
        self.native = NativeSqliteConnection(MANIFEST, self.native_root / 'state.sqlite3',
            evidence=self.root / 'restart-evidence', allow_development=True)
        self.native.row_factory = sqlite3.Row
        self.budget = self.native.budget_connection()
        self.pair('SELECT * FROM costs WHERE context_id=? OR context_id IS NULL ORDER BY sequence LIMIT 10001',
                  ('context',))
        raw = (self.root / 'restart-evidence/native-trace.bin').read_bytes()
        rows = trace_records(raw)
        self.assertTrue(any(row['kind'] == 5 for row in rows))
        self.assertFalse(any(row['kind'] == 2 and row['words'][1] == 33 for row in rows if row['kind'] != 5))
        self.assertEqual((self.native_root / 'state.sqlite3').stat().st_mode & 0o777, 0o600)


def run(manifest, output):
    global MANIFEST, OUTPUT
    MANIFEST, OUTPUT = Path(manifest), Path(output)
    OUTPUT.mkdir(mode=0o700)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(OrdinaryConnectionTests))
    return result.wasSuccessful()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.manifest, args.output) else 1)
