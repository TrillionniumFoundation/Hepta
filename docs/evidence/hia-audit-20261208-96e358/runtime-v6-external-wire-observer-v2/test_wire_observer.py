"""Local adversarial byte vectors; no network, process, Worker or HIA execution."""
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

MODULE = Path(__file__).with_name('wire_observer.py')
SOURCE = MODULE.read_bytes()
SPEC = importlib.util.spec_from_file_location('fixed_external_wire_observer', MODULE)
wire = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wire)


def initialize():
    return {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
            'params': {'protocolVersion': '2025-03-26', 'capabilities': {}}}


def initialized_response():
    return {'jsonrpc': '2.0', 'id': 1,
            'result': {'protocolVersion': '2025-03-26', 'capabilities': {}}}


def notification():
    return {'jsonrpc': '2.0', 'method': 'notifications/initialized', 'params': {}}


def request(request_id=2):
    return {'jsonrpc': '2.0', 'id': request_id, 'method': 'tools/call',
            'params': {'name': 'hia_describe', 'arguments': {'section': 'manifest'}}}


def response(request_id=2):
    return {'jsonrpc': '2.0', 'id': request_id, 'result': {'value': 42}}


def domain(status='completed'):
    return {'contract_version': wire.HIA_CONTRACT, 'status': status, 'version': 18446744073709551615}


def envelope(value=None):
    value = domain() if value is None else value
    return {'structuredContent': value,
            'content': [{'type': 'text', 'text': wire.json_bytes(value).decode()}],
            'isError': value['status'] in ('rejected', 'unknown')}


def ready():
    seq = wire.RpcSequence()
    seq.outgoing(initialize())
    seq.incoming(initialized_response())
    seq.outgoing(notification())
    return seq


