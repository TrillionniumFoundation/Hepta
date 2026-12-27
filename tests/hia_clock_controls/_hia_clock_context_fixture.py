"""Exact public/context methods with real SQLite and fixed protocol data only.

The external budget SQL transport methods are extracted from the current
repository source. BudgetState and every native image/selector are replaced by a fixed
four-action data sequence; no project module or generated object is imported.
"""
import copy
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sqlite3
import threading
import types
import uuid

ROOT = Path(__file__).resolve().parents[2]
if __package__:
    from . import _hia_clock_composition_fixture as composition
else:
    import _hia_clock_composition_fixture as composition
base = composition.base
MS = 1_000_000


class ContextProtocol(base.FixedAtomicProtocol):
    """Only fixed non-atomic context effect/replay decisions, never native."""
    def effect(self):
        self.calls.append('effect')
        return types.SimpleNamespace(action=base.CONTINUE)

    def cached(self, raw):
        self.calls.append('cached')
        self.cached_reply = True
        return types.SimpleNamespace(action=base.REPLAY), json.loads(raw)


class FixedCreateState:
    def __init__(self, owner, identifier):
        self.owner, self.identifier, self.fenced = owner, identifier, False
        self.receipt = self.receipt_for(1)

    def receipt_for(self, action):
        return types.SimpleNamespace(action=action, context=self.identifier.encode(), used=b'0')

    def check(self):
        assert not self.fenced

    def fence(self, error):
        self.fenced = True
        self.owner.fences.append(type(error).__name__)

    def call(self, phase, *, values):
        expected = {1: (1, (1,), 2), 3: (3, (1,), 6), 6: (4, (1,), 0)}
        previous = self.receipt.action
        assert previous in expected and (phase, values) == expected[previous][:2]
        self.receipt = self.receipt_for(expected[previous][2])
        if phase == 4:
            self.owner.fixture.clock.ticks += self.owner.fixture.creation_ns
            if self.owner.after_confirmed_commit is not None:
                self.owner.after_confirmed_commit()
        return self.receipt

    def row(self, row):
        assert self.receipt.action == 2 and row is None
        self.receipt = self.receipt_for(3)
        return self.receipt


class ExternalSQL:
    def __init__(self, fixture):
        self.raw = sqlite3.connect(fixture.path, isolation_level=None)
        assert self.raw.execute('PRAGMA journal_mode').fetchone()[0].lower() == 'wal'
        self.raw.execute('PRAGMA synchronous=FULL')
        self.failure, self.after = None, False
        self.events = []

    @property
    def in_transaction(self):
        return self.raw.in_transaction

    def execute(self, sql, parameters=()):
        self.events.append({'sql': sql, 'parameters': list(parameters), 'position': 'entered'})
        if sql == 'COMMIT' and self.failure is not None and not self.after:
            raise self.failure
        result = self.raw.execute(sql, parameters)
        self.events.append({'sql': sql, 'parameters': list(parameters), 'position': 'returned'})
        if sql == 'COMMIT' and self.failure is not None and self.after:
            raise self.failure
        return result


native_namespace = {'_reject': lambda *args: (_ for _ in ()).throw(base.AgentRejected('E_DATA_BUDGET', str(args)))}
base.selected_nodes(ROOT / 'hepta/hia_execution_budget_native.py',
                    ['create', '_drive', '_execute', 'db'], native_namespace)


class BudgetDataTransport:
    create = native_namespace['create']
    _drive = native_namespace['_drive']
    _execute = native_namespace['_execute']
    db = native_namespace['db']

    def __init__(self, fixture):
        self.fixture, self.official = fixture, fixture.store.db
        self._db, self.lock = ExternalSQL(fixture), threading.RLock()
        self.calls, self.states, self.fences = [], [], []
        self.poisoned, self.after_confirmed_commit = None, None

    def check(self):
        # Fixed transport admission, not the product path/sidecar/image proof.
        assert self.official is self.fixture.store.db
        assert self.poisoned is None

    def _state(self, kind, context, owner='', maximum=0, started=0):
        assert (kind, owner, maximum, started) == (0, '', 0, 0)
        self.calls.append(context)
        row = self.fixture.observe_context(context)
        self.states.append({'official_in_transaction': self.official.in_transaction,
                            'anchor_state': row['state']})
        assert self.states[-1] == {'official_in_transaction': False, 'anchor_state': 'pending'}
        return FixedCreateState(self, context)


