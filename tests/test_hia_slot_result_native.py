"""Original slot semantics and exact result-owner custody.

Source controls use explicit nonexecutable fixtures. Native tests require the
same complete current-source cold compiler and disallow hosted result fallback.
"""
from __future__ import annotations

from contextlib import ExitStack
from dataclasses import replace
from hashlib import sha256
import ctypes
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_slot_ledger_native import NativeSlotSnapshot
from hepta import hia_slot_result_native as result_owner
from tests.test_hia_agent_slot_status import (
    SlotStatusCases, ROOT, JOURNAL, LEDGER, canonical, hosted_environment)

RESULT = result_owner.SELECTOR


class SlotResultSourceTests(unittest.TestCase):
    """These controls do not claim native execution for fixture byte owners."""
    def setUp(self):
        self.env = patch.dict(os.environ, hosted_environment(), clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)

    def image(self, entry):
        image = result_owner.NativeSlotResult.__new__(result_owner.NativeSlotResult)
        image.image_sha256 = '1' * 64
        image.admitted_source_sha256 = '2' * 64
        image.admitted_manifest_sha256 = '3' * 64
        image._entry = entry
        return image

    def test_unselected_does_not_read_or_map(self):
        with patch.object(result_owner, '_installed_json_image',
                          side_effect=AssertionError('unselected image read')):
            self.assertIsNone(result_owner.selected_slot_result())

    def test_empty_selector_refuses_before_any_mapping(self):
        with patch.dict(os.environ, {RESULT: '', LEDGER: '/unused'}), patch.object(
                result_owner, '_installed_json_image', side_effect=AssertionError('mapped')):
            with self.assertRaisesRegex(ValueError, 'must not be empty'):
                result_owner.selected_slot_result()

    def test_missing_or_empty_ledger_refuses_before_mapping(self):
        for ledger in (None, ''):
            with self.subTest(ledger=ledger), patch.dict(os.environ, {RESULT: '/unused'}):
                if ledger is not None:
                    os.environ[LEDGER] = ledger
                with patch.object(result_owner, '_installed_json_image',
                                  side_effect=AssertionError('mapped')):
                    with self.assertRaisesRegex(ValueError, 'requires its native ledger'):
                        result_owner.selected_slot_result()

    def test_bundle_requires_ledger_before_import_or_mapping(self):
        from hepta import hia_native_helpers as helpers
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            path = folder / 'helpers.json'
            raw = canonical({'schema': helpers.SCHEMA, 'target': helpers.TARGET,
                'abi': helpers.ABI, 'helpers': [{'selector': RESULT,
                    'manifest_path': str(folder / 'must-not-be-read.json'),
                    'manifest_sha256': '0' * 64}]})
            path.write_bytes(raw)
            with patch.object(helpers.importlib, 'import_module',
                              side_effect=AssertionError('adapter imported')):
                with self.assertRaisesRegex(ValueError, 'requires its native ledger'):
                    helpers.NativeHelpersBinding(str(path), sha256(raw).hexdigest())

    def test_full_width_return_is_not_truncated(self):
        for returned in ((1 << 32) + 2, (1 << 64) - 1, -1, True):
            with self.subTest(returned=returned):
                image = self.image(lambda *args: returned)
                with self.assertRaises(AgentRejected) as error:
                    image._run(b'{}')
                self.assertEqual(error.exception.code, 'E_HIA_SLOT_NATIVE_CUSTODY')

    def test_native_input_write_is_rejected(self):
        def changed(source, size, output, capacity, scratch, extent):
            ctypes.memmove(source, b'!', 1)
            return 2
        with self.assertRaisesRegex(AgentRejected, 'changed an input'):
            self.image(changed)._run(b'{}')

    def test_output_and_workspace_extent_changes_are_rejected(self):
        for which in ('output', 'scratch'):
            def changed(source, size, output, capacity, scratch, extent):
                target, end = (output, capacity) if which == 'output' else (scratch, extent)
                ctypes.memset(ctypes.addressof(target) + end, 255, 1)
                return 2
            with self.subTest(which=which), self.assertRaisesRegex(AgentRejected, 'buffer extent'):
                self.image(changed)._run(b'{}')

    def test_original_native_refusal_keeps_its_error_code(self):
        for code, (expected, _) in result_owner.ERRORS.items():
            with self.subTest(code=code), self.assertRaises(AgentRejected) as error:
                self.image(lambda *args: code)._run(b'{}')
            self.assertEqual(error.exception.code, expected)

    def test_canonical_output_required_at_foreign_boundary(self):
        for raw in (b'{"a":1,"a":2}', b'{ "a": 1 }', b'NaN', b'[]'):
            def reply(source, size, output, capacity, scratch, extent):
                ctypes.memmove(output, raw, len(raw))
                return len(raw)
            with self.subTest(raw=raw), self.assertRaises((AgentRejected, RuntimeError)):
                self.image(reply)._run(b'{}')

    def fixture(self):
        image = self.image(lambda *args: 2)
        ledger_image = SimpleNamespace(_observation_identity=lambda: {
            'manifest_sha256': '4' * 64, 'source_sha256': '5' * 64, 'image_sha256': '6' * 64})
        store = SimpleNamespace(db=object())
        ledger = SimpleNamespace(store=store, image=ledger_image)
        service = SimpleNamespace(store=store, _slot_ledger=ledger, catalog_sha256='7' * 64)
        observed = NativeSlotSnapshot({}, False, {}, b'original receipt fixture', ledger, store.db)
        return image, service, observed

    def test_foreign_owner_or_connection_refuses_before_native_entry(self):
        image, service, observed = self.fixture()
        for changed in (replace(observed, owner=object()), replace(observed, connection=object())):
            with self.subTest(changed=changed), patch.object(image, '_run',
                    side_effect=AssertionError('foreign owner entered native code')):
                with self.assertRaisesRegex(AgentRejected, 'original ledger and SQLite'):
                    image.render(service, {}, changed)

    def test_foreign_tuple_cannot_complete_even_if_entry_claims_success(self):
        image, service, observed = self.fixture()
        with patch.object(image, '_run', return_value={'native_observation': {'slot_ledger': None}}):
            with self.assertRaisesRegex(AgentRejected, 'original native observation owner'):
                image.render(service, {}, ({}, False, None))

    def test_owner_changes_during_entry_refuse_original_success(self):
        for field in ('owner', 'connection', 'image'):
            image, service, observed = self.fixture()
            def change(raw):
                if field == 'owner':
                    service._slot_ledger = object()
                elif field == 'connection':
                    service.store.db = object()
                else:
                    service._slot_ledger.image = object()
                return {'native_observation': {'slot_ledger': {}}}
            with self.subTest(field=field), patch.object(image, '_run', side_effect=change):
                with self.assertRaisesRegex(AgentRejected, 'original native observation owner'):
                    image.render(service, {}, observed)

    def test_result_must_bind_captured_provenance(self):
        image, service, observed = self.fixture()
        with patch.object(image, '_run', return_value={'native_observation': {'slot_ledger': None}}):
            with self.assertRaisesRegex(AgentRejected, 'captured native receipt identity'):
                image.render(service, {}, observed)

    def test_snapshot_retains_exact_original_receipt_and_one_connection(self):
        from hepta.hia_agent_store import AgentStore
        from hepta.hia_slot_ledger_native import NativeSlotLedgerStore, SlotLedgerReceipt
        with tempfile.TemporaryDirectory() as name:
            store = AgentStore(Path(name) / 'state')
            self.addCleanup(store.close)
            raw = b'explicit source-control receipt; not native evidence'
            receipt = SlotLedgerReceipt(0, 0, (0, 0), (), raw)
            selected = SimpleNamespace(_observation_identity=lambda: {'image_sha256': 'a' * 64})
            ledger = NativeSlotLedgerStore(store, selected)
            reads = []
            store.db.set_trace_callback(reads.append)
            with patch.object(ledger, '_call', return_value=receipt) as native:
                result = ledger.snapshot_result_observation('absent')
            self.assertIs(type(result), NativeSlotSnapshot)
            self.assertIs(result.receipt, raw)
            self.assertIs(result.owner, ledger)
            self.assertIs(result.connection, store.db)
            self.assertEqual(result.provenance['receipt_sha256'], sha256(raw).hexdigest())
            self.assertEqual(tuple(result), (result.snapshot, False, result.provenance))
            native.assert_called_once_with(2)
            self.assertEqual(len(reads), 1)
            self.assertTrue(reads[0].startswith('SELECT * FROM slots'))

    def test_complete_original_author_regenerates_checked_in_source(self):
        from tools.generate_hia_slot_result import document, ERRORS
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_program import verify_program
        doc = document()
        verify_program(doc)
        raw = render_assembly(doc).encode('utf-8')
        self.assertEqual(raw, result_owner.SOURCE.read_bytes())
        self.assertEqual(assemble_program(raw).as_dict(), doc)
        from tools.generate_hia_slot_result import CATALOG_PATH, source_program
        from tools.generate_hia_agent_journal import matcher
        catalog_sha = sha256((ROOT / CATALOG_PATH).read_bytes()).hexdigest()
        self.assertIn(matcher('catalog_code', (catalog_sha,)), source_program())
        self.assertEqual(ERRORS, {key: list(value) for key, value in result_owner.ERRORS.items()})

    def test_result_builder_refuses_foreign_cold_before_creating_output(self):
        from tools.build_hia_slot_result import build
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            compiler, cold, output = folder / 'compiler', folder / 'cold', folder / 'output'
            compiler.write_bytes(b'not executable')
            cold.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError, 'completed matching native cold'):
                build(output, compiler, cold)
            self.assertFalse(output.exists())


