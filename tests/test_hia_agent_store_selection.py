"""Formal native Store selection, independent processes and failure boundaries.

Runtime tests require an explicitly published real engine. They never replace
AgentStore's constructor or connect to SQLite while the selection is active.
The three original native consumers are run separately by the product gate.
"""
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, AgentStore, wire
from hepta.hia_agent_store_selection import (
    BINDING, MANIFEST, NativeStoreSelection, native_store_scope, selected_native_store,
)

ROOT = Path(__file__).resolve().parents[1]
SELECTED_MANIFEST = os.environ.get('HEPTA_NATIVE_STORE_TEST_MANIFEST')
SELECTED_PIN = os.environ.get('HEPTA_NATIVE_STORE_TEST_SHA256')
QUALIFICATION = os.environ.get('HEPTA_NATIVE_STORE_TEST_QUALIFICATION')


def no_selected_sqlite(event, arguments):
    if event == 'sqlite3.connect' and selected_native_store() is not None:
        raise AssertionError('selected native Store attempted a SQLite connection')


sys.addaudithook(no_selected_sqlite)


def child_command(mode, state, payload=None, *, manifest=SELECTED_MANIFEST, pin=SELECTED_PIN):
    loader = ("import sys;sys.path.insert(0,sys.argv.pop(1));"
              "from tests.test_hia_agent_store_selection import child_main;"
              "raise SystemExit(child_main(sys.argv[1:]))")
    return [sys.executable, '-I', '-B', '-c', loader, str(ROOT), mode,
            str(manifest), str(pin), str(state), json.dumps(payload)]


def child_main(argv):
    mode, manifest, pin, state, text = argv
    payload = json.loads(text)
    if mode == 'worker':
        from hepta.hia_agent_worker import main
        return main(payload)
    with native_store_scope(manifest, pin):
        if mode.startswith('initialize-'):
            import hepta.hia_agent_store_native as selection
            original = selection.initialize_store

            def stopped(*args, **kwargs):
                if mode == 'initialize-before':
                    os._exit(73)
                original(*args, **kwargs)
                os._exit(74)

            with patch.object(selection, 'initialize_store', stopped):
                AgentStore(state)
            raise AssertionError('initialization fault was not reached')
        service = HIAAgentService(state, artifact_roots=(str(Path(state).parent),))
        try:
            if mode == 'artifact-after-effect':
                original = service._hia_artifact

                def stopped(arguments):
                    original(arguments)
                    os._exit(75)

                service._hia_artifact = stopped
                service.call('hia_artifact', payload)
                raise AssertionError('artifact fault was not reached')
            owner = service.owned_slot_leases(payload['owner'], payload['binding'])
            if mode in ('acquire-before-commit', 'acquire-after-commit'):
                raw = service.store.db.raw
                original = raw._finish

                def stopped(commit):
                    if commit and mode == 'acquire-before-commit':
                        os._exit(76)
                    result = original(commit)
                    if commit:
                        os._exit(77)
                    return result

                raw._finish = stopped
            if mode == 'invoke-after-effect':
                original = service._invoke_lease_body

                def stopped(*args, **kwargs):
                    result = original(*args, **kwargs)
                    if result.get('termination_confirmed') is not True:
                        raise AssertionError('native effect did not terminate')
                    os._exit(78)

                service._invoke_lease_body = stopped
                owner.invoke('shared', 'unknown', 'transform', [10])
                raise AssertionError('native invocation fault was not reached')
            result = owner.acquire(payload['request'], payload['slot'],
                                   expected_generation=payload['generation'],
                                   expected_artifact=payload['artifact'])
            print(json.dumps(result, sort_keys=True), flush=True)
        finally:
            service.close()
    return 0