class ObserverControls(unittest.TestCase):
    def reject(self, callback, *args, **kwargs):
        with self.assertRaises(wire.WireFailure):
            callback(*args, **kwargs)

    def test_01_non_json_duplicate_nonfinite_and_non_utf8_are_refused(self):
        for raw in (b'not json', b'{"a":1,"a":2}', b'NaN', b'Infinity',
                    b'{"a":1e999}', b'\xff', '{"a":1}'.encode('utf-16'),
                    b'{"a":1} {"a":2}', b'{"a":"\\ud800"}'):
            with self.subTest(raw=raw):
                self.reject(wire.strict_json, raw)

    def test_02_uint64_values_are_parsed_without_double_rounding(self):
        value = wire.strict_json(b'{"fingerprint":16409383798985789505,"version":18446744073709551615}')
        self.assertIs(type(value['fingerprint']), int)
        self.assertEqual(value['fingerprint'], 16409383798985789505)
        self.assertEqual(value['version'], (1 << 64) - 1)

    def test_03_bool_float_and_string_do_not_compare_as_integer_identity(self):
        for right in (True, 1.0, '1'):
            self.assertFalse(wire.exact_equal({'id': [1]}, {'id': [right]}))
        self.assertTrue(wire.exact_equal({'b': 2, 'a': 1}, {'a': 1, 'b': 2}))

    def test_04_strict_dual_preserves_accepted_without_inventing_completion(self):
        value = domain('accepted')
        self.assertEqual(wire.hia_envelope(envelope(value)), value)
        self.assertNotEqual(wire.hia_envelope(envelope(value))['status'], 'completed')

    def test_05_all_status_error_relations_are_checked(self):
        for status in ('completed', 'accepted', 'rejected', 'unknown'):
            with self.subTest(status=status):
                value = envelope(domain(status))
                self.assertEqual(wire.hia_envelope(value)['status'], status)
                value['isError'] = not value['isError']
                self.reject(wire.hia_envelope, value)
        value = envelope()
        value['isError'] = 0
        self.reject(wire.hia_envelope, value)

    def test_06_structured_text_conflict_is_refused_in_every_mode(self):
        for mode in wire.ENVELOPE_MODES:
            with self.subTest(mode=mode):
                value = envelope()
                changed = domain()
                changed['version'] -= 1
                value['content'][0]['text'] = wire.json_bytes(changed).decode()
                self.reject(wire.hia_envelope, value, mode=mode)

    def test_07_present_invalid_structured_never_falls_back_to_good_text(self):
        for mode in wire.ENVELOPE_MODES:
            value = envelope()
            value['structuredContent'] = None
            self.reject(wire.hia_envelope, value, mode=mode)

    def test_08_compatibility_modes_are_explicit_and_do_not_change_strict_dual(self):
        value = envelope()
        del value['structuredContent']
        self.assertEqual(wire.hia_envelope(value, mode='text_only_compat'), domain())
        self.reject(wire.hia_envelope, value)
        value = envelope()
        value['content'] = []
        self.assertEqual(wire.hia_envelope(value, mode='structured_optional_text'), domain())
        self.reject(wire.hia_envelope, value)
        self.reject(wire.hia_envelope, value, mode='text_only_compat')

    def test_09_text_duplicate_keys_and_invalid_fixed_profile_text_are_not_skipped(self):
        for mode in wire.ENVELOPE_MODES:
            value = envelope()
            value['content'][0]['text'] = '{"status":"completed","status":"rejected"}'
            self.reject(wire.hia_envelope, value, mode=mode)
        value = envelope()
        value['content'].append({'type': 'text', 'text': 'not a JSON mirror'})
        self.reject(wire.hia_envelope, value)

    def test_10_all_readable_text_mirrors_must_agree(self):
        value = envelope()
        value['content'].append(dict(value['content'][0]))
        self.assertEqual(wire.hia_envelope(value), domain())
        value['content'].append({'type': 'text', 'text': '42'})
        for mode in wire.ENVELOPE_MODES:
            self.reject(wire.hia_envelope, value, mode=mode)

    def test_11_wrong_response_id_and_type_are_refused(self):
        for wrong in (True, 2.0, '2', 3, None):
            with self.subTest(wrong=wrong):
                seq = ready()
                seq.outgoing(request())
                self.reject(seq.incoming, response(wrong))

    def test_12_initialize_and_single_request_order_are_enforced(self):
        seq = wire.RpcSequence()
        self.reject(seq.outgoing, request())
        self.reject(seq.outgoing, notification())
        seq.outgoing(initialize())
        self.reject(seq.outgoing, request())
        self.reject(seq.outgoing, notification())
        seq.incoming(initialized_response())
        self.reject(seq.outgoing, request())
        seq.outgoing(notification())
        self.reject(seq.outgoing, initialize())

    def test_13_notifications_do_not_complete_a_request_and_duplicate_terminal_fails(self):
        seq = ready()
        seq.outgoing(request())
        self.assertEqual(seq.incoming({'jsonrpc': '2.0', 'method': 'notifications/progress',
                                      'params': {'progress': 1}})['kind'], 'notification')
        self.assertIsNotNone(seq.pending)
        self.assertEqual(seq.incoming(response())['kind'], 'result')
        self.reject(seq.incoming, response())
        self.reject(seq.outgoing, request())

    def test_14_unmatched_extra_and_malformed_response_frames_fail(self):
        bad = [[], {'jsonrpc': '2.0', 'id': 2},
               {'jsonrpc': '2.0', 'id': 2, 'result': {}, 'error': {}},
               {'jsonrpc': '2.0', 'id': 2, 'error': {'code': True, 'message': 'x'}},
               {'jsonrpc': '2.0', 'id': 2, 'method': 'sampling/createMessage'}]
        for value in bad:
            seq = ready()
            seq.outgoing(request())
            self.reject(seq.incoming, value)
        self.reject(ready().incoming, response())

    def test_15_protocol_error_is_a_terminal_rpc_observation_not_a_successful_hia_result(self):
        seq = ready()
        seq.outgoing(request())
        result = seq.incoming({'jsonrpc': '2.0', 'id': 2,
                               'error': {'code': -32602, 'message': 'invalid arguments'}})
        self.assertEqual(result['kind'], 'error')
        seq.finish()

    def test_16_ndjson_fragmentation_and_truncated_extra_data(self):
        framer = wire.NdjsonFramer()
        raw = wire.json_bytes({'jsonrpc': '2.0', 'method': 'notifications/log', 'params': {'s': '汉'}}) + b'\n'
        split = raw.index('汉'.encode()) + 1
        self.assertEqual(framer.feed(raw[:split]), [])
        self.assertEqual(len(framer.feed(raw[split:])), 1)
        framer.finish()
        self.reject(framer.feed, b'{}\n')
        framer = wire.NdjsonFramer()
        self.assertEqual(framer.feed(b'{"jsonrpc":"2.0"}'), [])
        self.reject(framer.finish)
        self.reject(wire.NdjsonFramer().feed, b'{}\nnot-json\n')

    def test_17_frame_capacity_is_not_increased(self):
        too_large = b'x' * (wire.MAX_FRAME_BYTES + 1)
        self.reject(wire.NdjsonFramer().feed, too_large)
        self.reject(wire.SseFramer().feed, too_large)
        self.reject(wire.JsonBodyFramer().feed, too_large)

    def test_18_sse_crlf_fragments_bom_comments_and_multiline_json(self):
        framer = wire.SseFramer()
        self.assertEqual(framer.feed(b'\xef\xbb\xbf:keepalive\r'), [])
        self.assertEqual(framer.feed(b'\nid: e1\r\nevent: message\r\ndata: {"jsonrpc":"2.0",\r'), [])
        self.assertEqual(framer.feed(b'\ndata: "id":2,"result":{}}\r\n\r'), [])
        self.assertEqual(framer.feed(b'\n'), [{'jsonrpc': '2.0', 'id': 2, 'result': {}}])
        self.assertEqual(framer.last_event_id, b'e1')
        self.assertEqual(framer.finish(), [])

    def test_19_sse_bare_cr_at_eof_is_a_delimiter(self):
        framer = wire.SseFramer()
        self.assertEqual(framer.feed(b'data: {"jsonrpc":"2.0","id":2,"result":{}}\r\r'), [])
        self.assertEqual(framer.finish(), [{'jsonrpc': '2.0', 'id': 2, 'result': {}}])

    def test_20_sse_truncation_bad_utf8_or_non_mcp_event_never_pass(self):
        framer = wire.SseFramer()
        framer.feed(b'data: {"jsonrpc":"2.0","id":2,"result":{}}\n')
        self.reject(framer.finish)
        self.reject(wire.SseFramer().feed, b'data: \xff\n\n')
        self.reject(wire.SseFramer().feed, b'event: other\ndata: {}\n\n')
        self.reject(wire.SseFramer().feed, b'data: [DONE]\n\n')

    def test_21_http_json_requires_complete_single_body(self):
        framer = wire.JsonBodyFramer()
        raw = wire.json_bytes(response())
        self.assertEqual(framer.feed(raw[:7]), [])
        self.assertEqual(framer.feed(raw[7:]), [])
        self.assertEqual(framer.finish(), [response()])
        self.reject(framer.finish)
        for raw in (b'{"x":', b'{}{}', b''):
            framer = wire.JsonBodyFramer()
            framer.feed(raw)
            self.reject(framer.finish)

    def test_22_capture_intent_and_supplied_response_bytes_are_fsynced_and_sealed(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = wire.CaptureJournal(Path(directory) / 'capture')
            try:
                observed = wire.ObservedBytes(journal, framing='stdio')
                outgoing, record = observed.outgoing(initialize())
                self.assertEqual((journal.directory / record['raw_file']).read_bytes(), outgoing)
                observed.incoming(wire.json_bytes(initialized_response()) + b'\n')
                observed.outgoing(notification())
                observed.outgoing(request())
                observed.incoming(wire.json_bytes(response()) + b'\n')
                observed.finish()
                self.assertTrue(observed.capture_seal['all_supplied_bytes_and_records_reread'])
                self.assertFalse(observed.capture_seal['transport_process_terminal_verified'])
                self.assertFalse(observed.capture_seal['remote_operation_completion_inferred'])
                self.reject(observed.incoming, b'{}\n')
                self.reject(journal.record, 'late.raw', b'x')
            finally:
                journal.close()

    def test_23_invalid_raw_is_retained_before_parsing(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = wire.CaptureJournal(Path(directory) / 'capture')
            try:
                observed = wire.ObservedBytes(journal, framing='stdio')
                observed.outgoing(initialize())
                self.reject(observed.incoming, b'{"id":1,"id":2}\n')
                self.assertEqual((journal.directory / '00000002.bin').read_bytes(), b'{"id":1,"id":2}\n')
                self.assertTrue(observed.failed)
                self.reject(observed.finish)
            finally:
                journal.close()

    def test_24_two_terminals_in_one_chunk_cannot_leak_the_first_success(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = wire.CaptureJournal(Path(directory) / 'capture')
            try:
                observed = wire.ObservedBytes(journal, framing='stdio')
                observed.outgoing(initialize())
                observed.incoming(wire.json_bytes(initialized_response()) + b'\n')
                observed.outgoing(notification())
                observed.outgoing(request())
                raw = (wire.json_bytes(response()) + b'\n') * 2
                self.reject(observed.incoming, raw)
                self.assertEqual((journal.directory / '00000005.bin').read_bytes(), raw)
                self.assertTrue(observed.failed)
            finally:
                journal.close()

    def test_25_capture_capacity_and_fsync_failure_fence_further_intents(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = wire.CaptureJournal(Path(directory) / 'small', max_bytes=3)
            try:
                journal.record('raw', b'abc')
                self.reject(journal.record, 'raw', b'd')
                self.assertTrue(journal.failed)
                self.reject(journal.seal)
            finally:
                journal.close()
            journal = wire.CaptureJournal(Path(directory) / 'fsync')
            try:
                observed = wire.ObservedBytes(journal, framing='stdio')
                with mock.patch.object(wire.os, 'fsync', side_effect=OSError('injected fsync failure')):
                    with self.assertRaises(OSError):
                        observed.outgoing(initialize())
                self.assertTrue(observed.failed)
                self.assertTrue(journal.failed)
                self.reject(observed.outgoing, initialize())
            finally:
                journal.close()

    def test_26_changed_missing_and_extra_capture_files_prevent_a_seal(self):
        for mutation in ('bytes', 'missing', 'extra', 'metadata', 'fifo'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                journal = wire.CaptureJournal(Path(directory) / 'capture')
                try:
                    journal.record('raw', b'abc')
                    raw = journal.directory / '00000001.bin'
                    if mutation == 'bytes':
                        raw.write_bytes(b'xyz')
                    elif mutation == 'missing':
                        raw.unlink()
                    elif mutation == 'extra':
                        (journal.directory / 'unexpected').write_bytes(b'x')
                    elif mutation == 'metadata':
                        (journal.directory / '00000001.json').write_bytes(b'{}\n')
                    else:
                        raw.unlink()
                        os.mkfifo(raw, 0o600)
                    self.reject(journal.seal)
                    self.assertTrue(journal.failed)
                finally:
                    journal.close()

    def test_27_eof_with_original_request_pending_is_unknown(self):
        seq = ready()
        seq.outgoing(request())
        self.reject(seq.finish)
        framer = wire.NdjsonFramer()
        framer.feed(b'{"jsonrpc":"2.0","id":2,"result":')
        self.reject(framer.finish)

    def test_28_observer_adds_no_128_level_limit_to_legacy_bounded_json(self):
        raw = b'[' * 256 + b'18446744073709551615' + b']' * 256
        first, second = wire.strict_json(raw), wire.strict_json(raw)
        self.assertTrue(wire.exact_equal(first, second))
        self.assertLess(len(raw), wire.MAX_FRAME_BYTES)

    def test_29_renamed_capture_retains_fd_bytes_but_cannot_seal_declared_path(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = wire.CaptureJournal(Path(directory) / 'capture')
            try:
                journal.record('raw', b'original bytes')
                moved = Path(directory) / 'moved'
                journal.directory.rename(moved)
                self.assertEqual((moved / '00000001.bin').read_bytes(), b'original bytes')
                self.assertFalse(journal.directory.exists())
                self.reject(journal.seal)
                self.assertTrue(journal.failed)
                self.reject(journal.record, 'late.raw', b'late')
            finally:
                journal.close()

    def test_30_replacement_capture_cannot_seal_old_retained_fd_at_new_path(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = wire.CaptureJournal(Path(directory) / 'capture')
            try:
                journal.record('raw', b'original bytes')
                moved = Path(directory) / 'moved'
                journal.directory.rename(moved)
                journal.directory.mkdir(mode=0o700)
                self.assertEqual((moved / '00000001.bin').read_bytes(), b'original bytes')
                self.assertEqual(list(journal.directory.iterdir()), [])
                self.reject(journal.seal)
                self.assertTrue(journal.failed)
            finally:
                journal.close()

    def test_31_renamed_or_replaced_ancestor_fences_the_complete_parent_chain(self):
        for replace in (False, True):
            with self.subTest(replace=replace), tempfile.TemporaryDirectory() as directory:
                ancestor = Path(directory) / 'ancestor'
                parent = ancestor / 'parent'
                parent.mkdir(parents=True)
                journal = wire.CaptureJournal(parent / 'capture')
                try:
                    journal.record('raw', b'original bytes')
                    moved = Path(directory) / 'moved'
                    ancestor.rename(moved)
                    if replace:
                        parent.mkdir(parents=True)
                    self.assertEqual((moved / 'parent/capture/00000001.bin').read_bytes(), b'original bytes')
                    self.reject(journal.seal)
                    self.assertTrue(journal.failed)
                finally:
                    journal.close()

    def test_32_path_change_during_final_inventory_is_checked_after_all_readbacks(self):
        for target in ('capture', 'ancestor'):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as directory:
                ancestor = Path(directory) / 'ancestor'
                parent = ancestor / 'parent'
                parent.mkdir(parents=True)
                journal = wire.CaptureJournal(parent / 'capture')
                try:
                    journal.record('raw', b'original bytes')
                    real_listdir = wire.os.listdir
                    calls = 0

                    def mutate_at_final_inventory(fd):
                        nonlocal calls
                        names = real_listdir(fd)
                        if fd == journal.descriptor:
                            calls += 1
                            if calls == 2:
                                old = journal.directory if target == 'capture' else ancestor
                                old.rename(Path(directory) / 'moved')
                                old.mkdir(mode=0o700)
                        return names

                    with mock.patch.object(wire.os, 'listdir', side_effect=mutate_at_final_inventory):
                        self.reject(journal.seal)
                    self.assertEqual(calls, 2)
                    self.assertTrue(journal.failed)
                    self.assertFalse(journal.sealed)
                finally:
                    journal.close()


if __name__ == '__main__':
    before = hashlib.sha256(SOURCE).hexdigest()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ObserverControls)
    identifiers = [test.id() for test in suite]
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    assert MODULE.read_bytes() == SOURCE
    report = {'schema': 'hepta.audit.external-wire-local-byte-controls.v1',
              'status': 'PASS_LOCAL_BYTE_CONTROLS_ONLY' if result.wasSuccessful() else 'FAILED_LOCAL_BYTE_CONTROLS',
              'source_sha256': before, 'test_source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'methods_executed': result.testsRun, 'method_ids': identifiers,
              'failures': [(test.id(), detail) for test, detail in result.failures],
              'errors': [(test.id(), detail) for test, detail in result.errors],
              'skips': [(test.id(), reason) for test, reason in result.skipped],
              'raw_unittest_log': stream.getvalue(), 'source_before_after_equal': True,
              'local_python_version': sys.version, 'isolated': sys.flags.isolated,
              'dont_write_bytecode': sys.dont_write_bytecode,
              'network_connections': 0, 'subprocesses_started': 0, 'HIA_program_executions': 0,
              'external_MCP_qualification': False, 'original_43_group_results_replaced': False}
    print(json.dumps(report, sort_keys=True, indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 1)
