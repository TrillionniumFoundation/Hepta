"""Finite local driver controls; fixture children are not product executions."""
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import os
import select
import subprocess
import sys
import time
import unittest
from unittest import mock

ROOT = Path(__file__).parent
SOURCE_PATH = ROOT / 'mcp_driver.py'
SOURCE = SOURCE_PATH.read_bytes()
SPEC = importlib.util.spec_from_file_location('hia_local_driver_control', SOURCE_PATH)
driver = importlib.util.module_from_spec(SPEC)
exec(compile(SOURCE, str(SOURCE_PATH), 'exec'), driver.__dict__)
OUTPUT = ROOT / 'LOCAL-CONTROL-CAPTURES-v1'


class DriverControls(unittest.TestCase):
    def http_client(self, behavior, count):
        owner = driver.process_owner.WorkflowProcessOwner()
        child = subprocess.Popen([sys.executable, '-I', '-B', str(ROOT / 'http_fixture.py'),
                                  behavior, str(count)], cwd=str(ROOT),
            env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'}, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0, start_new_session=True)
        try:
            readable, _, _ = select.select([child.stdout], [], [], 2)
            self.assertTrue(readable, 'local HTTP fixture did not publish its numeric loopback port')
            line = child.stdout.readline(64)
            self.assertTrue(line.endswith(b'\n'))
            port = int(line)
            client = driver.ObservedLoopbackHTTP(port=port, token=b'local-fixture-private-token',
                capture_directory=OUTPUT / self._testMethodName,
                aggregate_deadline=time.monotonic() + 20)
            return client, child, owner, count
        except BaseException:
            owner.finish(child)
            raise

    def finish_http(self, control):
        client, child, owner, count = control
        report = client.close()
        try:
            child.wait(timeout=2)
        finally:
            owned = owner.finish(child)
        stdout, stderr = child.stdout.read(65536), child.stderr.read(65536)
        child.stdout.close()
        child.stderr.close()
        self.assert_clean_owner({'process_owner': owned})
        self.assertEqual(child.returncode, 0, stderr.decode(errors='replace'))
        self.assertFalse(stderr)
        terminal = json.loads(stdout)
        self.assertEqual(terminal['fixture_connections_accepted'], count)
        self.assertFalse(terminal['HIA_or_Runtime_executed'])
        record = {'driver_terminal': report, 'fixture_owner': owned,
                  'fixture_exit_code': child.returncode, 'fixture_stdout': stdout.decode(),
                  'fixture_stderr': stderr.decode(), 'expected_connections': count}
        with (OUTPUT / (self._testMethodName + '.terminal.json')).open('x') as stream:
            json.dump(record, stream, sort_keys=True, indent=2)
            stream.write('\n')
        return report

    def client(self, mode):
        self.owner = driver.process_owner.WorkflowProcessOwner()
        return driver.ObservedStdio([sys.executable, '-I', '-B', str(ROOT / 'stdio_fixture.py'), mode],
            cwd=str(ROOT), env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'},
            capture_directory=OUTPUT / self._testMethodName,
            aggregate_deadline=time.monotonic() + 20, owner=self.owner)

    def assert_clean_owner(self, report):
        owner = report['process_owner']
        self.assertTrue(owner['complete'])
        self.assertTrue(owner['observed_echild'])
        self.assertFalse(owner['live_children_killed'])
        self.assertFalse(owner['errors'])
        self.assertFalse(owner['interrupted_signals'])

    def test_01_original_call_and_discovery_methods_are_reused_without_rewrite(self):
        self.assertIs(driver.ObservedStdio.call, driver.legacy.MCPStdio.call)
        self.assertIs(driver.ObservedLoopbackHTTP.call, driver.legacy.MCPStdio.call)
        self.assertIs(driver.ObservedStdio.list_tools, driver.legacy.MCPStdio.list_tools)
        self.assertIs(driver.ObservedLoopbackHTTP.list_tools, driver.legacy.MCPStdio.list_tools)
        self.assertEqual((driver.legacy.MAX_CATALOG_PAGES, driver.legacy.MAX_CATALOG_TOOLS,
                          driver.legacy.MAX_CATALOG_BYTES), (128, 4096, 4 * 1024 * 1024))

    def test_02_real_stdio_fixture_initialization_call_discovery_and_clean_eof(self):
        client = self.client('valid')
        try:
            self.assertEqual(client.list_tools()[0]['name'], 'fixture_tool')
            result = client.call('fixture_tool', {})
            self.assertIs(type(result['integer']), int)
            self.assertEqual(result['integer'], 18446744073709551615)
        finally:
            report = client.close()
        self.assertTrue(report['transport_observation_complete'])
        self.assert_clean_owner(report)
        self.assertFalse(report['durable_worker_jobs_terminal_verified'])
        self.assertFalse(report['external_mcp_control_plan_qualified'])

    def test_03_real_stdio_drains_stderr_pressure_without_a_thread(self):
        client = self.client('stderr_pressure')
        try:
            self.assertEqual(client.call('fixture_tool', {})['status'], 'completed')
        finally:
            report = client.close()
        self.assertTrue(report['transport_observation_complete'])
        self.assert_clean_owner(report)
        self.assertEqual(len(client.stderr_head), 65536)
        self.assertGreater(report['capture_seal']['raw_bytes'], 200000)

    def test_04_real_stdio_wrong_typed_id_fences_future_submission(self):
        client = self.client('wrong_id')
        try:
            with self.assertRaises(driver.wire.WireFailure):
                client.rpc('fixture/value', {})
            with self.assertRaises(driver.MCPTransportFailure):
                client.rpc('fixture/value', {})
        finally:
            report = client.close()
        self.assertFalse(report['transport_observation_complete'])
        self.assert_clean_owner(report)

    def test_05_real_stdio_duplicate_terminal_cannot_return_first_success(self):
        client = self.client('duplicate')
        try:
            with self.assertRaises(driver.wire.WireFailure):
                client.rpc('fixture/value', {})
        finally:
            report = client.close()
        self.assertFalse(report['transport_observation_complete'])
        self.assert_clean_owner(report)

    def test_06_real_stdio_truncated_eof_preserves_unknown_outcome(self):
        client = self.client('partial_eof')
        try:
            with self.assertRaises(driver.MCPTransportFailure):
                client.rpc('fixture/value', {})
        finally:
            report = client.close()
        self.assertFalse(report['transport_observation_complete'])
        self.assertFalse(report['protocol_complete'])
        self.assert_clean_owner(report)

    def test_07_real_stdio_dual_envelope_conflict_is_not_text_fallback(self):
        client = self.client('conflict')
        try:
            with self.assertRaises(driver.QualificationFailure):
                client.call('fixture_tool', {})
        finally:
            report = client.close()
        # Transport closure does not turn a rejected semantic observation into
        # product or control-plan success. The expected exception is separate.
        self.assert_clean_owner(report)
        self.assertFalse(report['external_mcp_control_plan_qualified'])

    def test_08_real_stdio_rpc_error_is_the_actual_returned_error_object(self):
        client = self.client('valid')
        try:
            with self.assertRaises(driver.RpcError) as caught:
                client.rpc('fixture/error', {})
            self.assertEqual(caught.exception.error,
                             {'code': -32602, 'message': 'fixture schema refusal'})
            self.assertEqual(caught.exception.response['id'], 2)
        finally:
            report = client.close()
        self.assertTrue(report['transport_observation_complete'])
        self.assert_clean_owner(report)

    def test_09_http_single_declared_length_and_chunked_bodies_decode(self):
        for header, body in [
                (b'HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\n', b'hello'),
                (b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n', b'5\r\nhello\r\n0\r\n\r\n'),
                (b'HTTP/1.0 200 OK\r\n\r\n', b'hello')]:
            with self.subTest(header=header):
                result = driver.decode_http_response(header, body)
                self.assertEqual(result['status'], 200)
                self.assertEqual(result['body'], b'hello')

    def test_10_http_truncation_extra_response_and_ambiguous_framing_refuse(self):
        cases = [
            (b'HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\n', b'hell'),
            (b'HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\n', b'helloEXTRA'),
            (b'HTTP/1.1 200 OK\r\nContent-Length: 0\r\nContent-Length: 4\r\n\r\n', b'abcd'),
            (b'HTTP/1.1 200 OK\r\nContent-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n', b'hello'),
            (b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n', b'5\r\nhell'),
            (b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n', b'0\r\n\r\nEXTRA'),
            (b'HTTP/1.1 200 OK\r\nX: a\r\n folded\r\n\r\n', b''),
            (b'HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\n\r\n', b''),
            (b'HTTP/1.1 200 OK\r\nX: \x00\r\n\r\n', b'')]
        for header, body in cases:
            with self.subTest(header=header, body=body):
                with self.assertRaises(driver.MCPTransportFailure):
                    driver.decode_http_response(header, body)

    def test_11_http_json_and_sse_apply_complete_original_id_sequence(self):
        client = driver.ObservedLoopbackHTTP(port=1, token=b'local-fixture-private-token',
            capture_directory=OUTPUT / self._testMethodName,
            aggregate_deadline=time.monotonic() + 20)
        responses = [
            {'status': 200, 'fields': {'mcp-session-id': b'local-fixture-session',
                 'content-type': b'application/json'}, 'body': driver.wire.json_bytes({
                 'jsonrpc': '2.0', 'id': 1, 'result': {'protocolVersion': '2025-03-26'}})},
            {'status': 202, 'fields': {}, 'body': b''},
            {'status': 200, 'fields': {'content-type': b'text/event-stream'}, 'body':
             b'data: {"jsonrpc":"2.0","method":"notifications/progress","params":{}}\n\n'
             b'data: {"jsonrpc":"2.0","id":2,"result":{"integer":18446744073709551615}}\n\n'}]
        try:
            with mock.patch.object(client, '_exchange', side_effect=responses):
                client.initialize()
                result = client.rpc('fixture/value', {})
                self.assertEqual(result['integer'], 18446744073709551615)
            self.assertEqual(client.session, b'local-fixture-session')
        finally:
            report = client.close()
        self.assertTrue(report['transport_observation_complete'])
        self.assertFalse(report['runtime_process_terminal_verified'])

    def test_12_http_extra_terminal_after_valid_result_fences_submission(self):
        client = driver.ObservedLoopbackHTTP(port=1, token=b'local-fixture-private-token',
            capture_directory=OUTPUT / self._testMethodName,
            aggregate_deadline=time.monotonic() + 20)
        response = {'status': 200, 'fields': {'mcp-session-id': b'fixture',
             'content-type': b'text/event-stream'}, 'body':
             b'data: {"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-03-26"}}\n\n'
             b'data: {"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-03-26"}}\n\n'}
        try:
            with mock.patch.object(client, '_exchange', return_value=response):
                with self.assertRaises(driver.wire.WireFailure):
                    client.initialize()
            self.assertTrue(client.write_failed)
            with self.assertRaises(driver.MCPTransportFailure):
                client.rpc('fixture/value', {})
        finally:
            report = client.close()
        self.assertFalse(report['transport_observation_complete'])

    def test_13_actual_loopback_auth_session_json_chunked_sse_and_secret_exclusion(self):
        control = self.http_client('valid', 7)
        client = control[0]
        try:
            self.assertEqual(client.probe_entry('missing')['status'], 401)
            self.assertEqual(client.probe_entry('wrong')['status'], 401)
            self.assertEqual(client.probe_entry('origin')['status'], 403)
            client.initialize()
            self.assertEqual(client.list_tools()[0]['name'], 'fixture_tool')
            result = client.call('fixture_tool', {})
            self.assertEqual(result['integer'], 18446744073709551615)
            self.assertEqual(client.session, b'local-fixture-session')
        finally:
            report = self.finish_http(control)
        self.assertTrue(report['transport_observation_complete'])
        self.assertFalse(report['runtime_process_terminal_verified'])
        self.assertFalse(report['durable_worker_jobs_terminal_verified'])
        for path in client.journal.directory.iterdir():
            raw = path.read_bytes()
            self.assertNotIn(b'local-fixture-private-token', raw)
            self.assertNotIn(b'local-fixture-session', raw)

    def test_14_actual_loopback_extra_wire_bytes_refuse_current_response(self):
        control = self.http_client('extra', 3)
        client = control[0]
        try:
            client.initialize()
            with self.assertRaises(driver.MCPTransportFailure):
                client.rpc('fixture/value', {})
            self.assertTrue(client.write_failed)
            self.assertIsNone(client.active_socket)
        finally:
            report = self.finish_http(control)
        self.assertFalse(report['transport_observation_complete'])

    def test_15_actual_loopback_duplicate_sse_terminal_cannot_return_first_success(self):
        control = self.http_client('duplicate', 3)
        client = control[0]
        try:
            client.initialize()
            with self.assertRaises(driver.wire.WireFailure):
                client.rpc('fixture/value', {})
            self.assertTrue(client.write_failed)
        finally:
            report = self.finish_http(control)
        self.assertFalse(report['transport_observation_complete'])

    def test_16_actual_loopback_cannot_replace_an_initialized_session(self):
        control = self.http_client('session_change', 3)
        client = control[0]
        try:
            client.initialize()
            with self.assertRaises(driver.MCPTransportFailure):
                client.rpc('fixture/value', {})
            self.assertEqual(client.session, b'local-fixture-session')
            self.assertTrue(client.write_failed)
        finally:
            report = self.finish_http(control)
        self.assertFalse(report['transport_observation_complete'])

    def test_17_actual_loopback_header_evidence_failure_closes_socket_and_refuses_same_rpc(self):
        control = self.http_client('valid', 1)
        client = control[0]
        record = client.journal.record

        def fail_header_digest(label, raw):
            if label == 'http.response.header.byte_digest':
                raise driver.wire.WireFailure('injected header evidence failure')
            return record(label, raw)

        try:
            with mock.patch.object(client.journal, 'record', side_effect=fail_header_digest):
                # Call just the original initialize RPC: v1 returned its result
                # despite the finally evidence failure; notify is not involved.
                with self.assertRaises(driver.MCPTransportFailure):
                    client.rpc('initialize', {'protocolVersion': '2025-03-26', 'capabilities': {}})
            self.assertIsNone(client.active_socket)
            self.assertTrue(client.write_failed)
            with self.assertRaises(driver.MCPTransportFailure):
                client.rpc('fixture/value', {})
        finally:
            report = self.finish_http(control)
        self.assertFalse(report['transport_observation_complete'])


if __name__ == '__main__':
    OUTPUT.mkdir(mode=0o700)
    sources = {p.name: p.read_bytes() for p in ROOT.iterdir() if p.suffix == '.py'}
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(DriverControls)
    ids = [test.id() for test in suite]
    stream = io.StringIO()
    real_popen = subprocess.Popen
    real_socket = driver.socket.socket
    with mock.patch.object(driver.subprocess, 'Popen', wraps=real_popen) as child_calls, \
         mock.patch.object(driver.socket, 'socket', wraps=real_socket) as sockets:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    assert SOURCE_PATH.read_bytes() == SOURCE
    assert all((ROOT / name).read_bytes() == raw for name, raw in sources.items())
    report = {'schema': 'hepta.audit.external-driver-local-controls.v1',
        'status': 'PASS_LOCAL_DRIVER_CONTROLS_ONLY' if result.wasSuccessful() else 'FAILED_LOCAL_DRIVER_CONTROLS',
        'methods_executed': result.testsRun, 'method_ids': ids,
        'errors': [(test.id(), error) for test, error in result.errors],
        'failures': [(test.id(), error) for test, error in result.failures],
        'skips': [(test.id(), reason) for test, reason in result.skipped],
        'raw_unittest_log': stream.getvalue(),
        'local_python': sys.version, 'isolated': sys.flags.isolated,
        'dont_write_bytecode': sys.dont_write_bytecode,
        'local_fixture_subprocesses_started': child_calls.call_count,
        'local_numeric_loopback_client_socket_attempts': sockets.call_count,
        'HIA_or_Runtime_product_executions': 0, 'external_MCP_qualification': False,
        'original_43_or_proposed_55_group_results_replaced': False,
        'http_fixture_mode': 'five local fixture children and 17 client loopback connections; no real Runtime/Worker/HIA',
        'source_before_after_equal': True,
        'sources': {name: {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
                    for name, raw in sorted(sources.items())}}
    print(json.dumps(report, sort_keys=True, indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 1)
