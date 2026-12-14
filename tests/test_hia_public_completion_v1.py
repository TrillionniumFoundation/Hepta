"""Offline public-completion contract controls; no live model or network."""
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.provider_adapter import public_completion_v1 as entry

KEY = 'offline-fixture-not-a-live-credential'


def configuration():
    return {'schema': entry.CONFIG_SCHEMA,
            'model': {'provider': 'openai', 'name': 'offline-fixture',
                      'revision': 'offline-fixture-2026-01-01'},
            'budget': {'input_tokens': 4096, 'output_tokens': 128,
                       'total_tokens': 8192, 'wall_seconds': 5}}


def response():
    return {'id': 'chatcmpl-offline', 'object': 'chat.completion',
            'model': configuration()['model']['revision'],
            'choices': [{'index': 0, 'finish_reason': 'stop',
                         'message': {'role': 'assistant', 'content': '{"assembly":"READY"}'}}],
            'usage': {'prompt_tokens': 31, 'completion_tokens': 17, 'total_tokens': 48,
                      'prompt_tokens_details': {'cached_tokens': 8},
                      'completion_tokens_details': {'reasoning_tokens': 9}}}


class Clock:
    def __init__(self):
        self.value = 0.0
    def __call__(self):
        return self.value
    def advance(self, seconds):
        self.value += seconds


class FixtureTransport:
    def __init__(self, value=None, *, request_id='req-offline-1', error=None, after=None):
        self.value = response() if value is None else value
        self.request_id, self.error, self.after = request_id, error, after
        self.calls = []
    def request(self, payload, key, deadline, pending):
        self.calls.append(deepcopy(payload))
        pending['request_id'] = self.request_id
        if self.after is not None:
            self.after()
        if self.error is not None:
            raise self.error
        return deepcopy(self.value)


class HTTPFixture:
    def __init__(self, body, *, status=200, remaining=0):
        self.body, self.offset, self.status = body, 0, status
        self.length = len(body) + remaining
        self.closed = False
        self.connections = []
    def isclosed(self):
        return self.offset == len(self.body)
    def getheader(self, name):
        return 'req-offline-http' if name == 'x-request-id' else None
    def read(self, amount):
        part = self.body[self.offset:self.offset + amount]
        self.offset += len(part)
        self.length -= len(part)
        return part
    def close(self):
        self.closed = True
    def factory(self, host, port, *, timeout, context):
        fixture = self
        class Connection:
            def __init__(self):
                self.host, self.port = host, port
                self.timeout, self.context = timeout, context
                self.requests, self.timeouts = [], []
                self.sock, self.closed = self, False
            def connect(self):
                pass
            def settimeout(self, value):
                self.timeouts.append(value)
            def request(self, method, route, *, body, headers):
                self.requests.append((method, route, body, headers))
            def getresponse(self):
                return fixture
            def close(self):
                self.closed = True
        connection = Connection()
        self.connections.append(connection)
        return connection


