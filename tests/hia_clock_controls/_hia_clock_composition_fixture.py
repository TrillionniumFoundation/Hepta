"""Exact hosted methods + real SQLite; fixed slot and native protocol data.

Selected AST methods and the two standalone clock modules are read from
the current repository hepta directory. No complete project, compiled image, VM, ELF, Popen or platform SDK
is imported, loaded or invoked by this fixture.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import ast
import importlib.util
from pathlib import Path
import sys
import threading
import types

ROOT = Path(__file__).resolve().parents[2]
CANDIDATE = ROOT / 'hepta'
if __package__:
    from . import _hia_clock_transaction_fixture as base
else:
    import _hia_clock_transaction_fixture as base

SERVICE_METHODS = ['call', '_reference_call', '_budget', '_remaining_ms', '_effect_transaction',
    '_reject_hosted_execution', '_module_object_only', '_scalar_delivery', '_selfhost_execution',
    '_selfhost_shared', '_selfhost_leaf']


class Fixture(base.Fixture):
    def __init__(self, route='reference', *, cached=False):
        super().__init__('reference', cached=cached, share_connection=True)
        self.route = route
        self.real = self.store.db.connection
        self.real.executescript('''
            CREATE TABLE contexts(id TEXT PRIMARY KEY,sha256 TEXT NOT NULL,artifact TEXT NOT NULL,
                created_ns TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE execution_budgets(context_id TEXT PRIMARY KEY,used_native_ns TEXT NOT NULL,owner TEXT);
        ''')
        self.clock_module = self.load('hia_context_clock')
        self.atomic = self.load('hia_context_clock_atomic')
        owner = self
        class DataClock:
            ticks = 5_000_000_000
            wall = 1_700_000_000_000_000_000
            samples = 0
            hook = None
            def sample(clock):
                clock.samples += 1
                if clock.hook is not None:
                    clock.hook(clock.samples)
                return owner.clock_module.ClockSample(owner.clock_module.PROFILE,
                    'fixed-service-composition-domain', clock.ticks, clock.wall)
        self.clock = DataClock()
        self.journal = self.atomic.StoreBoundClockJournal(self.store, self.clock)
        self.coordinator = self.atomic.AtomicClockCoordinator(self.store, self.journal)
        self.anchor = self.clock_module.ContextAnchor.freeze('ctx-control', 'cd' * 32, 100, self.clock.sample())
        self.journal.reserve_pending(self.anchor, '{}')
        self.real.execute("INSERT INTO execution_budgets VALUES('ctx-control','0',NULL)")
        self.journal.make_ready('ctx-control', 'cd' * 32)
        service = self.service
        service.producer = service.scalar_call_execution = None
        service._clock_call_identity = ContextVar('test_hia_clock_call', default=None)
        service._clock_request_binding = ContextVar('test_hia_clock_request', default=None)
        service._clock_effect_scope = ContextVar('test_hia_clock_effect', default=None)
        service._context_clock, service._clock_coordinator = self.journal, self.coordinator
        service.tools['hia_rollback'] = {'inputSchema': {}, 'outputSchema': {}}
        self.effect_hook = None
        self.inner_remaining, self.effect_trace_ranges, self.replay_remaining = [], [], []
        self.consumer_attempts = 0
        service._context = lambda reference: {'ref': reference, 'budget': {'max_total_wall_ms': 100}}
        service._consume_attempt = lambda context: self.consume()
        service._hia_adopt = self.adopt
        service._hia_rollback = self.rollback
        service._replay_verification = self.replay
        self.native = base.FixedAtomicProtocol(service)
        self.protocol = self.native
        values = dict(self.namespace)
        values.update(__package__=self.package, contextmanager=contextmanager, ContextVar=ContextVar,
            os=types.SimpleNamespace(environ={'HEPTA_HIA_AGENT_JOURNAL_MANIFEST': 'fixed-data'} if route == 'native' else {}),
            selected_hosted_scalar_producer=lambda: service.hosted_scalar,
            selected_typed_workspace_producer=lambda: service.typed_workspace,
            selected_complete_pipeline_producer=lambda: service.complete_pipeline_source,
            SELFHOST_SCALAR_SHARED_DELIVERY='fixed-shared-delivery',
            SELFHOST_SCALAR_SHARED_EXECUTION='fixed-shared-execution',
            SELFHOST_SCALAR_LEAF_DELIVERY='fixed-leaf-delivery',
            SELFHOST_SCALAR_LEAF_EXECUTION='fixed-leaf-execution')
        base.selected_nodes(CANDIDATE / 'hia_agent_service.py', SERVICE_METHODS, values)
        service.__class__ = type('ExtractedCompositionService', (base.Service,),
            {name: values[name] for name in SERVICE_METHODS})
        self.public_namespace = values
        producer_module = types.ModuleType(self.package + '.hia_compiler_producer')
        producer_module.selected_compiler_producer = lambda: service.producer
        self.install(producer_module)
        native_values = dict(values, installed_agent_journal=lambda manifest: types.SimpleNamespace(session=lambda: self.native))
        for name in ['NONE', 'CONTINUE', 'LOOKUP', 'RESERVE', 'CACHE', 'REPLAY', 'VERIFY_REPLAY',
                     'ALIAS', 'ATOMIC', 'JOURNAL', 'FINAL', 'REFUSE', 'BOUND', 'COST_WRITE', 'JOURNAL_WRITE']:
            native_values[name] = getattr(base, name)
        base.selected_nodes(CANDIDATE / 'hia_agent_journal_native.py',
            ['_foreign_tool_types', 'call_with_native_journal'], native_values)
        native_module = types.ModuleType(self.package + '.hia_agent_journal_native')
        native_module.call_with_native_journal = native_values['call_with_native_journal']
        self.install(native_module)
        self.native_namespace = native_values
        self.store.db.trace.clear()
        self.clock.samples = 0

    def install(self, module):
        self.modules[module.__name__] = module
        sys.modules[module.__name__] = module

    def load(self, name):
        spec = importlib.util.spec_from_file_location(self.package + '.' + name, CANDIDATE / (name + '.py'))
        module = importlib.util.module_from_spec(spec)
        self.install(module)
        spec.loader.exec_module(module)
        return module

    def consume(self):
        self.consumer_attempts += 1

    def adopt(self, arguments):
        self.service.effects += 1
        start = len(self.store.db.trace)
        assert self.store.db.in_transaction
        context = self.service._context(arguments['context'])
        self.inner_remaining.append(self.service._remaining_ms(context))
        self.real.execute("UPDATE slots SET epoch=epoch+1 WHERE name='controlled-slot'")
        if self.effect_hook is not None:
            self.effect_hook()
        self.inner_remaining.append(self.service._remaining_ms(context))
        self.effect_trace_ranges.append((start, len(self.store.db.trace)))
        return {'target_slot': 'controlled-slot', 'epoch': 1}

    def rollback(self, arguments):
        self.service.effects += 1
        assert self.store.db.in_transaction
        self.real.execute("UPDATE slots SET epoch=epoch+1 WHERE name='controlled-slot'")
        return {'target_slot': 'controlled-slot', 'epoch': 1, 'rollback': True}

    def replay(self, response, arguments):
        self.service.proof_checks += 1
        assert not self.store.db.in_transaction
        self.replay_remaining.append(self.service._remaining_ms(self.service._context(arguments['context'])))

    def call(self):
        return self.service.call(self.tool, self.arguments)

    def select_tool(self, tool):
        self.tool = tool
        self.binding_digest = base.digest(self.service._journal_request_binding(tool, self.arguments))
        self.key = base.digest({'tool': tool, 'key': self.arguments['request_key']})

    def atomic_row(self):
        with base.sqlite3.connect(self.path, isolation_level=None) as connection:
            connection.row_factory = base.sqlite3.Row
            row = connection.execute('SELECT * FROM context_clock_atomic_scopes WHERE request_key=?', (self.key,)).fetchone()
            return dict(row) if row is not None else None

    def observation_count(self):
        with base.sqlite3.connect(self.path, isolation_level=None) as connection:
            return connection.execute('SELECT COUNT(*) FROM context_clock_observations').fetchone()[0]

    def tokens(self):
        return tuple(value.get() for value in (self.service._clock_call_identity,
            self.service._clock_request_binding, self.service._clock_effect_scope))

    def profile(self, name):
        if name == 'module':
            self.service.producer = types.SimpleNamespace(object_only_runtime=True, native_core_admission=False)
        elif name in {'complete', 'typed', 'hosted'}:
            selector = types.SimpleNamespace(check_selection=lambda: None)
            setattr(self.service, {'complete': 'complete_pipeline_source', 'typed': 'typed_workspace',
                                 'hosted': 'hosted_scalar'}[name], selector)
        elif name in {'shared', 'leaf'}:
            self.service.producer = types.SimpleNamespace(delivery_profile='fixed-' + name + '-delivery',
                execution_profile='not-execution', native_core_admission=False)
        else:
            raise AssertionError(name)


def close(fixture):
    fixture.close()
