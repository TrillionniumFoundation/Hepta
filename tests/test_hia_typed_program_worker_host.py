"""Host contract and Linux ownership controls, not native/MCP qualification."""
from __future__ import annotations

import ast
import ctypes
import errno
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import stat
import struct
import subprocess
import sys
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT
BEFORE = ROOT / 'tests/fixtures/hia_typed_program_v6_before'

from hepta import hia_agent_contract as contract
from hepta import hia_agent_typed_program as adapter
from hepta import hia_typed_program_worker_runner as runner


def state():
    libc = ctypes.CDLL(None, use_errno=True)
    values = []
    for operation in (37, 2):
        current = ctypes.c_int()
        assert libc.prctl(operation, ctypes.byref(current), 0, 0, 0) == 0
        values.append(current.value)
    return tuple(values), tuple(signal.getsignal(n) for n in (signal.SIGTERM, signal.SIGINT, signal.SIGCHLD))


def frame(stage=2, status=0xffffffff, diagnostic=b''):
    return struct.pack('<8s3Q', b'HIATERR1', stage, status, len(diagnostic)) + diagnostic


class NativeEnvelope(unittest.TestCase):
    def test_exact_hia_uint32_is_not_sign_extended(self):
        value = adapter.decode_refusal(2, b'', frame())
        self.assertEqual(value['status_bits'], '4294967295')

    def test_exact_nominal_diagnostic_is_not_rewritten(self):
        raw = b'{"ok":false,"diagnostics":[{"code":"E_HIA_LOAN"}]}\n'
        value = adapter.decode_refusal(2, b'', frame(5, 2, raw))
        self.assertEqual(bytes.fromhex(value['diagnostic_hex']), raw)
        self.assertEqual(value['diagnostic_sha256'], sha256(raw).hexdigest())

    def test_space_status_has_original_uint32_bits(self):
        self.assertEqual(adapter.decode_refusal(3, b'', frame(4, 0xfffffffe))['status_bits'], '4294967294')

    def test_io_preserves_unsigned_errno_bits(self):
        self.assertEqual(adapter.decode_refusal(4, b'', frame(5, (1 << 64) - 110))['status_bits'],
                         str((1 << 64) - 110))

    def test_hia_success_status_cannot_be_a_semantic_refusal(self):
        for stage in (1, 2, 3, 4, 6, 7):
            with self.subTest(stage=stage), self.assertRaises(ValueError):
                adapter.decode_refusal(2, b'', frame(stage, 0))

    def test_sign_extended_hia_refusal_is_invalid(self):
        with self.assertRaises(ValueError):
            adapter.decode_refusal(2, b'', frame(2, (1 << 64) - 1))

    def test_space_cannot_be_relabelled_as_semantic(self):
        with self.assertRaises(ValueError):
            adapter.decode_refusal(2, b'', frame(2, 0xfffffffe))

    def test_nominal_requires_exact_diagnostic_body(self):
        with self.assertRaises(ValueError):
            adapter.decode_refusal(2, b'', frame(5, 2))

    def test_non_nominal_cannot_supply_diagnostic(self):
        with self.assertRaises(ValueError):
            adapter.decode_refusal(2, b'', frame(2, 0xffffffff, b'not nominal'))

    def test_magic_stage_and_complete_extent_are_all_checked(self):
        for raw in (b'BADMAGIC' + frame()[8:], frame(0), frame(8), frame()[:-1], frame() + b'x'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                adapter.decode_refusal(2, b'', raw)

    def test_failure_cannot_return_success_payload(self):
        with self.assertRaises(ValueError):
            adapter.decode_refusal(2, b'{}', frame())

    def test_unknown_usage_unreaped_and_success_are_not_semantic_refusals(self):
        for code in (0, 1, 64, 74, -9, True):
            with self.subTest(code=code), self.assertRaises(ValueError):
                adapter.decode_refusal(code, b'', frame())

    def test_diagnostic_byte_limit_is_not_only_declared_length(self):
        raw = frame(5, 2, b'x' * 65537)
        with self.assertRaises(ValueError):
            adapter.decode_refusal(2, b'', raw)


class WorkerOwnership(unittest.TestCase):
    def setUp(self):
        self.initial = state()
        self.assertTrue(runner._echild())

    def tearDown(self):
        self.assertEqual(state(), self.initial)
        self.assertTrue(runner._echild())
        self.assertFalse(runner._POISONED)

    def test_empty_owner_restores_kernel_and_signal_settings(self):
        owner = runner._Descendants()
        observed = owner.finish(None)
        self.assertTrue(observed['complete'])
        self.assertTrue(observed['settings_restored'])
        self.assertTrue(observed['observed_echild'])
        self.assertFalse(observed['live_children_killed'])

    def test_setup_failure_after_real_prctl_change_restores_original_state(self):
        original = runner._Descendants.set
        first = True
        def changed_then_fail(owner, operation, value):
            nonlocal first
            original(owner, operation, value)
            if first and operation == 36 and value == 1:
                first = False
                raise RuntimeError('controlled error after actual subreaper mutation')
        with patch.object(runner._Descendants, 'set', changed_then_fail):
            with self.assertRaisesRegex(RuntimeError, 'after actual subreaper'):
                runner._Descendants()
        self.assertFalse(first)
        self.assertEqual(state(), self.initial)
        self.assertTrue(runner._echild())

    def test_existing_child_is_not_reaped_or_killed(self):
        process = subprocess.Popen([sys.executable, '-I', '-S', '-c', 'import time; time.sleep(10)'])
        try:
            with self.assertRaises(ValueError):
                runner._Descendants()
            self.assertIsNone(process.poll())
            self.assertEqual(state(), self.initial)
        finally:
            process.kill()
            process.wait(timeout=3)

    def test_existing_thread_is_refused_before_global_changes(self):
        began, finish = threading.Event(), threading.Event()
        def worker():
            began.set()
            finish.wait(3)
        thread = threading.Thread(target=worker)
        thread.start()
        try:
            self.assertTrue(began.wait(1))
            with self.assertRaises(ValueError):
                runner._Descendants()
            self.assertEqual(state(), self.initial)
            self.assertTrue(thread.is_alive())
        finally:
            finish.set()
            thread.join(3)
        self.assertFalse(thread.is_alive())

    def test_foreign_sigchld_handler_is_preserved_and_refused(self):
        previous = signal.getsignal(signal.SIGCHLD)
        def handler(_number, _frame):
            pass
        signal.signal(signal.SIGCHLD, handler)
        try:
            with self.assertRaises(ValueError):
                runner._Descendants()
            self.assertIs(signal.getsignal(signal.SIGCHLD), handler)
        finally:
            signal.signal(signal.SIGCHLD, previous)

    def test_completed_child_closes_without_cleanup_kill(self):
        owner = runner._Descendants()
        process = subprocess.Popen([sys.executable, '-I', '-S', '-c', 'raise SystemExit(0)'])
        try:
            self.assertEqual(process.wait(timeout=3), 0)
        finally:
            observed = owner.finish(process)
        self.assertTrue(observed['complete'])
        self.assertFalse(observed['live_children_killed'])

    def test_live_child_cleanup_is_explicit_failure_evidence(self):
        owner = runner._Descendants()
        process = subprocess.Popen([sys.executable, '-I', '-S', '-c', 'import time; time.sleep(10)'])
        observed = owner.finish(process)
        self.assertTrue(observed['complete'])
        self.assertTrue(observed['observed_echild'])
        self.assertEqual(process.returncode, -signal.SIGKILL)
        self.assertEqual([v['pid'] for v in observed['live_children_killed']], [process.pid])

    def test_caught_signal_remains_in_terminal_owner_record(self):
        owner = runner._Descendants()
        try:
            os.kill(os.getpid(), signal.SIGTERM)
            self.assertEqual(owner.signals, [signal.SIGTERM])
            with self.assertRaises(runner.TypedProgramInterrupted):
                owner.check_interrupted()
        finally:
            observed = owner.finish(None)
        self.assertTrue(observed['complete'])
        self.assertEqual(observed['interrupted_signals'], [signal.SIGTERM])

    def test_memfd_input_is_complete_readonly_and_kernel_sealed(self):
        raw = b'opaque input\x00\xff\n' * 17
        fd = runner._sealed_input(raw)
        try:
            self.assertEqual(os.pread(fd, len(raw) + 1, 0), raw)
            from hepta.hia_program_selfhost import F_GET_SEALS
            self.assertEqual(fcntl.fcntl(fd, F_GET_SEALS), 15)
            self.assertEqual(stat.S_IMODE(os.fstat(fd).st_mode), 0o400)
            with self.assertRaises(OSError) as error:
                os.write(fd, b'x')
            self.assertEqual(error.exception.errno, errno.EPERM)
        finally:
            os.close(fd)

    def test_no_current_worker_cannot_start_a_native_process(self):
        with self.assertRaises(ValueError):
            runner.run_workspace(None, b'{}')
        self.assertTrue(runner._echild())

    def test_empty_mutable_and_oversized_input_never_start(self):
        for value in (b'', bytearray(b'{}'), b'x' * ((8 << 20) + 1)):
            with self.subTest(kind=type(value).__name__, size=len(value)), self.assertRaises(ValueError):
                runner.run_workspace(None, value)
        self.assertTrue(runner._echild())


class ExistingToolContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((SOURCE / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
        cls.old_catalog = json.loads((BEFORE / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
        cls.tools = {t['name']: t for t in cls.catalog['tools']}

    def request(self):
        return {'catalog_sha256': 'a' * 64, 'context': {'id': 'context', 'sha256': 'b' * 64},
                'request_key': 'v6-host-contract', 'change': {'kind': 'import',
                    'format': 'typed-workspace-json.v6', 'source': {
                        'id': 'source', 'sha256': 'c' * 64, 'uri': 'hia://artifacts/source'}}}

    def validate(self, value):
        contract.validate(value, self.tools['hia_candidate']['inputSchema'])

    def test_only_v6_is_added_to_the_three_existing_formats(self):
        for value in ('hia-asm.v1', 'core-json', 'typed-workspace-json.v3', 'typed-workspace-json.v6'):
            request = self.request(); request['change']['format'] = value
            self.validate(request)

    def test_other_typed_versions_still_refuse(self):
        for value in ('typed-workspace-json.v2', 'typed-workspace-json.v4', 'typed-workspace-json.v5',
                      'typed-workspace-json.v7', 'typed-workspace-json', 'hepta.hia.core-workspace.v6'):
            request = self.request(); request['change']['format'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.validate(request)

    def test_manifest_compiler_program_and_authority_are_not_tool_arguments(self):
        for field in ('manifest_path', 'compiler', 'native_selection', 'executable', 'authority'):
            request = self.request(); request['change'][field] = 'caller-selected'
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.validate(request)

    def test_partial_artifact_reference_still_refuses(self):
        request = self.request(); del request['change']['source']['sha256']
        with self.assertRaises(ValueError):
            self.validate(request)

    def test_context_has_no_new_authority_override(self):
        request = self.request(); request['context']['authority'] = 'caller-selected'
        with self.assertRaises(ValueError):
            self.validate(request)

    def test_original_page_bounds_and_closed_fields_are_preserved(self):
        schema = self.tools['hia_describe']['inputSchema']
        contract.validate({'section': 'language', 'language_schema': adapter.WORKSPACE_SCHEMA,
                           'max_bytes': 65536}, schema)
        for changes in ({'max_bytes': 65537}, {'max_bytes': 511}, {'native_selection': 'caller-selected'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                contract.validate({'section': 'language', **changes}, schema)

    def test_eleven_tools_and_all_twenty_two_schema_vocabularies_remain(self):
        self.assertEqual(len(self.catalog['tools']), 11)
        for tool in self.catalog['tools']:
            contract.check_vocabulary(tool['inputSchema'])
            contract.check_vocabulary(tool['outputSchema'])
        for old, new in zip(self.old_catalog['tools'], self.catalog['tools'], strict=True):
            if old['name'] not in ('hia_describe', 'hia_candidate'):
                self.assertEqual(old, new)

    def test_new_discovery_is_an_index_not_an_inline_grammar(self):
        self.assertEqual(adapter.language_catalog(), {'schema': 'hepta.hia.core-workspace.v6',
                                                     'resource': 'typed_program_v6'})
        self.assertLess(len(json.dumps(adapter.language_catalog()).encode()), 110)

    def test_original_v3_semantic_pipeline_body_is_byte_identical(self):
        bodies = []
        for parent in (BEFORE, SOURCE):
            raw = (parent / 'hepta/hia_agent_typed_workspace.py').read_text()
            node = next(n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef) and n.name == 'admit_workspace')
            bodies.append(ast.get_source_segment(raw, node))
        self.assertEqual(*bodies)

    def test_single_image_helper_cap_and_discovery_table_are_unchanged(self):
        for parent in (BEFORE, SOURCE):
            nodes = ast.parse((parent / 'hepta/hia_native_helpers.py').read_text()).body
            values = {n.targets[0].id: n.value for n in nodes if isinstance(n, ast.Assign)
                      and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
            self.assertEqual(ast.dump(values['MAX_IMAGE_BYTES']), ast.dump(ast.parse('1 << 20', mode='eval').body))
        refs = json.loads((BEFORE / 'DISCOVERY-TABLE-UNCHANGED-REFERENCES.json').read_bytes())
        self.assertEqual(refs['original_workspace_bytes'], 73728)
        self.assertFalse(refs['new_v6_index_appended_to_native_table'])
        current = json.loads((BEFORE / 'CURRENT-DISCOVERY-REFERENCES.json').read_bytes())
        self.assertEqual(current['source_commit'], '882a55233bfe557418a545ed233105fa4adb32af')
        for row in current['files']:
            self.assertEqual(sha256((SOURCE / row['path']).read_bytes()).hexdigest(), row['sha256'])
        for row in refs['unchanged_references']:
            self.assertEqual(sha256((BEFORE / row['path']).read_bytes()).hexdigest(), row['sha256'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