class SlotResultNativeTests(SlotStatusCases, unittest.TestCase):
    native = True

    @classmethod
    def setUpClass(cls):
        from tests.test_hia_agent_slot_status import SlotStatusNativeTests
        from tools.build_hia_slot_result import build
        SlotStatusNativeTests.setUpClass.__func__(cls)
        selection_path = cls.folder / 'selection.json'
        selection = json.loads(selection_path.read_bytes())
        cls.result_manifest = build(cls.folder / 'result',
            Path(selection['compiler']), Path(selection['cold_report']))
        cls.selections[RESULT] = str(cls.result_manifest)
        selection['manifests'][RESULT] = {'path': str(cls.result_manifest),
            'sha256': sha256(cls.result_manifest.read_bytes()).hexdigest()}
        selection['hosted_slot_result_fallback_allowed'] = False
        selection_path.write_bytes(canonical(selection) + b'\n')
        from hepta import hia_native_helpers as helpers
        cls.bundle = cls.folder / 'helpers.json'
        cls.bundle.write_bytes(canonical({'schema': helpers.SCHEMA,
            'target': helpers.TARGET, 'abi': helpers.ABI, 'helpers': [
                {'selector': key, 'manifest_path': path,
                 'manifest_sha256': sha256(Path(path).read_bytes()).hexdigest()}
                for key, path in sorted(cls.selections.items())]}))
        cls.bundle_sha256 = sha256(cls.bundle.read_bytes()).hexdigest()

    def setUp(self):
        super().setUp()
        self.assertIs(type(self.service._slot_result), result_owner.NativeSlotResult)
        self.stack.enter_context(patch.object(HIAAgentService, '_reference_slot_status_result',
            side_effect=AssertionError('selected result fell back to Python')))

    def test_current_catalog_is_executed_and_other_catalogs_are_refused(self):
        image = self.service._slot_result
        original_run, captures = image._run, []
        def captured(raw):
            captures.append(raw)
            return original_run(raw)
        with patch.object(image, '_run', captured):
            self.completed('current-result-catalog', 'live')
        self.assertEqual(len(captures), 1)
        original = json.loads(captures[0])
        current = self.service.catalog_sha256
        self.assertEqual(original['catalog_sha256'], current)
        self.assertEqual(original['arguments']['catalog_sha256'], current)
        accepted = original_run(captures[0])
        self.assertEqual(accepted['catalog_sha256'], current)
        rows = [{'input': original, 'status': 'completed', 'result': accepted}]
        retired = '96718468897a64b9518bb886ce846f23319c9f446d4f87f97e67d57607abe771'
        foreign = sorted({'0' * 64, 'f' * 64, retired} - {current})
        for digest in foreign:
            for both in (False, True):
                candidate = json.loads(captures[0])
                candidate['arguments']['catalog_sha256'] = digest
                if both:
                    candidate['catalog_sha256'] = digest
                with self.subTest(digest=digest, both=both), self.assertRaises(AgentRejected) as error:
                    original_run(canonical(candidate))
                self.assertEqual(error.exception.code, 'E_HIA_SLOT_RESULT_INPUT')
                rows.append({'input': candidate, 'status': 'rejected', 'error_code': error.exception.code})
        (self.folder / 'catalog-input-native-cases.json').write_bytes(canonical(rows) + b'\n')

    def test_actual_three_owner_bundle_preserves_original_receipt(self):
        from hepta.hia_agent_journal_native import JournalSession
        from hepta.hia_slot_ledger_native import NativeSlotLedger
        from hepta.hia_native_helpers import native_helpers_scope
        journal_run, transition = JournalSession._run, NativeSlotLedger.transition
        journal_returns, ledger_returns, result_returns = [], [], []
        def journal(session, stage, *args, **kwargs):
            returned = journal_run(session, stage, *args, **kwargs)
            if stage == 5 and session.tool == 'hia_slot_status':
                journal_returns.append(bytes(session._state))
            return returned
        def ledger(image, request, state=None):
            returned = transition(image, request, state)
            if struct.unpack_from('<Q', request, 8)[0] == 2:
                ledger_returns.append(returned.raw)
            return returned
        with patch.dict(os.environ, hosted_environment(), clear=True), native_helpers_scope(
                str(self.bundle), self.bundle_sha256), tempfile.TemporaryDirectory() as name:
            service = HIAAgentService(Path(name) / 'state')
            try:
                entry = service._slot_result._entry
                def result_entry(*args):
                    returned = entry(*args)
                    result_returns.append(returned)
                    return returned
                with patch.object(JournalSession, '_run', journal), patch.object(
                        NativeSlotLedger, 'transition', ledger), patch.object(
                        service._slot_result, '_entry', result_entry):
                    response = self.invoke('bundle', 'absent', service=service)
                    self.assertEqual(response['status'], 'completed', response)
                    self.assertEqual(self.invoke('bundle', 'absent', service=service), response)
                self.assertEqual((len(journal_returns), len(ledger_returns), len(result_returns)), (1, 1, 1))
                observed = response['result']['native_observation']
                self.assertEqual(struct.unpack_from('<Q', journal_returns[0], 16)[0], 13)
                self.assertEqual(struct.unpack_from('<Q', ledger_returns[0], 56)[0], 2)
                self.assertEqual(observed['journal']['state_sha256'], sha256(journal_returns[0]).hexdigest())
                self.assertEqual(observed['slot_ledger']['receipt_sha256'], sha256(ledger_returns[0]).hexdigest())
                self.assertEqual(service._slot_result._observation_identity()['manifest_sha256'],
                    sha256(self.result_manifest.read_bytes()).hexdigest())
            finally:
                service.close()

    def test_original_worker_entry_replays_two_isolated_native_calls(self):
        request = {'schema': 'hia-agent-worker-request-v1', 'tool': 'hia_slot_status',
            'arguments': {'catalog_sha256': self.service.catalog_sha256,
                          'request_key': 'worker-result', 'target_slot': 'absent'},
            'profile_sha256': 'a' * 64, 'catalog_sha256': self.service.catalog_sha256}
        request['request_sha256'] = sha256(canonical(request)).hexdigest()
        script = '''import sys
sys.path.insert(0, sys.argv.pop(1))
from unittest.mock import patch
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_worker import main
with patch.object(HIAAgentService, '_reference_slot_status_result', side_effect=AssertionError('result fallback')), patch.object(HIAAgentService, '_reference_call', side_effect=AssertionError('journal fallback')), patch.object(HIAAgentService, '_reference_slot_snapshot_with_presence', side_effect=AssertionError('ledger fallback')):
    raise SystemExit(main())
'''
        with tempfile.TemporaryDirectory() as name:
            command = [sys.executable, '-I', '-B', '-c', script, str(ROOT),
                '--state-root', str(Path(name) / 'state'), '--request-json-stdin',
                '--native-helpers-manifest', str(self.bundle),
                '--expected-native-helpers-sha256', self.bundle_sha256]
            reports = []
            for index in range(2):
                run = subprocess.run(command, input=canonical(request), capture_output=True,
                    cwd=name, env=hosted_environment(), timeout=60)
                (self.folder / ('worker-result-' + str(index) + '.stdout')).write_bytes(run.stdout)
                (self.folder / ('worker-result-' + str(index) + '.stderr')).write_bytes(run.stderr)
                self.assertEqual(run.returncode, 0, run.stderr.decode())
                self.assertEqual(run.stderr, b'')
                report = json.loads(run.stdout)
                self.assertIs(report['complete'], True)
                self.assertEqual(report['request_sha256'], request['request_sha256'])
                self.assertEqual(report['native_helpers_sha256'], self.bundle_sha256)
                self.assertEqual(report['response']['status'], 'completed', report)
                observed = report['response']['result']['native_observation']
                self.assertEqual(observed['journal']['tool_ordinal'], 13)
                self.assertEqual(observed['slot_ledger']['opcode'], 2)
                reports.append(report)
            self.assertEqual(reports[0], reports[1])


if __name__ == '__main__':
    unittest.main()