class StoreSelectionSourceTests(unittest.TestCase):
    def test_exact_source_gate_rejects_hidden_state_before_output(self):
        from tools import qualify_hia_native_store_product as gate
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'source'
            root.mkdir()

            def git(*args):
                return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.PIPE)

            git('init', '-q')
            (root / '.gitignore').write_text('ignored\n')
            (root / 'input').write_text('original\n')
            (root / 'runner').write_text('#!/bin/sh\nexit 0\n')
            (root / 'runner').chmod(0o755)
            git('add', '.')
            git('-c', 'user.name=Store gate', '-c', 'user.email=store-gate@example.invalid',
                '-c', 'commit.gpgsign=false', 'commit', '-qm', 'actual source witness')
            head = git('rev-parse', 'HEAD').decode().strip()
            self.assertEqual(gate.source_identity(root, head)['head'], head)
            output = Path(temporary) / 'must-not-be-created'

            def refused(message, expected=head):
                with patch.object(gate, 'ROOT', root), self.assertRaisesRegex(ValueError, message):
                    gate.qualify(None, None, None, None, expected, output)
                self.assertFalse(output.exists())

            refused('full lowercase', head[:8])
            refused('commit mismatch', '0' * 40)
            for name in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_COMMON_DIR', 'GIT_INDEX_FILE',
                         'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
                with self.subTest(override=name), patch.dict(os.environ, {name: str(root)}):
                    refused('ambient Git source overrides')
            for name in ('untracked', 'ignored'):
                (root / name).write_text('retained extra source')
                refused('including untracked and ignored')
                (root / name).unlink()
            for flag in ('assume-unchanged', 'skip-worktree'):
                git('update-index', '--' + flag, 'input')
                refused('hidden index flags')
                git('update-index', '--no-' + flag, 'input')
            git('config', 'core.fileMode', 'false')
            (root / 'runner').chmod(0o644)
            refused('source mode differs')
            (root / 'runner').chmod(0o755)
            child = root / 'subdirectory'
            child.mkdir()
            with self.assertRaisesRegex(ValueError, 'actual Git checkout root'):
                gate.source_identity(child, head)
            child.rmdir()
            self.assertEqual(gate.source_identity(root, head)['head'], head)

    def test_default_sqlite_remains_explicitly_unselected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'state'
            with native_store_scope():
                self.assertIsNone(selected_native_store())
                store = AgentStore(root)
                reference = store.put(b'default retained', 'test')
                store.close()
            self.assertTrue((root / 'state.sqlite3').is_file())
            self.assertFalse((root / BINDING).exists())
            store = AgentStore(root)
            self.assertEqual(store.get(reference)[0], b'default retained')
            store.close()

    def test_selector_pair_and_worker_profile_exclusions_precede_state(self):
        from hepta.hia_agent_worker import main
        for manifest, pin in (('/missing', None), (None, '0' * 64)):
            with self.assertRaises(ValueError), native_store_scope(manifest, pin):
                self.fail('incomplete selector admitted')
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary) / 'never-created'
            common = ['--state-root', str(state), '--installation-manifest',
                      '--native-store-manifest', '/missing']
            with patch('sys.stderr'):
                self.assertEqual(main(common), 2)
                self.assertEqual(main(common + ['--native-store-manifest-sha256', '0' * 64,
                    '--selfhost-compiler-manifest', '/also-missing']), 2)
            self.assertFalse(state.exists())

    def test_default_refuses_bound_and_unbound_native_namespaces(self):
        with tempfile.TemporaryDirectory() as temporary:
            for bound in (False, True):
                root = Path(temporary) / str(bound)
                root.mkdir(mode=0o700)
                if bound:
                    (root / BINDING).write_text('{}')
                else:
                    (root / 'store').mkdir()
                    (root / 'store/namespace.bin').write_bytes(b'historical')
                before = {str(p.relative_to(root)): p.read_bytes()
                          for p in root.rglob('*') if p.is_file()}
                with self.assertRaises(AgentRejected):
                    AgentStore(root)
                self.assertEqual(before, {str(p.relative_to(root)): p.read_bytes()
                                         for p in root.rglob('*') if p.is_file()})
                self.assertFalse((root / 'state.sqlite3').exists())


@unittest.skipUnless(SELECTED_MANIFEST and SELECTED_PIN,
                     'requires the explicitly published native Store selection')
class NativeStoreProductTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-store-product-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.state = self.root / 'state'

    @contextmanager
    def service(self, state=None):
        service = HIAAgentService(state or self.state, artifact_roots=(str(self.root),))
        try:
            yield service
        finally:
            service.close()

    def run_child(self, mode, payload=None, *, state=None, expected=0):
        result = subprocess.run(child_command(mode, state or self.state, payload),
                                input=b'', capture_output=True, timeout=90)
        self.assertEqual(result.returncode, expected, result.stderr.decode(errors='replace'))
        self.assertEqual(result.stderr, b'')
        return result.stdout

    def artifact_arguments(self, service, text='one retained native effect'):
        from tools.hia_agent_native_qualification import Session, ToolClient
        session = Session(ToolClient(service.call), prefix=self._testMethodName)
        return session.arguments(context=False, artifact_profile=session.profiles['artifact'],
                                 source={'kind': 'utf8', 'text': text})

    def test_real_agent_restart_replay_and_selection_binding(self):
        with native_store_scope(SELECTED_MANIFEST, SELECTED_PIN) as selected:
            with self.service() as service:
                arguments = self.artifact_arguments(service)
                first = service.call('hia_artifact', arguments)
                self.assertEqual(first['status'], 'completed')
                self.assertEqual(service.call('hia_artifact', arguments), first)
                storage = service.store.get_json(service.manifest)[0]['storage']
                self.assertEqual(storage['manifest_sha256'], SELECTED_PIN)
                self.assertEqual(storage['durable_engine_owner'], 'HIA')
                self.assertTrue(storage['hosted_transport_and_managed_projection'])
            with self.service() as reopened:
                self.assertEqual(reopened.call('hia_artifact', arguments), first)
                changed = deepcopy(arguments)
                changed['source']['text'] += ' changed'
                self.assertEqual(reopened.call('hia_artifact', changed)['error']['code'],
                                 'E_HIA_REQUEST_CONFLICT')
            self.assertEqual((self.state / BINDING).read_bytes(), selected.binding)
        self.assertEqual(set(p.name for p in self.state.iterdir()), {BINDING, 'artifacts', 'store'})
        with self.assertRaises(AgentRejected):
            AgentStore(self.state)

    def test_initializer_death_before_and_after_publication_recovers_only_zero_generation(self):
        for mode, status in (('initialize-before', 73), ('initialize-after', 74)):
            state = self.root / mode
            with self.subTest(mode=mode):
                self.run_child(mode, state=state, expected=status)
                self.assertTrue((state / BINDING).is_file())
                with native_store_scope(SELECTED_MANIFEST, SELECTED_PIN):
                    store = AgentStore(state)
                    reference = store.put(b'after initialization death', 'test')
                    store.close()
                    store = AgentStore(state)
                    self.assertEqual(store.get(reference)[0], b'after initialization death')
                    store.close()
        state = self.root / 'nonzero-without-projection'
        self.run_child('initialize-after', state=state, expected=74)
        from hepta.hia_agent_store_native import NativeStoreConnection, StoreRefusal
        with native_store_scope(SELECTED_MANIFEST, SELECTED_PIN) as selected:
            raw = NativeStoreConnection(state, selected)
            raw.journal_reserve('prior', 'a' * 64, 'prior-tool', '1')
            raw.close()
            with self.assertRaisesRegex(StoreRefusal, 'nonempty native journal'):
                AgentStore(state)
            raw = NativeStoreConnection(state, selected)
            self.assertEqual(raw.journal_lookup('prior')[3], 'running')
            self.assertIsNone(raw.journal_lookup('@hia/native-store-managed-v1'))
            raw.close()

    def test_read_snapshot_rolls_back_without_wal_writes(self):
        from hepta.hia_agent_store_native import StoreRefusal
        with native_store_scope(SELECTED_MANIFEST, SELECTED_PIN):
            store = AgentStore(self.state)
            try:
                reference = store.put(b'read-only snapshot', 'test')
                wal = self.state / 'store/wal.data'
                before = wal.read_bytes()
                generation = store.db.raw.generation
                store.db.execute('BEGIN')
                row = store.db.execute('SELECT * FROM artifacts WHERE id=?', (reference['id'],)).fetchone()
                self.assertEqual(row['sha256'], reference['sha256'])
                with self.assertRaises(StoreRefusal):
                    store.db.execute('INSERT INTO slots VALUES (?,?,?,?,?)', ('x', 'x', '1', '1', 'x'))
                store.db.execute('COMMIT')
                self.assertEqual(store.db.raw.generation, generation)
                self.assertEqual(wal.read_bytes(), before)
                with self.assertRaises(StoreRefusal):
                    store.db.execute('DELETE FROM artifacts')
                self.assertEqual(store.get(reference)[0], b'read-only snapshot')
            finally:
                store.close()

    def test_sqlite_legacy_partial_and_wrong_pins_never_migrate_or_fallback(self):
        sqlite = AgentStore(self.root / 'sqlite')
        sqlite.put(b'must be retained', 'test')
        sqlite.close()
        database = self.root / 'sqlite/state.sqlite3'
        original = database.read_bytes()
        partial = self.root / 'partial'
        partial.mkdir(mode=0o700)
        (partial / 'store').mkdir(mode=0o700)
        (partial / 'store/namespace.bin').write_bytes(b'unbound historical store')
        retained = self.root / 'retained'
        (retained / 'artifacts').mkdir(mode=0o700, parents=True)
        retained.chmod(0o700)
        (retained / 'artifacts/prior').write_bytes(b'must be retained')
        with native_store_scope(SELECTED_MANIFEST, SELECTED_PIN):
            for path in (self.root / 'sqlite', partial, retained):
                with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                    AgentStore(path)
                self.assertFalse((path / BINDING).exists())
        self.assertEqual(database.read_bytes(), original)
        with self.assertRaises(ValueError), native_store_scope(SELECTED_MANIFEST, '0' * 64):
            AgentStore(self.state)
        self.assertFalse(self.state.exists())
        with patch.dict(os.environ, {'HEPTA_HIA_AGENT_DATA_JSON_MANIFEST': '/missing'}), \
                self.assertRaises(ValueError), native_store_scope(SELECTED_MANIFEST, SELECTED_PIN):
            AgentStore(self.state)
        self.assertFalse(self.state.exists())

    def test_release_and_namespace_custody_drift_are_refused(self):
        from hepta.hia_agent_store_native import StoreProtocolError
        copied = self.root / 'selected'
        shutil.copytree(Path(SELECTED_MANIFEST).parent, copied)
        copied.chmod(0o500)
        link = self.root / 'linked.json'
        link.symlink_to(copied / MANIFEST)
        with self.assertRaises(ValueError):
            NativeStoreSelection(link, SELECTED_PIN)
        with native_store_scope(copied / MANIFEST, SELECTED_PIN):
            store = AgentStore(self.state)
            try:
                original = self.state / BINDING
                saved = original.read_bytes()
                original.chmod(0o600)
                original.write_bytes(saved)
                original.chmod(0o400)
                with self.assertRaises(StoreProtocolError):
                    store.db.execute('SELECT * FROM requests WHERE key=?', ('absent',))
            finally:
                store.close()
        copied.chmod(0o700)
        image = copied / 'module-0.bin'
        image.chmod(0o600)
        raw = image.read_bytes()
        image.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        image.chmod(0o400)
        copied.chmod(0o500)
        with self.assertRaises(ValueError):
            NativeStoreSelection(copied / MANIFEST, SELECTED_PIN)

    def test_worker_operator_flags_bind_pins_and_restart_replay(self):
        selected_args = ['--native-store-manifest', SELECTED_MANIFEST,
                         '--native-store-manifest-sha256', SELECTED_PIN]
        selected = json.loads(self.run_child('worker', selected_args + ['--installation-manifest']))
        unselected = json.loads(self.run_child('worker', ['--installation-manifest']))
        self.assertNotEqual(selected['worker_sha256'], unselected['worker_sha256'])
        self.assertEqual(selected['backend_sha256'], unselected['backend_sha256'])
        with native_store_scope(SELECTED_MANIFEST, SELECTED_PIN), self.service(self.root / 'arguments') as service:
            arguments = self.artifact_arguments(service)
        request = {'schema': 'hia-agent-worker-request-v1', 'tool': 'hia_artifact',
                   'arguments': arguments, 'profile_sha256': '1' * 64,
                   'catalog_sha256': selected['catalog_sha256']}
        request['request_sha256'] = sha256(wire(request)).hexdigest()
        args = selected_args + ['--state-root', str(self.state), '--artifact-root', str(self.root),
                                '--request-json-stdin']
        for field in ('worker', 'backend', 'catalog'):
            args += ['--expected-' + field + '-sha256', selected[field + '_sha256']]
        responses = []
        for _ in range(2):
            result = subprocess.run(child_command('worker', self.state, args), input=wire(request),
                                    capture_output=True, timeout=90)
            self.assertEqual((result.returncode, result.stderr), (0, b''))
            report = json.loads(result.stdout)
            self.assertTrue(report['complete'])
            self.assertEqual(report['worker_sha256'], selected['worker_sha256'])
            self.assertEqual(report['response']['status'], 'completed', report)
            responses.append(report['response'])
        self.assertEqual(*responses)
        never = self.root / 'stale-pin-never-created'
        bad = selected_args + ['--state-root', str(never), '--request-json-stdin',
                               '--expected-worker-sha256', unselected['worker_sha256']]
        result = subprocess.run(child_command('worker', never, bad), input=wire(request),
                                capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b'')
        self.assertFalse(never.exists())

    def test_process_death_after_artifact_effect_never_reissues_request(self):
        with native_store_scope(SELECTED_MANIFEST, SELECTED_PIN):
            with self.service() as service:
                arguments = self.artifact_arguments(service)
            self.run_child('artifact-after-effect', arguments, expected=75)
            with self.service() as service:
                for _ in range(2):
                    response = service.call('hia_artifact', arguments)
                    self.assertEqual(response['error']['code'], 'E_HIA_REQUEST_UNKNOWN')
                changed = deepcopy(arguments)
                changed['source']['text'] += ' changed'
                self.assertEqual(service.call('hia_artifact', changed)['error']['code'],
                                 'E_HIA_REQUEST_CONFLICT')

    def test_actual_managed_leases_crash_windows_concurrent_acquire_and_unknown_invocation(self):
        from tools.hia_agent_native_qualification import ToolClient, Session, add_program, exhaustive_u8_workload
        with native_store_scope(SELECTED_MANIFEST, SELECTED_PIN):
            with self.service() as service:
                session = Session(ToolClient(service.call, validate=False), prefix='native-store-races')
                session.freeze(exhaustive_u8_workload(), budget={'max_candidates': 4, 'max_total_wall_ms': 60000})
                program = session.import_program(add_program(optimized=True))
                verified = session.verify(program)
                build = session.emit(program, receipts=[verified['verification_receipt']])
                encoding = session.encoding(program, build)
                receipts = [verified['verification_receipt'], encoding['verification_receipt']]
                evaluated = session.evaluate(build, build, receipts=receipts)
                self.assertTrue(evaluated['planned_workload_complete'])
                self.assertTrue(evaluated['termination_confirmed'])
                adopted = session.client.result('hia_adopt', session.arguments(
                    target_slot='native-store-races/slot', expected_current={'generation': '0', 'epoch': '0'},
                    candidate_artifact=build['native_artifact'], evaluation_receipt=evaluated['evaluation_receipt'],
                    verification_receipts=receipts))
                payload = {'owner': 'native-store-races', 'binding': {'program': program, 'adoption': adopted},
                           'request': 'before', 'slot': adopted['target_slot'],
                           'generation': adopted['current']['generation'], 'artifact': adopted['active_artifact']}
                service.owned_slot_leases(payload['owner'], payload['binding'])
            self.run_child('acquire-before-commit', payload, expected=76)
            with self.service() as service:
                owner = service.owned_slot_leases(payload['owner'], payload['binding'])
                with self.assertRaisesRegex(AgentRejected, 'no acquisition has committed'):
                    owner.lookup('before')
                self.assertEqual(service.store.db.execute('SELECT COUNT(*) FROM leases').fetchone()[0], 0)
            payload['request'] = 'after'
            self.run_child('acquire-after-commit', payload, expected=77)
            with self.service() as service:
                owner = service.owned_slot_leases(payload['owner'], payload['binding'])
                self.assertEqual(owner.lookup('after')['state'], 'active')
                self.assertTrue(owner.release('after')['released'])
            payload['request'] = 'shared'
            children = [subprocess.Popen(child_command('acquire', self.state, payload),
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(6)]
            try:
                observations = []
                for process in children:
                    out, err = process.communicate(timeout=90)
                    self.assertEqual((process.returncode, err), (0, b''))
                    observations.append(json.loads(out))
                self.assertTrue(all(value == observations[0] for value in observations))
            finally:
                for process in children:
                    if process.poll() is None:
                        process.kill()
                        process.communicate(timeout=10)
            self.run_child('invoke-after-effect', payload, expected=78)
            with self.service() as service:
                owner = service.owned_slot_leases(payload['owner'], payload['binding'])
                self.assertEqual(owner.lookup('shared')['pending_invocations'], ['unknown'])
                for operation in (lambda: owner.invoke('shared', 'unknown', 'transform', [10]),
                                  lambda: owner.release('shared')):
                    with self.assertRaisesRegex(AgentRejected, 'unfinished|no durable terminal'):
                        operation()
                self.assertEqual(service.store.db.execute('SELECT COUNT(*) FROM leases WHERE active=1').fetchone()[0], 1)
                self.assertFalse(owner.close()['closed'])

    @unittest.skipUnless(QUALIFICATION, 'requires the original Store qualification report')
    def test_publisher_uses_original_qualification_and_refuses_wrong_report_pin(self):
        from tools.build_hia_native_store_selection import publish
        qualification = Path(QUALIFICATION)
        pin = sha256(qualification.read_bytes()).hexdigest()
        output = self.root / 'new-installation'
        with self.assertRaises(ValueError):
            publish(qualification, '0' * 64, output)
        self.assertFalse(output.exists())
        report = publish(qualification, pin, output)
        self.assertEqual(report['manifest_sha256'], SELECTED_PIN)
        self.assertEqual(report['status'], 'NATIVE_STORE_OPERATOR_SELECTION_PUBLISHED')
        with self.assertRaises(ValueError):
            publish(qualification, pin, output)


if __name__ == '__main__':
    unittest.main()
