"""Durable owned-slot lease regression tests on the current Hepta checkout.

The crash/concurrency fixtures use real AgentStore SQLite transactions and real
process death. Their user-kernel result is deliberately simulated. An explicit
HEPTA_OWNED_LEASE_TEST_NATIVE_MANIFEST selects a real admitted native slot-ledger
image for those same tests. A separate test compiles and invokes an actual HIA
u8 function through the ordinary service, proof/evaluation and adoption flow.
No live installation, existing state directory or external working tree is used.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
from pathlib import Path
import platform
import selectors
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, AgentStore, wire
from hepta.hia_owned_leases import OwnedSlotLeases
ARTIFACT = {'id': 'qualification-fixture', 'sha256': '0' * 64, 'uri': 'fixture://not-an-admitted-image'}
BINDING = {'fixture': 'owned-slot-lease-regression', 'protocol_revision': 1}
_selected_manifest = os.environ.get('HEPTA_OWNED_LEASE_TEST_NATIVE_MANIFEST')
NATIVE_LEDGER_MANIFEST = Path(_selected_manifest).resolve(strict=True) if _selected_manifest else None
_selected_transition = os.environ.get('HEPTA_OWNED_LEASE_TEST_TRANSITION_MANIFEST')
NATIVE_TRANSITION_MANIFEST = Path(_selected_transition).resolve(strict=True) if _selected_transition else None
_CHILDREN = []

def persist(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('wb') as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2).encode() + b'\n')
        stream.flush()
        os.fsync(stream.fileno())

def append(path, value):
    with Path(path).open('ab', buffering=0) as stream:
        stream.write(json.dumps(value, sort_keys=True).encode() + b'\n')
        os.fsync(stream.fileno())

def event(phase):
    print(json.dumps({'phase': phase, 'pid': os.getpid()}), flush=True)

class FixtureService(HIAAgentService):

    def __init__(self, state):
        self._macos = None
        self.store = AgentStore(state)
        self.producer = self.complete_pipeline_source = self.typed_workspace = self.hosted_scalar = None
        self.module_selfhost = None
        self.scalar_call_execution = self._slot_ledger = self._candidate_budget = None
        self.identities = {'qualification': 'owned-lease-lifecycle-fixture'}
        if NATIVE_LEDGER_MANIFEST is not None:
            from hepta.hia_slot_ledger_native import NativeSlotLedgerStore, selected_slot_ledger
            image = selected_slot_ledger()
            if not image is not None:
                raise AssertionError('qualification condition failed')
            self._slot_ledger = NativeSlotLedgerStore(self.store, image)
        self.behavior = 'return'
        self.count_file = Path(state) / 'native_fixture_calls.jsonl'

    def _native(self, artifact):
        if not artifact == ARTIFACT:
            raise AssertionError('qualification condition failed')
        return (b'not executable', {}, None)

    def _check_journal_replay_identity(self):
        if not self.identities == {'qualification': 'owned-lease-lifecycle-fixture'}:
            raise AssertionError('qualification condition failed')

    def _invoke_lease_body(self, lease, function, arguments):
        lease = self._lease(lease)
        append(self.count_file, {'lease_id': lease['id'], 'function': function, 'pid': os.getpid()})
        if self.behavior == 'pause':
            event('invocation_pending_native_enter')
            signal.pause()
        if self.behavior == 'raise':
            raise RuntimeError('fixture native execution raised without a terminal receipt')
        if self.behavior == 'unconfirmed':
            return {'termination_confirmed': False, 'artifact': lease['artifact'], 'generation': lease['generation']}
        if self.behavior == 'slow':
            time.sleep(0.02)
        return {'status': 'returned', 'values': [17], 'termination_confirmed': True, 'artifact': lease['artifact'], 'generation': lease['generation']}

def setup(state):
    service = FixtureService(state)
    with service.store.transaction():
        service.store.db.execute("INSERT OR IGNORE INTO slots VALUES ('qualified-slot','fixture-context','1','1','fixture-abi')")
        service.store.db.execute("INSERT OR IGNORE INTO versions VALUES ('qualified-slot','1',?)", (wire(ARTIFACT).decode(),))
    owner = service.owned_slot_leases('runtime-session', BINDING)
    return (service, owner)

def acquire(owner, key='a', **overrides):
    return owner.acquire(key, 'qualified-slot', **{'expected_generation': '1', 'expected_artifact': ARTIFACT, **overrides})

def count(service):
    return {'official': service.store.db.execute('SELECT COUNT(*) FROM leases').fetchone()[0], 'active': service.store.db.execute('SELECT COUNT(*) FROM leases WHERE active=1').fetchone()[0], 'owned': service.store.db.execute('SELECT COUNT(*) FROM hia_owned_leases_v1').fetchone()[0], 'pending': service.store.db.execute("SELECT COUNT(*) FROM hia_owned_lease_calls_v1 WHERE state='pending'").fetchone()[0], 'native_fixture_calls': len(service.count_file.read_text().splitlines()) if service.count_file.exists() else 0}

def rejected(code, function):
    try:
        function()
    except AgentRejected as error:
        if not error.code == code:
            raise AssertionError((code, error.code))
        return
    raise AssertionError('expected refusal: ' + code)

def child_lifecycle(mode, state):
    service, owner = setup(state)
    if mode == 'before_owner_insert':
        receiver = service if service._slot_ledger is None else service._slot_ledger
        method = '_reference_slot_acquire' if service._slot_ledger is None else 'acquire'
        original = getattr(receiver, method)

        def paused(target_slot, *arguments):
            lease = original(target_slot, *arguments)
            event('official_insert_before_owner_insert')
            signal.pause()
            return lease
        setattr(receiver, method, paused)
    elif mode == 'before_commit':

        def trace(statement):
            if statement == 'COMMIT':
                event('both_inserts_before_commit')
                signal.pause()
        service.store.db.set_trace_callback(trace)
    elif mode == 'after_commit':
        original = service.store.transaction

        @contextmanager
        def paused_commit():
            with original():
                yield
            event('committed_before_caller_return')
            signal.pause()
        service.store.transaction = paused_commit
    elif mode == 'concurrent':
        event('ready')
        if not sys.stdin.readline().strip() == 'go':
            raise AssertionError('qualification condition failed')
    elif mode == 'unknown_invoke':
        service.behavior = 'pause'
        owner.invoke('a', 'call-unknown', 'fixture', [])
        raise AssertionError('unreachable while paused')
    lease = acquire(owner)
    print(json.dumps({'lease': lease, 'pid': os.getpid()}), flush=True)
    service.close()

def spawn(mode, state, **kwargs):
    command = [sys.executable, '-B', str(Path(__file__).resolve()), '--child', mode, '--state', str(state)]
    if NATIVE_LEDGER_MANIFEST is not None:
        command.extend(['--native-ledger-manifest', str(NATIVE_LEDGER_MANIFEST)])
    if NATIVE_TRANSITION_MANIFEST is not None:
        command.extend(['--native-transition-manifest', str(NATIVE_TRANSITION_MANIFEST)])
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, **kwargs)
    _CHILDREN.append(process)
    return process

def read_event(process, timeout=8):
    with selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        if not selector.select(timeout):
            process.kill()
            raise AssertionError('child did not reach qualification window')
        line = process.stdout.readline()
    if not line:
        raise AssertionError('child exited early: ' + process.stderr.read().decode())
    return json.loads(line)

def test_crash_windows(root):
    evidence = []
    for mode in ('before_owner_insert', 'before_commit', 'after_commit'):
        state = root / mode
        service, owner = setup(state)
        service.close()
        child = spawn(mode, state)
        observed = read_event(child)
        child.kill()
        code = child.wait(timeout=8)
        stderr = child.stderr.read().decode()
        if not code == -signal.SIGKILL:
            raise AssertionError('qualification condition failed')
        service, owner = setup(state)
        rows = count(service)
        if mode == 'after_commit':
            recovered = owner.lookup('a')
            if not rows['official'] == rows['owned'] == rows['active'] == 1:
                raise AssertionError('qualification condition failed')
            if not acquire(owner)['id'] == recovered['lease']['id']:
                raise AssertionError('qualification condition failed')
            if not owner.close()['closed'] is True:
                raise AssertionError('qualification condition failed')
        elif not rows['official'] == rows['owned'] == rows['active'] == 0:
            raise AssertionError('qualification condition failed')
        service.close()
        evidence.append({'window': mode, 'event': observed, 'exit_code': code, 'rows_after_kill': rows, 'stderr': stderr})
    return evidence

def test_concurrent_acquisition(root):
    evidence = []
    for repeat in range(3):
        state = root / str(repeat)
        service, _owner = setup(state)
        service.close()
        children = [spawn('concurrent', state) for _ in range(6)]
        try:
            for child in children:
                if not read_event(child)['phase'] == 'ready':
                    raise AssertionError('qualification condition failed')
            for child in children:
                child.stdin.write(b'go\n')
                child.stdin.flush()
            replies = [read_event(child) for child in children]
            for child in children:
                if not child.wait(timeout=8) == 0:
                    raise AssertionError(child.stderr.read().decode())
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=8)
        if not len({reply['lease']['id'] for reply in replies}) == 1:
            raise AssertionError('qualification condition failed')
        service, owner = setup(state)
        rows = count(service)
        if not rows['official'] == rows['owned'] == rows['active'] == 1:
            raise AssertionError('qualification condition failed')
        if not owner.close()['closed'] is True:
            raise AssertionError('qualification condition failed')
        service.close()
        evidence.append({'processes': 6, 'repeat': repeat, 'rows': rows, 'lease_ids': [r['lease']['id'] for r in replies]})
    return evidence

def test_unknown_invocation(root):
    service, owner = setup(root)
    a = acquire(owner, 'a')
    acquire(owner, 'safe-b')
    service.close()
    child = spawn('unknown_invoke', root)
    observed = read_event(child)
    child.kill()
    if not child.wait(timeout=8) == -signal.SIGKILL:
        raise AssertionError('qualification condition failed')
    service, owner = setup(root)
    if not owner.lookup('a')['pending_invocations'] == ['call-unknown']:
        raise AssertionError('qualification condition failed')
    rejected('E_HIA_OWNED_INVOCATION_UNKNOWN', lambda: owner.invoke('a', 'call-unknown', 'fixture', []))
    rejected('E_HIA_OWNED_INVOCATION_UNKNOWN', lambda: owner.invoke('a', 'new-call', 'fixture', []))
    rejected('E_HIA_OWNED_INVOCATION_UNKNOWN', lambda: owner.release('a'))
    rejected('E_HIA_OWNED_LEASE_REQUIRED', lambda: service.release_slot(a))
    rejected('E_HIA_OWNED_LEASE_REQUIRED', lambda: service.invoke_lease(a, 'fixture', []))
    closed = owner.close()
    if not (closed['closed'] is False and closed['active'] == ['a'] and (closed['released'] == ['safe-b'])):
        raise AssertionError('qualification condition failed')
    if not owner.close()['active'] == ['a']:
        raise AssertionError('qualification condition failed')
    rows = count(service)
    if not rows['active'] == rows['pending'] == rows['native_fixture_calls'] == 1:
        raise AssertionError('qualification condition failed')
    service.close()
    return {'kill_event': observed, 'rows': rows, 'close': closed}

def test_terminal_replay_and_refusals(root):
    service, owner = setup(root)
    rejected('E_HIA_OWNED_LEASE_GENERATION', lambda: acquire(owner, 'bad-generation', expected_generation='2'))
    if not count(service)['official'] == 0:
        raise AssertionError('qualification condition failed')
    first = acquire(owner)
    rejected('E_HIA_OWNED_LEASE_CONFLICT', lambda: acquire(owner, expected_generation='2'))
    rejected('E_HIA_OWNED_LEASE_BINDING', lambda: service.owned_slot_leases('runtime-session', {'fixture': 'changed'}))
    if not acquire(owner) == first:
        raise AssertionError('qualification condition failed')
    service.behavior = 'slow'
    with ThreadPoolExecutor(max_workers=6) as executor:
        replies = list(executor.map(lambda _i: owner.invoke('a', 'one-call', 'fixture', [1]), range(6)))
    if not all((reply == replies[0] for reply in replies)):
        raise AssertionError('qualification condition failed')
    if not count(service)['native_fixture_calls'] == 1:
        raise AssertionError('qualification condition failed')
    rejected('E_HIA_OWNED_LEASE_CONFLICT', lambda: owner.invoke('a', 'one-call', 'fixture', [2]))
    if not owner.release('a') == owner.release('a'):
        raise AssertionError('qualification condition failed')
    if not owner.invoke('a', 'one-call', 'fixture', [1]) == replies[0]:
        raise AssertionError('qualification condition failed')
    if not (owner.close()['closed'] is True and owner.close()['closed'] is True):
        raise AssertionError('qualification condition failed')
    rejected('E_HIA_OWNED_LEASE_CLOSED', lambda: acquire(owner, 'new'))
    rows = count(service)
    service.close()
    service, owner = setup(root)
    if not owner.close()['closed'] is True:
        raise AssertionError('qualification condition failed')
    if not owner.invoke('a', 'one-call', 'fixture', [1]) == replies[0]:
        raise AssertionError('qualification condition failed')
    legacy = service.acquire_slot('qualified-slot')
    if not service.invoke_lease(legacy, 'fixture', [])['termination_confirmed'] is True:
        raise AssertionError('qualification condition failed')
    if not service.release_slot(legacy)['released'] is True:
        raise AssertionError('qualification condition failed')
    service.close()
    return {'threaded_replays': 6, 'before_legacy_compatibility_check': rows, 'generation_mismatch_rolled_back': True, 'closed_session_replay_read_only': True}

def test_unknown_return_and_exception(root):
    evidence = []
    for mode in ('raise', 'unconfirmed'):
        service, owner = setup(root / mode)
        acquire(owner)
        service.behavior = mode
        try:
            owner.invoke('a', 'call', 'fixture', [])
        except (RuntimeError, AgentRejected):
            pass
        else:
            raise AssertionError('unknown invocation returned a successful result')
        rejected('E_HIA_OWNED_INVOCATION_UNKNOWN', lambda: owner.release('a'))
        rows = count(service)
        if not rows['pending'] == rows['active'] == rows['native_fixture_calls'] == 1:
            raise AssertionError('qualification condition failed')
        service.close()
        evidence.append({'mode': mode, 'rows': rows})
    return evidence

class OwnedSlotLeaseTestBase(unittest.TestCase):

    def setUp(self):
        self.environment = patch.dict(os.environ)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        for name in tuple(os.environ):
            if name.startswith('HEPTA_'):
                del os.environ[name]
        if NATIVE_LEDGER_MANIFEST is not None:
            os.environ['HEPTA_HIA_SLOT_LEDGER_MANIFEST'] = str(NATIVE_LEDGER_MANIFEST)
        if NATIVE_TRANSITION_MANIFEST is not None:
            os.environ['HEPTA_HIA_OWNED_LEASE_TRANSITION_MANIFEST'] = str(NATIVE_TRANSITION_MANIFEST)
        self.temporary = tempfile.TemporaryDirectory(prefix='hepta-owned-leases-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.addCleanup(self._close_children)

    @staticmethod
    def _close_children():
        while _CHILDREN:
            process = _CHILDREN.pop()
            if process.poll() is None:
                process.kill()
            process.wait(timeout=8)
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream is not None:
                    stream.close()

@unittest.skipUnless(os.name == 'posix' and hasattr(signal, 'SIGKILL'), 'requires POSIX process death and private SQLite journals')
class OwnedSlotLeaseTests(OwnedSlotLeaseTestBase):

    def test_sigkill_before_and_after_acquisition_commit(self):
        test_crash_windows(self.root / 'crash')

    def test_six_process_acquisition_idempotency(self):
        test_concurrent_acquisition(self.root / 'concurrent')

    def test_unknown_native_attempt_is_not_replayed_or_released(self):
        test_unknown_invocation(self.root / 'unknown')

    def test_confirmed_replay_conflicts_and_idempotent_close(self):
        test_terminal_replay_and_refusals(self.root / 'confirmed')

    def test_exception_or_unconfirmed_result_retains_lease(self):
        test_unknown_return_and_exception(self.root / 'unconfirmed')

    def test_mutation_commit_rechecks_its_original_tool_authority(self):
        from hepta.hia_linux_owned_profile import TOOL
        service, _owner = setup(self.root / 'mutation-authority')
        authorized = []

        class Selection:
            owner = 'runtime-session'

            def session_binding(self):
                return BINDING

            def authorize(self, operation):
                authorized.append(operation)
                if operation != TOOL:
                    raise AssertionError('mutation requested observation authority')

        try:
            with patch.object(service, '_linux_owned_sdk_selection',
                              return_value=Selection()):
                owner = OwnedSlotLeases(service, 'runtime-session', BINDING)
                acquire(owner, 'a')
                self.assertTrue(owner.release('a')['released'])
                self.assertTrue(owner.close()['closed'])
            self.assertTrue(authorized)
            self.assertEqual(set(authorized), {TOOL})
            self.assertEqual((count(service)['active'], count(service)['owned']), (0, 1))
        finally:
            service.close()

    def test_revoked_mutation_authority_rolls_back_the_original_acquisition(self):
        from hepta.hia_linux_owned_profile import TOOL
        service, owner = setup(self.root / 'revoked-mutation-authority')
        authorized = [True]

        class Selection:
            owner = 'runtime-session'

            def session_binding(self):
                return BINDING

            def authorize(self, operation):
                if operation != TOOL:
                    raise AssertionError('mutation requested observation authority')
                if not authorized[0]:
                    raise RuntimeError('mutation authority revoked before commit')

        receiver = service._slot_ledger if service._slot_ledger is not None else service
        method = 'acquire' if service._slot_ledger is not None else '_reference_slot_acquire'
        original = getattr(receiver, method)

        def acquire_then_revoke(*args, **kwargs):
            lease = original(*args, **kwargs)
            authorized[0] = False
            return lease

        try:
            with patch.object(service, '_linux_owned_sdk_selection',
                              return_value=Selection()):
                with patch.object(receiver, method, side_effect=acquire_then_revoke):
                    with self.assertRaisesRegex(RuntimeError, 'authority revoked'):
                        acquire(owner, 'a')
                rows = count(service)
                self.assertEqual((rows['official'], rows['owned'], rows['active']), (0, 0, 0))
                self.assertFalse(service.store.db.in_transaction)
                authorized[0] = True
                acquire(owner, 'a')
                self.assertTrue(owner.close()['closed'])
            self.assertEqual((count(service)['active'], count(service)['owned']), (0, 1))
        finally:
            service.close()

    @staticmethod
    def _recovery_plan(*keys):
        return {key: {'target_slot': 'qualified-slot', 'expected_generation': '1',
                      'expected_artifact': dict(ARTIFACT)} for key in keys}

    @contextmanager
    def _read_only_journal(self, service):
        before = tuple(service.store.db.iterdump())
        statements = []
        service.store.db.set_trace_callback(statements.append)
        try:
            yield statements
        finally:
            service.store.db.set_trace_callback(None)
            self.assertEqual(tuple(service.store.db.iterdump()), before)
            self.assertFalse(service.store.db.in_transaction)
            self.assertTrue(all(statement.lstrip().upper().startswith(
                ('SELECT', 'BEGIN', 'COMMIT', 'ROLLBACK')) for statement in statements),
                statements)

    def test_observe_missing_owner_does_not_create_schema_or_closed_success(self):
        service = FixtureService(self.root / 'observe-missing')
        try:
            with self._read_only_journal(service), patch.object(
                    OwnedSlotLeases, '__init__', side_effect=AssertionError('observation called constructor')):
                observed = OwnedSlotLeases.observe(service, 'missing-session', BINDING)
            self.assertEqual(observed, {
                'owner': 'missing-session', 'exists': False, 'state': 'missing',
                'closed': False, 'leases': [], 'pending_invocations': [],
                'completed_invocations': 0, 'read_only': True,
                'native_execution_performed': False})
            self.assertFalse(service.count_file.exists())
            self.assertEqual(service.store.db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'hia_owned_%'"
            ).fetchall(), [])
        finally:
            service.close()

    def test_close_existing_missing_owner_refuses_without_initialization(self):
        service, _other = setup(self.root / 'close-missing')
        try:
            with self._read_only_journal(service), patch.object(
                    OwnedSlotLeases, '__init__', side_effect=AssertionError('recovery called constructor')):
                with self.assertRaises(AgentRejected) as caught:
                    OwnedSlotLeases.close_existing(service, 'missing-session', BINDING,
                                                    expected_acquisitions={})
                self.assertEqual(caught.exception.code, 'E_HIA_OWNED_LEASE_BINDING')
                observed = OwnedSlotLeases.observe(service, 'missing-session', BINDING)
            self.assertFalse(observed['exists'])
            self.assertFalse(observed['closed'])
            self.assertEqual(observed['state'], 'missing')
            self.assertEqual(count(service)['owned'], 0)
            self.assertFalse(service.count_file.exists())
        finally:
            service.close()

    def test_observe_and_close_existing_reject_changed_binding_before_mutation(self):
        service, owner = setup(self.root / 'wrong-binding')
        acquire(owner, 'a')
        changed = {**BINDING, 'protocol_revision': 2}
        try:
            operations = (
                lambda: OwnedSlotLeases.observe(service, 'runtime-session', changed),
                lambda: OwnedSlotLeases.close_existing(service, 'runtime-session', changed,
                                                       expected_acquisitions=self._recovery_plan('a')))
            for number, operation in enumerate(operations):
                with self.subTest(operation=number), self._read_only_journal(service):
                    with self.assertRaises(AgentRejected) as caught:
                        operation()
                    self.assertEqual(caught.exception.code, 'E_HIA_OWNED_LEASE_BINDING')
            with self._read_only_journal(service):
                observed = OwnedSlotLeases.observe(service, 'runtime-session', BINDING)
            self.assertEqual((observed['state'], observed['closed']), ('open', False))
            self.assertEqual([row['state'] for row in observed['leases']], ['active'])
            self.assertEqual(count(service)['active'], 1)
            self.assertEqual(count(service)['native_fixture_calls'], 0)
            self.assertTrue(owner.close()['closed'])
        finally:
            service.close()

    def test_close_existing_checks_all_frozen_acquisitions_before_fencing(self):
        service, owner = setup(self.root / 'close-plan')
        acquire(owner, 'a')
        acquire(owner, 'b')
        plans = [{}, self._recovery_plan('a')]
        for field, value in (('target_slot', 'another-slot'),
                             ('expected_generation', '2'),
                             ('expected_artifact', {**ARTIFACT, 'sha256': '1' * 64})):
            plan = self._recovery_plan('a', 'b')
            plan['a'][field] = value
            plans.append(plan)
        receiver = service._slot_ledger if service._slot_ledger is not None else service
        release_method = 'release' if service._slot_ledger is not None else '_reference_slot_release'
        try:
            with patch.object(receiver, release_method,
                              side_effect=AssertionError('invalid plan reached a lease release')):
                for number, plan in enumerate(plans):
                    with self.subTest(plan=number), self._read_only_journal(service):
                        with self.assertRaises(AgentRejected) as caught:
                            OwnedSlotLeases.close_existing(service, 'runtime-session', BINDING,
                                                           expected_acquisitions=plan)
                        self.assertEqual(caught.exception.code, 'E_HIA_OWNED_LEASE_BINDING')
                with self._read_only_journal(service):
                    with self.assertRaises(AgentRejected) as caught:
                        OwnedSlotLeases.close_existing(service, 'runtime-session', BINDING,
                                                       expected_acquisitions={'a': {}})
                    self.assertEqual(caught.exception.code, 'E_HIA_OWNED_LEASE_ARGUMENT')
            observed = OwnedSlotLeases.observe(service, 'runtime-session', BINDING)
            self.assertEqual(observed['state'], 'open')
            self.assertEqual([row['state'] for row in observed['leases']], ['active', 'active'])
            self.assertEqual(count(service)['native_fixture_calls'], 0)
            self.assertTrue(owner.close()['closed'])
        finally:
            service.close()

    def test_close_existing_retains_unknown_call_and_releases_other_safe_lease(self):
        state = self.root / 'recover-unknown'
        service, owner = setup(state)
        try:
            acquire(owner, 'a')
            acquire(owner, 'safe-b')
            service.behavior = 'raise'
            with self.assertRaisesRegex(RuntimeError, 'without a terminal receipt'):
                owner.invoke('a', 'call-unknown', 'fixture', [])
            self.assertEqual(count(service)['native_fixture_calls'], 1)
        finally:
            service.close()
        service = FixtureService(state)
        try:
            with self._read_only_journal(service):
                before = OwnedSlotLeases.observe(service, 'runtime-session', BINDING)
            self.assertEqual(before['pending_invocations'],
                             [{'request_id': 'call-unknown', 'acquire_request_id': 'a'}])
            with patch.object(OwnedSlotLeases, '__init__',
                              side_effect=AssertionError('recovery called constructor')):
                closed = OwnedSlotLeases.close_existing(service, 'runtime-session', BINDING,
                    expected_acquisitions=self._recovery_plan('a', 'safe-b'))
            self.assertEqual(closed, {
                'owner': 'runtime-session', 'closed': False, 'state': 'closing',
                'released': ['safe-b'], 'active': ['a'],
                'blocked': [{'request_id': 'a', 'code': 'E_HIA_OWNED_INVOCATION_UNKNOWN'}]})
            with self._read_only_journal(service):
                after = OwnedSlotLeases.observe(service, 'runtime-session', BINDING)
            self.assertEqual(after['pending_invocations'], before['pending_invocations'])
            self.assertEqual((after['state'], after['closed']), ('closing', False))
            self.assertEqual([(row['request_id'], row['state']) for row in after['leases']],
                             [('a', 'active'), ('safe-b', 'released')])
            again = OwnedSlotLeases.close_existing(service, 'runtime-session', BINDING,
                expected_acquisitions=self._recovery_plan('a', 'safe-b'))
            self.assertFalse(again['closed'])
            self.assertEqual((again['active'], again['released']), (['a'], []))
            rows = count(service)
            self.assertEqual((rows['active'], rows['pending'], rows['native_fixture_calls']), (1, 1, 1))
        finally:
            service.close()

    def test_close_existing_recovers_safe_leases_after_restart_without_constructor(self):
        state = self.root / 'recover-confirmed'
        service, owner = setup(state)
        try:
            acquire(owner, 'a')
            acquire(owner, 'b')
            result = owner.invoke('a', 'confirmed-call', 'fixture', [1])
            self.assertTrue(result['termination_confirmed'])
            self.assertEqual(count(service)['native_fixture_calls'], 1)
        finally:
            service.close()
        service = FixtureService(state)
        try:
            with self._read_only_journal(service):
                observed = OwnedSlotLeases.observe(service, 'runtime-session', BINDING)
            self.assertEqual((observed['state'], observed['completed_invocations']), ('open', 1))
            self.assertEqual(observed['pending_invocations'], [])
            with patch.object(OwnedSlotLeases, '__init__',
                              side_effect=AssertionError('recovery called constructor')):
                closed = OwnedSlotLeases.close_existing(service, 'runtime-session', BINDING,
                    expected_acquisitions=self._recovery_plan('a', 'b', 'planned-but-not-acquired'))
            self.assertEqual(closed, {
                'owner': 'runtime-session', 'closed': True, 'state': 'closed',
                'released': ['a', 'b'], 'active': [], 'blocked': []})
            with self._read_only_journal(service):
                terminal = OwnedSlotLeases.observe(service, 'runtime-session', BINDING)
            self.assertTrue(terminal['closed'])
            self.assertEqual(terminal['completed_invocations'], 1)
            self.assertEqual([row['request_id'] for row in terminal['leases']], ['a', 'b'])
            self.assertTrue(all(row['state'] == 'released' and row['release_result']['released']
                                and row['release_result']['generation'] == '1'
                                for row in terminal['leases']))
            again = OwnedSlotLeases.close_existing(service, 'runtime-session', BINDING,
                expected_acquisitions=self._recovery_plan('a', 'b'))
            self.assertEqual(again, {**closed, 'released': []})
            rows = count(service)
            self.assertEqual((rows['active'], rows['owned'], rows['native_fixture_calls']), (0, 2, 1))
        finally:
            service.close()

    def test_observe_and_close_existing_keep_macos_profile_outside_owned_journal(self):
        service = FixtureService(self.root / 'mac-recovery-boundary')
        service._macos = object()
        try:
            operations = (
                lambda: OwnedSlotLeases.observe(service, 'mac-owner', BINDING),
                lambda: OwnedSlotLeases.close_existing(service, 'mac-owner', BINDING,
                                                       expected_acquisitions={}))
            for number, operation in enumerate(operations):
                with self.subTest(operation=number), self._read_only_journal(service) as statements:
                    with self.assertRaises(AgentRejected) as caught:
                        operation()
                    self.assertEqual(caught.exception.code, 'E_HIA_EXECUTION_PROFILE')
                self.assertEqual(statements, [])
            self.assertFalse(service.count_file.exists())
        finally:
            service._macos = None
            service.close()

@unittest.skipUnless(sys.platform.startswith('linux') and platform.machine() == 'x86_64' and shutil.which('cc'), 'actual HIA native execution requires Linux x86-64 and cc')
class ActualNativeOwnedSlotLeaseTests(OwnedSlotLeaseTestBase):

    def test_compile_adopt_invoke_replay_release_and_restart(self):
        from tools.hia_agent_native_qualification import ToolClient, Session, add_program, exhaustive_u8_workload
        service = None
        try:
            service = HIAAgentService(self.root / 'state', artifact_roots=(str(self.root),))
            self.assertEqual(service._slot_ledger is not None, NATIVE_LEDGER_MANIFEST is not None)
            session = Session(ToolClient(service.call, validate=False), prefix='owned-lease-test')
            session.freeze(exhaustive_u8_workload(), budget={'max_candidates': 4, 'max_total_wall_ms': 60000})
            candidate = session.import_program(add_program(optimized=True))
            checked = session.verify(candidate)
            build = session.emit(candidate, receipts=[checked['verification_receipt']])
            encoded = session.encoding(candidate, build)
            receipts = [checked['verification_receipt'], encoded['verification_receipt']]
            evaluated = session.evaluate(build, build, receipts=receipts)
            self.assertTrue(evaluated['planned_workload_complete'])
            self.assertTrue(evaluated['termination_confirmed'])
            self.assertEqual(evaluated['outcome'], 'unchanged')
            adopted = session.client.result('hia_adopt', session.arguments(target_slot='owned-lease-test/slot', expected_current={'generation': '0', 'epoch': '0'}, candidate_artifact=build['native_artifact'], evaluation_receipt=evaluated['evaluation_receipt'], verification_receipts=receipts))
            binding = {'purpose': 'actual-native-lease-test', 'program': candidate, 'artifact': build['native_artifact'], 'adoption': adopted['current']}
            owner = service.owned_slot_leases('native-session', binding)
            owner.acquire('transform', adopted['target_slot'], expected_generation=adopted['current']['generation'], expected_artifact=adopted['active_artifact'])
            calls = []
            original = service._invoke_lease_body

            def observed(*args, **kwargs):
                calls.append(args[0]['id'])
                return original(*args, **kwargs)
            service._invoke_lease_body = observed
            first = owner.invoke('transform', 'call', 'transform', [10])
            self.assertEqual(first['status'], 'returned')
            self.assertEqual(first['values'], [17])
            self.assertIs(first['termination_confirmed'], True)
            self.assertEqual(owner.invoke('transform', 'call', 'transform', [10]), first)
            self.assertEqual(len(calls), 1)
            boundary = owner.invoke('transform', 'boundary', 'transform', [255])
            self.assertEqual(boundary['values'], [6])
            self.assertEqual(len(calls), 2)
            released = owner.release('transform')
            self.assertTrue(released['released'])
            self.assertEqual(owner.release('transform'), released)
            self.assertTrue(owner.close()['closed'])
            self.assertTrue(owner.close()['closed'])
            self.assertEqual(service.store.db.execute('SELECT COUNT(*) FROM leases WHERE active=1').fetchone()[0], 0)
            service.close()
            service = None
            service = HIAAgentService(self.root / 'state', artifact_roots=(str(self.root),))
            restored = service.owned_slot_leases('native-session', binding)
            self.assertEqual(restored.invoke('transform', 'call', 'transform', [10]), first)
            self.assertTrue(restored.close()['closed'])
        finally:
            if service is not None:
                service.close()

class OwnedSlotLeaseProfileBoundaryTests(OwnedSlotLeaseTestBase):

    def test_macos_selection_refuses_before_owner_journal_changes(self):
        from hepta.hia_owned_leases import OwnedSlotLeases
        for direct in (False, True):
            with self.subTest(direct_constructor=direct):
                service = FixtureService(self.root / ("direct" if direct else "service"))
                # The selected Mac adapter is an object, not a persistent dict
                # lease. Exercise this service-mode boundary without claiming
                # a Darwin native invocation in a source control.
                service._macos = object()
                before = tuple(service.store.db.iterdump())
                statements = []
                service.store.db.set_trace_callback(statements.append)
                code = None
                try:
                    try:
                        if direct:
                            OwnedSlotLeases(service, "mac-owner", BINDING)
                        else:
                            service.owned_slot_leases("mac-owner", BINDING)
                    except AgentRejected as error:
                        code = error.code
                    after = tuple(service.store.db.iterdump())
                finally:
                    service.store.db.set_trace_callback(None)
                    service._macos = None
                    service.close()
                self.assertEqual(code, "E_HIA_EXECUTION_PROFILE")
                self.assertEqual(after, before)
                writes = [s for s in statements if s.lstrip().upper().startswith(
                    ("BEGIN", "COMMIT", "CREATE", "INSERT", "UPDATE", "DELETE", "REPLACE"))]
                self.assertEqual(writes, [])

if __name__ == '__main__':
    if '--child' in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument('--child', required=True)
        parser.add_argument('--state', required=True)
        parser.add_argument('--native-ledger-manifest')
        parser.add_argument('--native-transition-manifest')
        args = parser.parse_args()
        for name in tuple(os.environ):
            if name.startswith('HEPTA_'):
                del os.environ[name]
        if args.native_ledger_manifest:
            NATIVE_LEDGER_MANIFEST = Path(args.native_ledger_manifest).resolve(strict=True)
            os.environ['HEPTA_HIA_SLOT_LEDGER_MANIFEST'] = str(NATIVE_LEDGER_MANIFEST)
        if args.native_transition_manifest:
            NATIVE_TRANSITION_MANIFEST = Path(args.native_transition_manifest).resolve(strict=True)
            os.environ['HEPTA_HIA_OWNED_LEASE_TRANSITION_MANIFEST'] = str(NATIVE_TRANSITION_MANIFEST)
        child_lifecycle(args.child, args.state)
    else:
        unittest.main()
