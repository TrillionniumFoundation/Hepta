"""Exact hosted transaction/request functions with real SQLite fault controls."""
import ast
from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import time
import types
import uuid

ROOT = Path(__file__).resolve().parents[2]
VERSION = 'transaction-control.v1'
NONE, CONTINUE, LOOKUP, RESERVE, CACHE, REPLAY, VERIFY_REPLAY, ALIAS, ATOMIC, JOURNAL, FINAL, REFUSE, BOUND = range(13)
COST_WRITE, JOURNAL_WRITE = 1, 2


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def digest(value):
    return hashlib.sha256(wire(value)).hexdigest()


class AgentRejected(ValueError):
    def __init__(self, code, message, *args, **kwargs):
        super().__init__(message)
        self.code = code


def reject(code, message, *args, **kwargs):
    raise AgentRejected(code, message)


def selected_nodes(path, names, namespace):
    tree = ast.parse(path.read_text())
    nodes = [copy.deepcopy(n) for n in ast.walk(tree)
             if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in names]
    assert len(nodes) == len(names), (path, names, len(nodes))
    module = ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))
    exec(compile(module, str(path), 'exec'), namespace)
    return namespace


EXCEPTION_NAMESPACE = selected_nodes(ROOT / 'hepta/hia_agent_store.py',
                                    ['AgentStoreTransactionUnknown'], {})
Unknown = EXCEPTION_NAMESPACE['AgentStoreTransactionUnknown']


class SQLFault:
    def __init__(self, connection):
        self.connection = connection
        self.sql, self.ordinal, self.after, self.error = None, None, None, None
        self.count, self.fault_index, self.closed = 0, None, False
        self.trace, self.close_failure = [], None
        self.close_failure_before = False

    def __getattr__(self, name):
        return getattr(self.connection, name)

    def execute(self, sql, *arguments):
        self.trace.append(sql)
        if sql == self.sql:
            self.count += 1
            if self.count == self.ordinal:
                self.fault_index = len(self.trace) - 1
                if not self.after:
                    raise self.error
                result = self.connection.execute(sql, *arguments)
                raise self.error
        return self.connection.execute(sql, *arguments)

    def close(self):
        if self.close_failure is not None and self.close_failure_before:
            raise self.close_failure
        self.closed = True
        self.connection.close()
        if self.close_failure is not None:
            raise self.close_failure


class FixedAtomicProtocol:
    """Fixed decision/ACK data only; no native instruction image is loaded."""
    def __init__(self, service):
        self.service, self.calls = service, []
        self.reservation = self.cached_reply = self.inline_committed = False

    def prepare(self, raw, foreign):
        self.calls.append('prepare')
        value = json.loads(raw)
        self.tool = value['tool']
        self.request_digest = hashlib.sha256(raw).hexdigest()
        self.request_id = 'r-' + self.request_digest
        self.key = digest({'tool': self.tool, 'key': value['arguments']['request_key']})
        return types.SimpleNamespace(action=LOOKUP)

    def lookup(self, row):
        self.calls.append('lookup')
        if row is None:
            return types.SimpleNamespace(action=RESERVE)
        if row['digest'] != self.request_digest or row['state'] != 'completed':
            self.refusal = 'E_HIA_REQUEST_CONFLICT' if row['digest'] != self.request_digest else 'E_HIA_REQUEST_UNKNOWN'
            return types.SimpleNamespace(action=REFUSE)
        return types.SimpleNamespace(action=CACHE)

    def raise_refusal(self):
        reject(self.refusal, 'fixed request refusal')

    def reserved(self):
        self.calls.append('reserved-ack')
        self.reservation = True
        return types.SimpleNamespace(action=CONTINUE)

    def cached(self, raw):
        self.calls.append('cached')
        self.cached_reply = True
        return types.SimpleNamespace(action=VERIFY_REPLAY), json.loads(raw)

    def effect(self):
        self.calls.append('effect')
        return types.SimpleNamespace(action=ATOMIC)

    def inline(self, response):
        self.calls.append('inline')
        return types.SimpleNamespace(action=JOURNAL, response=wire(response))

    def committed_inline(self):
        self.calls.append('inline-ack')
        self.inline_committed = True
        return types.SimpleNamespace(action=CONTINUE)

    def finish(self, response):
        self.calls.append('finish')
        flags = 0 if self.cached_reply else COST_WRITE | (JOURNAL_WRITE if self.reservation and not self.inline_committed else 0)
        return types.SimpleNamespace(flags=flags, status='completed' if response is None else response['status'],
                                     response=wire(response), cost_details=wire({'fixed': True}))


