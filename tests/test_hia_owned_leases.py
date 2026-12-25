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
ARTIFACT = {'id': 'qualification-fixture', 'sha256': '0' * 64, 'uri': 'fixture://not-an-admitted-image'}
BINDING = {'fixture': 'owned-slot-lease-regression', 'protocol_revision': 1}
_selected_manifest = os.environ.get('HEPTA_OWNED_LEASE_TEST_NATIVE_MANIFEST')
NATIVE_LEDGER_MANIFEST = Path(_selected_manifest).resolve(strict=True) if _selected_manifest else None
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
        self.store = AgentStore(state)
        self.producer = self.complete_pipeline_source = self.typed_workspace = self.hosted_scalar = None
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


class OwnedExistingClosePlanTests(OwnedSlotLeaseTestBase):

    @staticmethod
    def snapshot(service):
        return {'sql': tuple(service.store.db.iterdump()),
                'total_changes': service.store.db.total_changes,
                'counts': count(service)}

    @staticmethod
    def observe_releases(service):
        receiver = service if service._slot_ledger is None else service._slot_ledger
        method = '_reference_slot_release' if service._slot_ledger is None else 'release'
        return patch.object(receiver, method, wraps=getattr(receiver, method))

    def test_invalid_existing_close_plan_refuses_before_owner_or_lease_effects(self):
        from hepta.hia_owned_leases import OwnedSlotLeases
        class MappingSubclass(dict):
            pass
        for index, plan in enumerate((None, False, 0, '', [], (), MappingSubclass())):
            with self.subTest(plan_type=type(plan).__name__):
                service, owner = setup(self.root / ('invalid-' + str(index)))
                try:
                    acquire(owner)
                    before = self.snapshot(service)
                    with self.observe_releases(service) as release:
                        rejected('E_HIA_OWNED_LEASE_ARGUMENT', lambda:
                                 OwnedSlotLeases.close_existing(service, 'runtime-session', BINDING,
                                                                expected_acquisitions=plan))
                        release.assert_not_called()
                    self.assertEqual(self.snapshot(service), before)
                    observed = OwnedSlotLeases.observe(service, 'runtime-session', BINDING)
                    self.assertEqual(observed['state'], 'open')
                    self.assertFalse(observed['closed'])
                    self.assertEqual(count(service)['active'], 1)
                finally:
                    service.close()

    def test_empty_existing_close_plan_refuses_unplanned_lease_before_effects(self):
        from hepta.hia_owned_leases import OwnedSlotLeases
        service, owner = setup(self.root / 'unplanned')
        try:
            acquire(owner)
            before = self.snapshot(service)
            with self.observe_releases(service) as release:
                rejected('E_HIA_OWNED_LEASE_BINDING', lambda:
                         OwnedSlotLeases.close_existing(service, 'runtime-session', BINDING,
                                                        expected_acquisitions={}))
                release.assert_not_called()
            self.assertEqual(self.snapshot(service), before)
            self.assertEqual(OwnedSlotLeases.observe(service, 'runtime-session', BINDING)['state'], 'open')
            self.assertEqual(count(service)['active'], 1)
        finally:
            service.close()

    def test_fixed_existing_plan_and_legacy_optional_close_release_once(self):
        from hepta.hia_owned_leases import OwnedSlotLeases
        for mode in ('fixed_existing', 'legacy_none', 'legacy_default'):
            with self.subTest(mode=mode):
                service, owner = setup(self.root / mode)
                try:
                    acquire(owner)
                    plan = {'a': {'target_slot': 'qualified-slot', 'expected_generation': '1',
                                  'expected_artifact': ARTIFACT}}
                    def close():
                        if mode == 'fixed_existing':
                            return OwnedSlotLeases.close_existing(service, 'runtime-session', BINDING,
                                                                  expected_acquisitions=plan)
                        if mode == 'legacy_none':
                            return owner.close(expected_acquisitions=None)
                        return owner.close()
                    with self.observe_releases(service) as release:
                        result = close()
                        self.assertTrue(result['closed'])
                        self.assertEqual(result['released'], ['a'])
                        self.assertEqual(release.call_count, 1)
                        self.assertTrue(close()['closed'])
                        self.assertEqual(release.call_count, 1)
                    self.assertEqual(count(service)['active'], 0)
                    self.assertEqual(count(service)['native_fixture_calls'], 0)
                    self.assertTrue(OwnedSlotLeases.observe(service, 'runtime-session', BINDING)['closed'])
                finally:
                    service.close()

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
if __name__ == '__main__':
    if '--child' in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument('--child', required=True)
        parser.add_argument('--state', required=True)
        parser.add_argument('--native-ledger-manifest')
        args = parser.parse_args()
        for name in tuple(os.environ):
            if name.startswith('HEPTA_'):
                del os.environ[name]
        if args.native_ledger_manifest:
            NATIVE_LEDGER_MANIFEST = Path(args.native_ledger_manifest).resolve(strict=True)
            os.environ['HEPTA_HIA_SLOT_LEDGER_MANIFEST'] = str(NATIVE_LEDGER_MANIFEST)
        child_lifecycle(args.child, args.state)
    else:
        unittest.main()
