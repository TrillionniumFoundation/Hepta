"""Audit the complete retained/current MCP session source relationship."""
from __future__ import annotations
import ast
from contextlib import redirect_stderr
from hashlib import sha256
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from tools import qualify_hia_current_mcp_service_session as current

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = 'tools/qualify_hia_mcp_service_session.py'
CURRENT = 'tools/qualify_hia_current_mcp_service_session.py'
ORIGINAL_BYTES = 10702
ORIGINAL_SHA256 = 'c6f306f90c4e2767fa661a0d4a0f6f3d0d5e2a38a80e652eb14e59e64952798c'

REPLACEMENTS = (('"""Exercise native HIA MCP service dispatch without granting tool authority."""',
  '"""Exercise the current typed SDK/session ABI under its explicit source profile.\n'
  '\n'
  'The retained original observer remains a historical protocol control. This\n'
  'current profile preserves all 80 original inputs, applies the typed lifecycle\n'
  'expectations explicitly, and checks the independent 160-byte SDK sideband.\n'
  'Dispatch is not tool authority and this is not whole-server qualification.\n'
  '"""'),
 ('    DISPATCH, LIMIT, MODERN_VERSION, RESPONSE_BYTES, SOURCE, WORKSPACE_BYTES, render,',
  '    CLOSE, DISPATCH, LIMIT, RESPONSE_BYTES, SOURCE, STATE_OFFSET, VERSIONS, WORKSPACE_BYTES, '
  'render,'),
 ('from tools.generate_hia_mcp_request import tool_names\n',
  'from tools.generate_hia_mcp_request import tool_names\n'
  'from tools.generate_hia_mcp_sdk_request import render as render_sdk\n'
  'from tools.qualify_hia_mcp_line_bom import Image\n'
  '\n'
  "SOURCE_PROFILE = 'typed-sdk-service-session-v1'\n"
  "SDK_SOURCE = 'examples/hia_bootstrap/mcp_sdk_request.hepta'\n"
  'MODERN_VERSION = VERSIONS[-1]\n'),
 ("    parser.add_argument('--flat', type=Path, required=True)\n",
  "    parser.add_argument('--flat', type=Path, required=True)\n"
  "    parser.add_argument('--sdk-flat', type=Path, required=True)\n"
  "    parser.add_argument('--source-profile', choices=(SOURCE_PROFILE,), required=True)\n"),
 ('    assert source.decode() == render()\n',
  '    assert source.decode() == render()\n'
  '    sdk_source = (root / SDK_SOURCE).read_bytes()\n'
  '    assert sdk_source.decode() == render_sdk()\n'
  '    sdk = Image(args.sdk_flat)\n'
  '    sdk_workspace = ctypes.create_string_buffer(32768)\n'
  '    sdk_output = ctypes.create_string_buffer(160)\n'),
 ('               identifier=None, arguments=None, notification=False):\n',
  '               identifier=None, arguments=None, notification=False, dropped=False, '
  'closed=False):\n'),
 ('        value = ctypes.create_string_buffer(raw, max(1, len(raw)))\n'
  '        result = entry(value, len(raw), output, RESPONSE_BYTES, workspace, WORKSPACE_BYTES)\n'
  "        record = {'name': name, 'input_sha256': sha256(raw).hexdigest(), 'status': result}\n",
  '        ctypes.memset(sdk_workspace, 0, len(sdk_workspace))\n'
  '        ctypes.memset(sdk_output, 0, len(sdk_output))\n'
  '        sdk_status = sdk.invoke(raw, sdk_output, sdk_workspace)\n'
  "        record = {'name': name, 'input_sha256': sha256(raw).hexdigest(), 'input_bytes': "
  'len(raw),\n'
  "                  'sdk_status': sdk_status, 'session_called': False}\n"
  '        if dropped:\n'
  '            assert sdk_status == 0, (name, sdk_status)\n'
  '            cases.append(record)\n'
  '            return None\n'
  '        assert sdk_status in (1, 160), (name, sdk_status)\n'
  "        struct.pack_into('<Q', workspace, STATE_OFFSET + 8, sdk_status)\n"
  '        if sdk_status == 160:\n'
  "            assert sdk_output.raw[:8] == b'HIASDK01', name\n"
  '            ctypes.memmove(ctypes.addressof(workspace) + STATE_OFFSET + 16, sdk_output, 160)\n'
  "            record['sdk_descriptor_sha256'] = sha256(sdk_output.raw).hexdigest()\n"
  '        value = ctypes.create_string_buffer(raw, max(1, len(raw)))\n'
  '        result = entry(value, len(raw), output, RESPONSE_BYTES, workspace, WORKSPACE_BYTES)\n'
  "        assert value.raw[:len(raw)] == raw, (name, 'raw input mutated')\n"
  '        record.update(status=result, session_called=True,\n'
  "                      phase=struct.unpack_from('<Q', workspace, STATE_OFFSET)[0])\n"),
 ("            assert (magic, selected, inline, z0, z1) == (b'HIAMSQ01', action, modern, 0, 0), "
  'name\n',
  "            assert (magic, selected, inline) == (b'HIAMSQ01', action, modern), name\n"
  '            decoded_id = json.loads(raw[id_at:id_at + id_size])\n'
  "            assert type(decoded_id) in (str, int), (name, 'untyped dispatch ID')\n"
  '            expected_kind = 1 if type(decoded_id) is int else 2\n'
  '            expected_number = decoded_id & ((1 << 64) - 1) if expected_kind == 1 else 0\n'
  "            assert (z0, z1) == (expected_number, expected_kind), (name, 'typed dispatch ID "
  "changed')\n"),
 ('        elif notification:\n',
  '        elif closed:\n'
  '            assert result == CLOSE, (name, result)\n'
  '            return_value = None\n'
  '        elif notification:\n'),
 ("    invoke('list-before-initialize', request('tools/list'), error=-32002)\n",
  "    invoke('list-before-initialize', request('tools/list'), error=-32602)\n"),
 ("    invoke('bad-initialized-notification', {'jsonrpc': '2.0', 'method': "
  "'notifications/initialized', 'params': 1}, notification=True)\n",
  "    invoke('bad-initialized-notification', {'jsonrpc': '2.0', 'method': "
  "'notifications/initialized', 'params': 1}, error=-32600)\n"),
 ("    invoke('list-before-ready', request('tools/list'), error=-32002)\n",
  "    invoke('list-before-ready', request('tools/list'), action=1, tool=0, identifier=b'1')\n"),
 ("    invoke('unknown-tool', request('tools/call', params={'name': 'unknown_hia', 'arguments': "
  '{}}), error=-32601)\n',
  "    invoke('unknown-tool', request('tools/call', params={'name': 'unknown_hia', 'arguments': "
  '{}}), error=-32602)\n'),
 ("    invoke('invalid-arguments', request('tools/call', params={'name': 'hia_describe', "
  "'arguments': []}), error=-32602)\n",
  "    invoke('invalid-arguments', request('tools/call', params={'name': 'hia_describe', "
  "'arguments': []}), error=-32601)\n"),
 ("        invoke(method + '-bad-cursor', request(method, params={'cursor': []}), error=-32602)\n",
  "        invoke(method + '-bad-cursor', request(method, params={'cursor': []}), action=action, "
  'tool=0)\n'),
 ("        invoke(method + '-bad-shape', request(method, params=[]), error=-32602)\n",
  "        invoke(method + '-bad-shape', request(method, params=[]), error=-32600)\n"),
 ("    invoke('resource-read-missing-uri', request('resources/read', params={}), error=-32602)\n",
  "    invoke('resource-read-missing-uri', request('resources/read', params={}), error=-32601)\n"),
 ("    invoke('resource-read-nonstring', request('resources/read', params={'uri': 3}), "
  'error=-32602)\n',
  "    invoke('resource-read-nonstring', request('resources/read', params={'uri': 3}), "
  'error=-32601)\n'),
 ("    invoke('reinitialize', request('initialize', params=initialize), error=-32002)\n",
  "    invoke('reinitialize', request('initialize', params=initialize))\n"),
 ("    invoke('inline-did-not-ready-legacy', request('tools/list'), error=-32002)\n",
  "    invoke('inline-did-not-ready-legacy', request('tools/list'), error=-32602)\n"),
 ("        ('invalid-json', b'not JSON', -32700),\n",
  "        ('invalid-json', b'not JSON', None),\n"),
 ('        (\'unknown-method\', b\'{"jsonrpc":"2.0","id":1,"method":"unknown"}\', -32002),\n',
  '        (\'unknown-method\', b\'{"jsonrpc":"2.0","id":1,"method":"unknown"}\', -32602),\n'),
 ('        invoke(name, wire, error=code)\n',
  '        invoke(name, wire, error=code, dropped=code is None)\n'),
 ("        invoke('signed-boundary-' + str(value), request('ping', value))\n",
  "        invoke('signed-boundary-' + str(value), request('ping', value), error=-32602)\n"),
 ("    invoke('exact-input-limit', b' ' * (LIMIT - len(ping)) + ping)\n",
  "    invoke('exact-input-limit', b' ' * (LIMIT - len(ping)) + ping, error=-32602)\n"
  '    original_case_count = len(cases)\n'
  '    assert original_case_count == 80, original_case_count\n'
  '    # Positive scalar-ID and full-size ping controls are independent of the\n'
  "    # modern session's mandatory per-request metadata state.\n"
  '    fresh()\n'
  '    for value in (-9223372036854775808, 9223372036854775807):\n'
  "        answer = invoke('fresh-signed-boundary-' + str(value), request('ping', value))\n"
  "        assert answer == {'jsonrpc': '2.0', 'id': value, 'result': {}}\n"
  "    answer = invoke('fresh-exact-input-limit', b' ' * (LIMIT - len(ping)) + ping)\n"
  "    assert answer == {'jsonrpc': '2.0', 'id': 1, 'result': {}}\n"
  "    invoke('notification-before-initialize',\n"
  "           {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, closed=True)\n"),
 ('    assert args.flat.read_bytes() == flat and (root / SOURCE).read_bytes() == source\n',
  '    assert args.flat.read_bytes() == flat and (root / SOURCE).read_bytes() == source\n'
  '    assert args.sdk_flat.read_bytes() == sdk.raw and (root / SDK_SOURCE).read_bytes() == '
  'sdk_source\n'),
 ("    report = {'scope': 'NATIVE_MCP_SERVICE_SESSION_COMPONENT', 'passed': True, 'count': "
  'len(cases),\n',
  "    report = {'scope': 'CURRENT_TYPED_SDK_SERVICE_SESSION_COMPONENT', 'passed': True, 'count': "
  'len(cases),\n'
  "              'source_profile': SOURCE_PROFILE, 'original_case_count': original_case_count,\n"
  "              'sdk_source_sha256': sha256(sdk_source).hexdigest(), 'sdk_flat_sha256': "
  'sha256(sdk.raw).hexdigest(),\n'
  "              'sdk_descriptor_bytes': 160, 'sdk_workspace_bytes': 32768,\n"
  "              'historical_observer_rewritten': False, 'historical_qualification_transferred': "
  'False,\n'
  "              'whole_cold_qualified': False,\n"))