class Service:
    def __init__(self, store):
        self.store, self.identities, self.catalog_sha256 = store, {'source': 'controlled13e'}, 'controlled-catalog'
        self.tools = {name: {'inputSchema': {}, 'outputSchema': {}} for name in ('hia_adopt', 'hia_verify')}
        self.hosted_scalar = self.typed_workspace = self.complete_pipeline_source = None
        self.effects, self.proof_checks, self.identity_checks, self.error_calls = 0, 0, 0, 0
        self.effect_failure = None

    def _journal_request_binding(self, tool, arguments):
        return {'tool': tool, 'arguments': arguments}

    def _context(self, reference):
        return {'ref': reference}

    def _budget(self, context, **options):
        return None

    def _module_object_only(self):
        return False

    def _check_journal_replay_identity(self):
        self.identity_checks += 1

    def _replay_verification(self, response, arguments):
        self.proof_checks += 1

    def _hia_adopt(self, arguments):
        self.effects += 1
        self.store.db.execute('UPDATE slots SET epoch=epoch+1 WHERE name=?', ('controlled-slot',))
        if self.effect_failure is not None:
            raise self.effect_failure
        return {'target_slot': 'controlled-slot', 'epoch': 1}

    def _error(self, request_id, error):
        self.error_calls += 1
        return {'contract_version': VERSION, 'request_id': request_id, 'status': 'rejected',
                'error': {'code': getattr(error, 'code', 'E_CONTROL_STORAGE'), 'type': type(error).__name__}}