class Fixture(composition.Fixture):
    def __init__(self, route='reference'):
        super().__init__(route)
        self.publication_ns, self.creation_ns = 0, 0
        self.manifest, self.record = None, None
        self.publication_calls = 0
        self.protocols = []
        self.inputs = {
            'workload': {'cases': []},
            'objective': {'metric': 'artifact_bytes', 'required_claims': ['core_admission']},
            'cost-policy': {'expected_invocations': '1', 'external_costs_complete': False,
                           'external_costs': {'model_wall_ns': None, 'discovery_wall_ns': None, 'model_tokens': None}},
        }
        self.store.get_json = lambda reference: (copy.deepcopy(self.inputs[reference]), {})
        self.store.json = self.publish_manifest
        self.budget = self.store.execution_budgets = BudgetDataTransport(self)
        service = self.service
        service._profile, service._checked_execution = lambda *args: None, lambda: False
        service.tools['hia_context'] = {'inputSchema': {}, 'outputSchema': {}}
        buffers = types.ModuleType(self.package + '.hia_agent_buffers')
        buffers.export_manifest = lambda workload: ()
        buffers.buffer_size = lambda value: len(value)
        buffers.MAX_WORKLOAD_BUFFER_BYTES = 32 * 1024 * 1024
        assurance = types.ModuleType(self.package + '.hia_assurance_profile')
        assurance.has_release_claims = lambda objective: False
        self.install(buffers); self.install(assurance)
        values = dict(self.public_namespace, datetime=datetime, timezone=timezone,
            platform=platform, os=os, uuid=uuid,
            uint64=lambda value, name: int(value), WORKLOAD_SCHEMA={},
            TYPED_COMPILE_WORKLOAD_SCHEMA={}, OBJECTIVE_SCHEMA={}, COST_POLICY_SCHEMA={})
        base.selected_nodes(ROOT / 'hepta/hia_agent_service.py', ['_hia_context'], values)
        service._hia_context = types.MethodType(values['_hia_context'], service)
        self.arguments = {
            'request_key': 'original-context-create', 'catalog_sha256': service.catalog_sha256,
            'compiler_profile': {'id': 'compiler-data'}, 'target_profile': {'id': 'target-data'},
            'baseline_program': None, 'workload': 'workload', 'objective': 'objective',
            'budget': {'cost_policy': 'cost-policy', 'max_candidates': '5', 'max_model_tokens': '100',
                       'max_total_wall_ms': '100', 'max_native_wall_ms': '100',
                       'max_memory_bytes': str(64 * 1024 * 1024)},
        }
        self.select_tool('hia_context')
        self.native_namespace['installed_agent_journal'] = lambda manifest: types.SimpleNamespace(session=self.new_protocol)
        self.store.db.trace.clear()
        self.clock.samples = 0

    def new_protocol(self):
        value = ContextProtocol(self.service)
        self.protocols.append(value)
        return value

    def publish_manifest(self, record, kind):
        assert kind == 'context'
        self.publication_calls += 1
        data = base.wire(record)
        digest = sha256(data).hexdigest()
        path = self.path.parent / (digest + '.json')
        with path.open('xb') as handle:
            handle.write(data); handle.flush(); os.fsync(handle.fileno())
        self.record = record
        self.manifest = {'id': 'fixed-artifact-' + digest, 'sha256': digest}
        self.clock.ticks += self.publication_ns
        return self.manifest

    def observe_context(self, identifier):
        with sqlite3.connect(self.path, isolation_level=None) as db:
            db.row_factory = sqlite3.Row
            return dict(db.execute('SELECT * FROM context_clock_anchors WHERE context_id=?', (identifier,)).fetchone())

    def observation(self, response=None, error=None):
        with sqlite3.connect(self.path, isolation_level=None) as db:
            db.row_factory = sqlite3.Row
            rows = lambda sql: [dict(row) for row in db.execute(sql)]
            request = db.execute('SELECT * FROM requests WHERE key=?', (self.key,)).fetchone()
            return {
                'route': self.route, 'exception': None if error is None else type(error).__name__,
                'exception_code': None if error is None else getattr(error, 'code', None),
                'returned_response': response, 'store_unusable': bool(getattr(self.store, '_transaction_unknown', False)),
                'request': None if request is None else dict(request),
                'anchors': rows("SELECT * FROM context_clock_anchors WHERE context_id != 'ctx-control'"),
                'contexts': rows("SELECT * FROM contexts WHERE id != 'ctx-control'"),
                'budgets': rows("SELECT * FROM execution_budgets WHERE context_id != 'ctx-control'"),
                'intents': rows("SELECT * FROM context_clock_observations WHERE context_id != 'ctx-control'"),
                'costs': rows('SELECT * FROM costs'),
                'publication_calls': self.publication_calls, 'budget_calls': list(self.budget.calls),
                'budget_entry_states': list(self.budget.states), 'budget_fences': list(self.budget.fences),
                'external_sql_events': list(self.budget.db.events), 'official_sql_calls': list(self.store.db.trace),
                'native_data_calls': [list(p.calls) for p in self.protocols],
                'clock_samples': self.clock.samples, 'call_contextvars': [x is None for x in self.tokens()],
            }

    def close(self):
        self.budget.db.raw.close()
        super().close()