def recover_original(raw):
    if type(raw) is not bytes:
        raise ValueError('complete current source bytes required')
    text = raw.decode('utf-8')
    for before, after in reversed(REPLACEMENTS):
        if text.count(after) != 1:
            raise ValueError('explicit current source edit differs')
        text = text.replace(after, before)
    original = text.encode('utf-8')
    if len(original) != ORIGINAL_BYTES or sha256(original).hexdigest() != ORIGINAL_SHA256:
        raise ValueError('complete historical observer differs after inverse')
    return original


class CurrentMcpServiceSessionSourceTests(unittest.TestCase):
    def test_complete_original_bytes_and_ast_are_retained(self):
        original = (ROOT / ORIGINAL).read_bytes()
        recovered = recover_original((ROOT / CURRENT).read_bytes())
        self.assertEqual(recovered, original)
        self.assertEqual(ast.dump(ast.parse(recovered), include_attributes=False),
                         ast.dump(ast.parse(original), include_attributes=False))
        self.assertEqual(len(REPLACEMENTS), 27)
        self.assertEqual(current.SOURCE_PROFILE, 'typed-sdk-service-session-v1')

    def test_missing_or_changed_sideband_drop_or_case_controls_refuse(self):
        source = (ROOT / CURRENT).read_bytes()
        changes = (
            (b'ctypes.create_string_buffer(160)', b'ctypes.create_string_buffer(159)'),
            (b'assert sdk_status in (1, 160)', b'assert sdk_status in (0, 1, 160)'),
            (b'assert sdk_status == 0, (name, sdk_status)', b'pass'),
            (b"invoke('list-before-initialize', request('tools/list'), error=-32602)", b'pass'),
            (b'original_case_count == 80', b'original_case_count >= 0'),
        )
        for before, after in changes:
            with self.subTest(control=before):
                self.assertEqual(source.count(before), 1)
                with self.assertRaises(ValueError):
                    recover_original(source.replace(before, after))
        with self.assertRaises(ValueError):
            recover_original(source + b'\n# an unreviewed extra source byte\n')

    def test_cli_requires_the_explicit_current_source_profile(self):
        for suffix in ([], ['--source-profile', 'legacy'], ['--source-profile', '']):
            with self.subTest(suffix=suffix):
                argv = [CURRENT, '--flat', '/unread-flat', '--sdk-flat', '/unread-sdk',
                        '--output', '/uncreated-output', *suffix]
                errors = io.StringIO()
                with patch.object(sys, 'argv', argv), redirect_stderr(errors):
                    with self.assertRaises(SystemExit) as stopped:
                        current.main()
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn('--source-profile', errors.getvalue())


if __name__ == '__main__':
    unittest.main()