class Fixture:
    def __init__(self, route, cached=False, share_connection=False):
        self.temporary = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary.name) / 'journal.sqlite3'
        connection = sqlite3.connect(self.path, isolation_level=None, check_same_thread=not share_connection)
        connection.row_factory = sqlite3.Row
        connection.execute('PRAGMA journal_mode=WAL')
        connection.execute('PRAGMA synchronous=FULL')
        connection.executescript('''
            CREATE TABLE requests(key TEXT PRIMARY KEY,digest TEXT,tool TEXT,state TEXT,response TEXT,started_ns TEXT);
            CREATE TABLE costs(sequence INTEGER PRIMARY KEY AUTOINCREMENT,context_id TEXT,tool TEXT,request_id TEXT,wall_ns TEXT,status TEXT,details TEXT);
            CREATE TABLE slots(name TEXT PRIMARY KEY,epoch INTEGER);
            INSERT INTO slots VALUES('controlled-slot',0);
        ''')
        namespace = {'contextmanager': contextmanager, 'AgentStoreTransactionUnknown': Unknown, 'reject': reject}
        methods = ['transaction', '_require_transaction_connection', '_invalidate_transaction']
        selected_nodes(ROOT / 'hepta' / 'hia_agent_store.py', methods, namespace)
        Store = type('ExtractedStore', (), {name: namespace[name] for name in methods})
        self.store = Store()
        self.store.db, self.store.lock = SQLFault(connection), threading.RLock()
        self.service = Service(self.store)
        self.tool = 'hia_verify' if cached else 'hia_adopt'
        self.arguments = {'catalog_sha256': self.service.catalog_sha256, 'request_key': 'original-effect',
                          'context': {'id': 'ctx-control', 'sha256': 'cd' * 32}}
        self.binding_digest = digest(self.service._journal_request_binding(self.tool, self.arguments))
        self.key = digest({'tool': self.tool, 'key': self.arguments['request_key']})
        if cached:
            self.cached_response = {'contract_version': VERSION, 'request_id': 'r-' + self.binding_digest,
                                    'status': 'completed', 'result': {'original': True}}
            connection.execute('INSERT INTO requests VALUES(?,?,?,?,?,?)',
                (self.key, self.binding_digest, self.tool, 'completed', wire(self.cached_response).decode(), '1'))
        self.package = '_hia_clock_transaction_host_' + uuid.uuid4().hex
        hosted = types.ModuleType(self.package + '.hia_agent_service')
        values = {'time': time, 'uuid': uuid, 'decode_data': json.loads, 'wire': wire,
                  'keys': lambda *a, **k: None, 'validate': lambda *a, **k: None,
                  'reject': reject, 'sqlite3': sqlite3, 'VERSION': VERSION,
                  'installation_manifest': lambda: self.service.identities}
        for name, value in values.items():
            setattr(hosted, name, value)
        package = types.ModuleType(self.package)
        package.__path__, package.hia_agent_service = [], hosted
        self.modules = {self.package: package, self.package + '.hia_agent_service': hosted}
        sys.modules.update(self.modules)
        namespace = {**values, 'digest': digest, 'AgentRejected': AgentRejected, 'AgentStoreTransactionUnknown': Unknown}
        self.protocol = FixedAtomicProtocol(self.service)
        if route == 'reference':
            selected_nodes(ROOT / 'hepta' / 'hia_agent_service.py', ['_reference_call'], namespace)
            self.function = namespace['_reference_call']
        else:
            namespace.update(__package__=self.package,
                installed_agent_journal=lambda manifest: types.SimpleNamespace(session=lambda: self.protocol))
            for name in ['NONE', 'CONTINUE', 'LOOKUP', 'RESERVE', 'CACHE', 'REPLAY', 'VERIFY_REPLAY',
                         'ALIAS', 'ATOMIC', 'JOURNAL', 'FINAL', 'REFUSE', 'BOUND', 'COST_WRITE', 'JOURNAL_WRITE']:
                namespace[name] = globals()[name]
            selected_nodes(ROOT / 'hepta' / 'hia_agent_journal_native.py', ['_foreign_tool_types', 'call_with_native_journal'], namespace)
            self.function = namespace['call_with_native_journal']
        self.route, self.namespace = route, namespace

    def fault(self, sql='COMMIT', ordinal=2, after=False, error=None):
        self.store.db.sql, self.store.db.ordinal, self.store.db.after = sql, ordinal, after
        self.store.db.error = sqlite3.OperationalError('controlled unknown ' + sql) if error is None else error

    def call(self):
        if self.route == 'reference':
            return self.function(self.service, self.tool, self.arguments)
        return self.function(self.service, self.tool, self.arguments, 'fixed-native-protocol-data')

    def observe_reopened(self):
        with sqlite3.connect(self.path, isolation_level=None) as connection:
            connection.row_factory = sqlite3.Row
            request = connection.execute('SELECT * FROM requests WHERE key=?', (self.key,)).fetchone()
            return {'epoch': connection.execute('SELECT epoch FROM slots').fetchone()[0],
                    'costs': connection.execute('SELECT COUNT(*) FROM costs').fetchone()[0],
                    'request': dict(request) if request is not None else None}

    def public_call_after_failure(self):
        namespace = {}
        selected_nodes(ROOT / 'hepta/hia_agent_service.py', ['call'], namespace)
        return namespace['call'](self.service, self.tool, self.arguments)

    def close(self):
        # Close the real connection directly; the faulting wrapper is evidence.
        self.store.db.connection.close()
        for name in self.modules:
            sys.modules.pop(name, None)
        self.temporary.cleanup()