class PublicCompletionOfflineTests(unittest.TestCase):
    def setUp(self):
        self.network_guard = mock.patch.object(
            entry.protocol.http.client, 'HTTPSConnection',
            side_effect=AssertionError('offline controls must not open a connection'))
        self.network_guard.start()
        self.addCleanup(self.network_guard.stop)

    def observe(self, transport=None, *, config=None, clock=None, environment=None):
        return entry.exercise_offline(
            configuration() if config is None else config,
            FixtureTransport() if transport is None else transport,
            environment={'OPENAI_API_KEY': KEY} if environment is None else environment,
            clock=Clock() if clock is None else clock)

    def test_prepare_is_deterministic_public_and_does_not_read_key(self):
        class NoEnvironment:
            def get(self, *args):
                raise AssertionError('prepare read environment')
        with mock.patch.object(entry.os, 'environ', NoEnvironment()), mock.patch.object(
                entry.protocol, 'OpenAITransport', side_effect=AssertionError('live transport')):
            plan = entry.prepare(configuration())
            self.assertEqual(plan, entry.prepare(configuration()))
        self.assertEqual(plan['status'], 'PREPARED_ONLY')
        self.assertEqual(plan['model_calls_started'], 0)
        self.assertFalse(plan['key_presence_checked'])
        self.assertEqual(plan['original_cli_pilot_status'], 'HOLD_UNCHANGED')
        payload, _ = entry.payload_for(configuration())
        self.assertEqual(set(payload),
                         {'model', 'messages', 'max_completion_tokens', 'n', 'stream', 'store'})
        self.assertNotIn(str(ROOT), json.dumps(payload))
        self.assertNotIn(KEY, json.dumps(payload))

    def test_closed_dated_configuration_and_finite_budgets(self):
        cases = []
        for field, value in [('revision', 'offline-fixture-latest'),
                             ('revision', 'offline-fixture-2026-02-30'),
                             ('provider', 'unconfigured-provider')]:
            candidate = configuration()
            candidate['model'][field] = value
            cases.append(candidate)
        for field, value in [('input_tokens', True), ('output_tokens', 0),
                             ('total_tokens', 8193), ('wall_seconds', float('nan')),
                             ('wall_seconds', float('inf')), ('wall_seconds', True),
                             ('wall_seconds', 61)]:
            candidate = configuration()
            candidate['budget'][field] = value
            cases.append(candidate)
        candidate = configuration()
        candidate['credential'] = KEY
        cases.append(candidate)
        for index, candidate in enumerate(cases):
            with self.subTest(index=index), self.assertRaises(entry.PublicCompletionError) as caught:
                entry.prepare(candidate)
            self.assertEqual(caught.exception.code, 'E_PUBLIC_CONFIG')
        candidate = configuration()
        candidate['budget']['input_tokens'] = 1
        with self.assertRaises(entry.PublicCompletionError) as caught:
            entry.prepare(candidate)
        self.assertEqual(caught.exception.code, 'E_PUBLIC_INPUT_BUDGET')

    def test_config_file_requires_complete_utf8_unique_fields_and_ordinary_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'config.json'
            good = entry.protocol.canonical(configuration())
            path.write_bytes(good)
            self.assertEqual(entry.load_config(path), configuration())
            for content in (b'\xff', good[:-1], b'{"schema":"x","schema":"y"}',
                            b' ' * (entry.MAX_CONFIG_BYTES + 1)):
                path.write_bytes(content)
                with self.assertRaises(entry.PublicCompletionError) as caught:
                    entry.load_config(path)
                self.assertEqual(caught.exception.code, 'E_PUBLIC_CONFIG')
            path.write_bytes(good)
            alias = Path(directory) / 'alias.json'
            alias.symlink_to(path)
            with self.assertRaises(entry.PublicCompletionError):
                entry.load_config(alias)

    def test_wrong_or_changed_plan_stops_before_transport(self):
        config = configuration()
        plan = entry.prepare(config)
        with mock.patch.object(entry.protocol, 'OpenAITransport',
                               side_effect=AssertionError('live transport')):
            with self.assertRaises(entry.PublicCompletionError) as caught:
                entry.execute(config, '0' * 64)
            self.assertEqual(caught.exception.code, 'E_PUBLIC_PLAN')
            altered = deepcopy(plan['source_files'])
            altered['public_completion_v1.py']['sha256'] = 'f' * 64
            with mock.patch.object(entry, 'source_identity', return_value=altered):
                with self.assertRaises(entry.PublicCompletionError) as caught:
                    entry.execute(config, plan['plan_sha256'])
            self.assertEqual(caught.exception.code, 'E_PUBLIC_PLAN')

    def test_missing_or_invalid_key_never_dispatches(self):
        for environment in ({}, {'OPENAI_API_KEY': ''}, {'OPENAI_API_KEY': 'bad key'}):
            transport = FixtureTransport()
            result = self.observe(transport, environment=environment)
            self.assertEqual(transport.calls, [])
            self.assertEqual(result['status'], 'HOLD')
            self.assertEqual(result['error']['code'], 'E_PUBLIC_KEY')
            self.assertEqual(result['transport_attempts'], 0)
            self.assertIsNone(result['provider_usage'])
            self.assertEqual(result['cost_status'], 'NOT_REQUESTED')

    def test_full_usage_preserves_reasoning_and_cached_details_without_double_count(self):
        result = self.observe()
        self.assertEqual(result['status'], 'OFFLINE_TEST_VALIDATED')
        self.assertTrue(result['offline_response_validated'])
        self.assertFalse(result['provider_response_accepted'])
        self.assertEqual(result['evidence_mode'], 'OFFLINE_TEST_ONLY')
        self.assertEqual(result['transport_attempts'], 1)
        self.assertEqual(result['provider_usage']['raw_usage'], response()['usage'])
        self.assertEqual(result['provider_usage']['total_tokens'], 48)
        self.assertIsNone(result['monetary_cost'])
        self.assertFalse(result['independent_billing_attestation'])

    def test_invalid_usage_never_becomes_zero_cost_or_a_valid_receipt(self):
        cases = []
        value = response()
        del value['usage']
        cases.append(value)
        for field, changed in [('prompt_tokens', True), ('completion_tokens', -1),
                               ('total_tokens', 49)]:
            value = response()
            value['usage'][field] = changed
            cases.append(value)
        value = response()
        value['usage']['completion_tokens_details']['reasoning_tokens'] = -1
        cases.append(value)
        value = response()
        value['usage']['secret'] = None
        cases.append(value)
        for value in cases:
            result = self.observe(FixtureTransport(value))
            self.assertEqual(result['status'], 'HOLD')
            self.assertEqual(result['error']['code'], 'E_PUBLIC_USAGE')
            self.assertFalse(result['usage_complete'])
            self.assertIsNone(result['provider_usage'])
            self.assertEqual(result['cost_status'], 'UNKNOWN')
            self.assertEqual(result['transport_attempts'], 1)

    def test_model_and_request_identity_are_not_inferred(self):
        value = response()
        value['model'] = 'different-revision-2026-01-01'
        result = self.observe(FixtureTransport(value))
        self.assertEqual(result['error']['code'], 'E_PUBLIC_MODEL')
        self.assertIsNone(result['provider_usage'])
        for request_id in (None, '', 'invalid request id'):
            result = self.observe(FixtureTransport(request_id=request_id))
            self.assertEqual(result['error']['code'], 'E_PUBLIC_REQUEST_ID')
            self.assertEqual(result['cost_status'], 'UNKNOWN')

    def test_over_budget_response_keeps_complete_server_usage(self):
        config = configuration()
        config['budget']['output_tokens'] = 8
        result = self.observe(config=config)
        self.assertEqual(result['error']['code'], 'E_PUBLIC_TOKEN_BUDGET')
        self.assertEqual(result['status'], 'HOLD')
        self.assertTrue(result['usage_complete'])
        self.assertEqual(result['provider_usage']['raw_usage'], response()['usage'])
        self.assertIsNone(result['monetary_cost'])

    def test_content_tool_and_incomplete_finish_rejections_keep_usage(self):
        cases = []
        for content in ('READY', '{"assembly":"OTHER"}', '{"assembly":"READY","extra":1}'):
            value = response()
            value['choices'][0]['message']['content'] = content
            cases.append(value)
        for field, content in [('tool_calls', []), ('function_call', None),
                               ('refusal', 'declined')]:
            value = response()
            value['choices'][0]['message'][field] = content
            cases.append(value)
        value = response()
        value['choices'][0]['finish_reason'] = 'length'
        cases.append(value)
        for value in cases:
            result = self.observe(FixtureTransport(value))
            self.assertEqual(result['error']['code'], 'E_PUBLIC_RESPONSE')
            self.assertEqual(result['status'], 'HOLD')
            self.assertEqual(result['provider_usage']['raw_usage'], response()['usage'])
            self.assertFalse(result['provider_response_accepted'])

    def test_deadlines_before_dispatch_and_after_response_keep_distinct_accounting(self):
        clock = Clock()
        class ExpiringEnvironment:
            def get(self, name):
                clock.advance(6)
                return KEY
        transport = FixtureTransport()
        result = self.observe(transport, clock=clock, environment=ExpiringEnvironment())
        self.assertEqual(transport.calls, [])
        self.assertEqual(result['cost_status'], 'NOT_REQUESTED')
        self.assertEqual(result['error']['code'], 'E_PUBLIC_WALL_BUDGET')
        clock = Clock()
        result = self.observe(FixtureTransport(after=lambda: clock.advance(6)), clock=clock)
        self.assertEqual(result['status'], 'HOLD')
        self.assertEqual(result['error']['code'], 'E_PUBLIC_WALL_BUDGET')
        self.assertTrue(result['usage_complete'])
        self.assertEqual(result['provider_usage']['total_tokens'], 48)

    def test_transport_failure_is_unknown_with_one_attempt_and_no_retry(self):
        transport = FixtureTransport(error=entry.protocol.AdapterError('E_OPENAI_TRANSPORT'))
        result = self.observe(transport)
        self.assertEqual(len(transport.calls), 1)
        self.assertEqual(result['error']['code'], 'E_OPENAI_TRANSPORT')
        self.assertEqual(result['cost_status'], 'UNKNOWN')
        self.assertIsNone(result['provider_usage'])

    def test_credential_material_is_withheld_from_observations(self):
        value = response()
        value['choices'][0]['message']['content'] = KEY
        result = self.observe(FixtureTransport(value))
        self.assertEqual(result['status'], 'HOLD')
        self.assertEqual(result['error']['code'], 'E_PUBLIC_SECRET')
        self.assertNotIn(KEY.encode(), entry.protocol.canonical(result))
        result = self.observe(FixtureTransport(request_id=KEY))
        self.assertNotIn(KEY.encode(), entry.protocol.canonical(result))
        self.assertEqual(result['cost_status'], 'UNKNOWN')

    def test_real_transport_serialization_uses_fixed_tls_route_without_tools(self):
        clock = Clock()
        http = HTTPFixture(entry.protocol.canonical(response()))
        with mock.patch.object(entry.protocol.http.client, 'HTTPSConnection', side_effect=http.factory):
            result = self.observe(entry.protocol.OpenAITransport(clock=clock), clock=clock)
        self.assertEqual(result['status'], 'OFFLINE_TEST_VALIDATED')
        self.assertFalse(result['provider_response_accepted'])
        self.assertEqual(len(http.connections), 1)
        connection = http.connections[0]
        self.assertEqual((connection.host, connection.port), ('api.openai.com', 443))
        self.assertTrue(connection.context.check_hostname)
        self.assertEqual(connection.context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(connection.closed)
        self.assertTrue(http.closed)
        self.assertEqual(len(connection.requests), 1)
        method, route, body, headers = connection.requests[0]
        self.assertEqual((method, route), ('POST', '/v1/chat/completions'))
        self.assertEqual(json.loads(body), entry.payload_for(configuration())[0])
        self.assertEqual(headers['Authorization'], 'Bearer ' + KEY)
        self.assertNotIn(KEY.encode(), body)

    def test_http_redirect_and_errors_do_not_retry_or_copy_body(self):
        for status in (302, 429, 500):
            clock = Clock()
            http = HTTPFixture(KEY.encode(), status=status)
            with mock.patch.object(entry.protocol.http.client, 'HTTPSConnection', side_effect=http.factory):
                result = self.observe(entry.protocol.OpenAITransport(clock=clock), clock=clock)
            self.assertEqual(result['error']['code'], 'E_OPENAI_HTTP')
            self.assertEqual(result['cost_status'], 'UNKNOWN')
            self.assertEqual(len(http.connections), 1)
            self.assertEqual(http.offset, 0)
            self.assertNotIn(KEY.encode(), entry.protocol.canonical(result))
            self.assertTrue(http.closed)

    def test_http_incomplete_oversized_and_duplicate_json_are_distinct_failures(self):
        cases = [
            (entry.protocol.canonical(response()), 1, 'E_OPENAI_TRANSPORT'),
            (b' ' * (entry.protocol.MAX_JSON_BYTES + 1), 0, 'E_OPENAI_RESPONSE'),
            (b'{"object":"chat.completion","object":"duplicate"}', 0, 'E_OPENAI_RESPONSE'),
        ]
        for body, remaining, code in cases:
            clock = Clock()
            http = HTTPFixture(body, remaining=remaining)
            with mock.patch.object(entry.protocol.http.client, 'HTTPSConnection', side_effect=http.factory):
                result = self.observe(entry.protocol.OpenAITransport(clock=clock), clock=clock)
            self.assertEqual(result['error']['code'], code)
            self.assertEqual(result['cost_status'], 'UNKNOWN')
            self.assertIsNone(result['provider_usage'])
            self.assertEqual(len(http.connections), 1)
            self.assertTrue(http.closed)

    def test_result_publication_needs_complete_write_and_final_deadline(self):
        clock = Clock()
        class LateFlush(io.BytesIO):
            def flush(self):
                clock.advance(2)
        stream = LateFlush()
        # A synthetic publication record only; this does not call a provider.
        result = {'schema': entry.RESULT_SCHEMA, 'status': 'COMPLETE',
                  'provider_usage': {'total_tokens': 48}}
        code = entry._write_result(result, deadline=1, clock=clock, stream=stream)
        lines = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual(code, 2)
        self.assertEqual(lines[0]['provider_usage']['total_tokens'], 48)
        self.assertEqual(lines[-1]['status'], 'HOLD')
        self.assertEqual(lines[-1]['kind'], 'late_failure')
        class ShortWrite(io.BytesIO):
            def write(self, data):
                return super().write(data[:-1])
        with self.assertRaises(entry.PublicCompletionError) as caught:
            entry._write_result(result, stream=ShortWrite())
        self.assertEqual(caught.exception.code, 'E_PUBLIC_OUTPUT')
        with self.assertRaises(entry.PublicCompletionError) as caught:
            entry._write_result({'large': 'x' * entry.MAX_RESULT_BYTES}, stream=io.BytesIO())
        self.assertEqual(caught.exception.code, 'E_PUBLIC_OUTPUT')

    def test_isolated_cli_help_prepare_and_missing_key_from_unrelated_cwd(self):
        script = ROOT / 'tools/provider_adapter/public_completion_v1.py'
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / 'public.json'
            config_path.write_bytes(entry.protocol.canonical(configuration()))
            environment = {'PATH': os.defpath, 'PYTHONDONTWRITEBYTECODE': '1'}
            def run(*arguments):
                return subprocess.run([sys.executable, '-I', '-B', str(script), *arguments],
                                      cwd=directory, env=environment, timeout=5,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            help_result = run('--help')
            self.assertEqual(help_result.returncode, 0, help_result.stderr)
            prepared = run('--config', str(config_path))
            self.assertEqual(prepared.returncode, 0, prepared.stderr)
            plan = json.loads(prepared.stdout)
            self.assertEqual(plan['status'], 'PREPARED_ONLY')
            self.assertFalse(plan['key_presence_checked'])
            missing = run('--config', str(config_path), '--execute',
                          '--expect-plan-sha256', plan['plan_sha256'])
            self.assertEqual(missing.returncode, 2, missing.stderr)
            observed = json.loads(missing.stdout)
            self.assertEqual(observed['error']['code'], 'E_PUBLIC_KEY')
            self.assertEqual(observed['transport_attempts'], 0)
            self.assertIsNone(observed['provider_usage'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
