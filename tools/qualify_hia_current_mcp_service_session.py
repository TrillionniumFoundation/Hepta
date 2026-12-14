"""Exercise the current typed SDK/session ABI under its explicit source profile.

The retained original observer remains a historical protocol control. This
current profile preserves all 80 original inputs, applies the typed lifecycle
expectations explicitly, and checks the independent 160-byte SDK sideband.
Dispatch is not tool authority and this is not whole-server qualification.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import ctypes
import json
import mmap
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.generate_hia_mcp_service_session import (
    CLOSE, DISPATCH, LIMIT, RESPONSE_BYTES, SOURCE, STATE_OFFSET, VERSIONS, WORKSPACE_BYTES, render,
)
from tools.generate_hia_mcp_request import tool_names
from tools.generate_hia_mcp_sdk_request import render as render_sdk
from tools.qualify_hia_mcp_line_bom import Image

SOURCE_PROFILE = 'typed-sdk-service-session-v1'
SDK_SOURCE = 'examples/hia_bootstrap/mcp_sdk_request.hepta'
MODERN_VERSION = VERSIONS[-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--flat', type=Path, required=True)
    parser.add_argument('--sdk-flat', type=Path, required=True)
    parser.add_argument('--source-profile', choices=(SOURCE_PROFILE,), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    source = (root / SOURCE).read_bytes()
    assert source.decode() == render()
    sdk_source = (root / SDK_SOURCE).read_bytes()
    assert sdk_source.decode() == render_sdk()
    sdk = Image(args.sdk_flat)
    sdk_workspace = ctypes.create_string_buffer(32768)
    sdk_output = ctypes.create_string_buffer(160)
    flat = args.flat.read_bytes()
    args.output.mkdir(mode=0o700, exist_ok=False)
    image_memory = mmap.mmap(-1, len(flat), prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
    image_memory.write(flat)
    address = ctypes.addressof(ctypes.c_ubyte.from_buffer(image_memory))
    entry = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p, ctypes.c_size_t,
                             ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p,
                             ctypes.c_size_t)(address)
    workspace = ctypes.create_string_buffer(WORKSPACE_BYTES)
    output = ctypes.create_string_buffer(RESPONSE_BYTES)
    cases = []

    def fresh():
        ctypes.memset(workspace, 0, WORKSPACE_BYTES)

    def invoke(name, raw, *, action=None, tool=None, error=None, modern=0,
               identifier=None, arguments=None, notification=False, dropped=False, closed=False):
        if isinstance(raw, dict):
            raw = json.dumps(raw, ensure_ascii=True, separators=(',', ':')).encode()
        ctypes.memset(sdk_workspace, 0, len(sdk_workspace))
        ctypes.memset(sdk_output, 0, len(sdk_output))
        sdk_status = sdk.invoke(raw, sdk_output, sdk_workspace)
        record = {'name': name, 'input_sha256': sha256(raw).hexdigest(), 'input_bytes': len(raw),
                  'sdk_status': sdk_status, 'session_called': False}
        if dropped:
            assert sdk_status == 0, (name, sdk_status)
            cases.append(record)
            return None
        assert sdk_status in (1, 160), (name, sdk_status)
        struct.pack_into('<Q', workspace, STATE_OFFSET + 8, sdk_status)
        if sdk_status == 160:
            assert sdk_output.raw[:8] == b'HIASDK01', name
            ctypes.memmove(ctypes.addressof(workspace) + STATE_OFFSET + 16, sdk_output, 160)
            record['sdk_descriptor_sha256'] = sha256(sdk_output.raw).hexdigest()
        value = ctypes.create_string_buffer(raw, max(1, len(raw)))
        result = entry(value, len(raw), output, RESPONSE_BYTES, workspace, WORKSPACE_BYTES)
        assert value.raw[:len(raw)] == raw, (name, 'raw input mutated')
        record.update(status=result, session_called=True,
                      phase=struct.unpack_from('<Q', workspace, STATE_OFFSET)[0])
        if action is not None:
            assert result == DISPATCH, (name, result, output.raw[:256])
            magic, *words = struct.unpack('<8s11Q', output.raw[:96])
            selected, id_at, id_size, ordinal, arg_at, arg_size, inline, params_at, params_size, z0, z1 = words
            assert (magic, selected, inline) == (b'HIAMSQ01', action, modern), name
            decoded_id = json.loads(raw[id_at:id_at + id_size])
            assert type(decoded_id) in (str, int), (name, 'untyped dispatch ID')
            expected_kind = 1 if type(decoded_id) is int else 2
            expected_number = decoded_id & ((1 << 64) - 1) if expected_kind == 1 else 0
            assert (z0, z1) == (expected_number, expected_kind), (name, 'typed dispatch ID changed')
            assert id_at + id_size <= len(raw) and id_size > 0
            assert arg_at + arg_size <= len(raw) and params_at + params_size <= len(raw)
            if tool is not None:
                assert ordinal == tool, (name, ordinal, tool)
            if identifier is not None:
                assert raw[id_at:id_at + id_size] == identifier, (name, 'ID bytes changed')
            if arguments is not None:
                assert raw[arg_at:arg_at + arg_size] == arguments, (name, 'argument bytes changed')
            record.update(action=selected, tool=ordinal, id_bytes=id_size, arguments_bytes=arg_size)
            return_value = words
        elif closed:
            assert result == CLOSE, (name, result)
            return_value = None
        elif notification:
            assert result == 0, (name, result)
            return_value = None
        else:
            assert 0 < result <= RESPONSE_BYTES, (name, result)
            answer = output.raw[:result]
            assert answer.endswith(b'\n') and answer.count(b'\n') == 1
            reply = json.loads(answer)
            assert reply['jsonrpc'] == '2.0'
            if error is not None:
                assert reply['error']['code'] == error, (name, reply)
            else:
                assert 'result' in reply, (name, reply)
            record['response_sha256'] = sha256(answer).hexdigest()
            return_value = reply
        cases.append(record)
        return return_value

    def request(method, identifier=1, params=None):
        value = {'jsonrpc': '2.0', 'id': identifier, 'method': method}
        if params is not None:
            value['params'] = params
        return value

    initialize = {'protocolVersion': '2025-06-18', 'capabilities': {},
                  'clientInfo': {'name': 'native-service-qualification', 'version': '1'}}
    invoke('list-before-initialize', request('tools/list'), error=-32602)
    invoke('ping-before-initialize', request('ping'))
    answer = invoke('initialize', request('initialize', 'a☺', initialize))
    assert answer['result']['capabilities'] == {'tools': {}, 'resources': {}}
    assert answer['result']['protocolVersion'] == '2025-06-18'
    invoke('bad-initialized-notification', {'jsonrpc': '2.0', 'method': 'notifications/initialized', 'params': 1}, error=-32600)
    invoke('list-before-ready', request('tools/list'), action=1, tool=0, identifier=b'1')
    invoke('initialized-notification', {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, notification=True)
    for index, name in enumerate(tool_names(), 1):
        identifier = b'"kept\\u263a\\\\\\\""'
        arguments = b'{ "escaped":"\\n\\u4e2d", "value":17, "nested":[null,true,{}] }'
        wire = b'{"jsonrpc":"2.0","id":' + identifier + b',"method":"tools/call","params":{"name":' + json.dumps(name).encode() + b',"arguments":' + arguments + b'}}'
        invoke('call-' + name, wire, action=2, tool=index, identifier=identifier, arguments=arguments)
    for name, suffix in (('missing-arguments', b''), ('null-arguments', b',"arguments":null')):
        wire = b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"hia_describe"' + suffix + b'}}'
        words = invoke(name, wire, action=2, tool=1, identifier=b'1', arguments=b'')
        assert words[5] == 0
    invoke('unknown-tool', request('tools/call', params={'name': 'unknown_hia', 'arguments': {}}), error=-32602)
    invoke('invalid-arguments', request('tools/call', params={'name': 'hia_describe', 'arguments': []}), error=-32601)
    for method, action in (('tools/list', 1), ('resources/list', 3), ('resources/templates/list', 4)):
        invoke(method, request(method), action=action, tool=0, identifier=b'1')
        invoke(method + '-cursor', request(method, params={'cursor': 'opaque'}), action=action, tool=0)
        invoke(method + '-bad-cursor', request(method, params={'cursor': []}), action=action, tool=0)
        invoke(method + '-bad-shape', request(method, params=[]), error=-32600)
    invoke('resource-read', request('resources/read', params={'uri': 'hia://artifacts/a'}),
           action=5, tool=12, arguments=b'"hia://artifacts/a"')
    invoke('resource-read-missing-uri', request('resources/read', params={}), error=-32601)
    invoke('resource-read-nonstring', request('resources/read', params={'uri': 3}), error=-32601)
    invoke('reinitialize', request('initialize', params=initialize))
    fresh()
    meta = {'io.modelcontextprotocol/protocolVersion': MODERN_VERSION,
            'io.modelcontextprotocol/clientCapabilities': {}}
    discovered = invoke('inline-discovery', request('server/discover', params={'_meta': meta}))
    assert discovered['result']['capabilities'] == {'tools': {}, 'resources': {}}
    for index, name in enumerate(tool_names(), 1):
        invoke('inline-' + name, request('tools/call', params={'_meta': meta, 'name': name, 'arguments': {}}),
               action=2, tool=index, modern=1, arguments=b'{}')
    for method, action in (('tools/list', 1), ('resources/list', 3), ('resources/templates/list', 4)):
        invoke('inline-' + method, request(method, params={'_meta': meta}), action=action, modern=1)
    invoke('inline-resource-read', request('resources/read', params={'_meta': meta, 'uri': 'hia://artifacts/a'}),
           action=5, tool=12, modern=1, arguments=b'"hia://artifacts/a"')
    for value in ('pending', 0, -9223372036854775808, 9223372036854775807):
        invoke('cancellation-' + str(value), {'jsonrpc': '2.0', 'method': 'notifications/cancelled',
               'params': {'requestId': value, 'reason': 'caller stopped waiting'}},
               action=6, tool=0, identifier=json.dumps(value, separators=(',', ':')).encode())
    invoke('cancellation-preserves-escaped-id',
           b'{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":"\\u4e2d\\n"}}',
           action=6, tool=0, identifier=b'"\\u4e2d\\n"')
    for value in (None, False, [], {}, 1.5, 9223372036854775808, -9223372036854775809):
        invoke('invalid-cancellation-' + str(value), {'jsonrpc': '2.0', 'method': 'notifications/cancelled',
               'params': {'requestId': value}}, notification=True)
    invoke('missing-cancellation-target', {'jsonrpc': '2.0', 'method': 'notifications/cancelled',
           'params': {}}, notification=True)
    invoke('inline-did-not-ready-legacy', request('tools/list'), error=-32602)
    wrong = {**meta, 'io.modelcontextprotocol/protocolVersion': '2099-01-01'}
    invoke('unsupported-inline', request('tools/call', params={'_meta': wrong, 'name': 'hia_describe'}), error=-32022)
    malformed = {**meta, 'io.modelcontextprotocol/clientCapabilities': []}
    invoke('malformed-inline', request('tools/call', params={'_meta': malformed, 'name': 'hia_describe'}), error=-32602)
    for name, wire, code in (
        ('invalid-json', b'not JSON', None),
        ('invalid-envelope', b'{}', -32600),
        ('null-id', b'{"jsonrpc":"2.0","id":null,"method":"ping"}', -32600),
        ('boolean-id', b'{"jsonrpc":"2.0","id":true,"method":"ping"}', -32600),
        ('unsigned-overflow-id', b'{"jsonrpc":"2.0","id":9223372036854775808,"method":"ping"}', -32600),
        ('signed-overflow-id', b'{"jsonrpc":"2.0","id":-9223372036854775809,"method":"ping"}', -32600),
        ('batch-envelope', b'[]', -32600),
        ('unknown-method', b'{"jsonrpc":"2.0","id":1,"method":"unknown"}', -32602),
    ):
        invoke(name, wire, error=code, dropped=code is None)
    for value in (-9223372036854775808, 9223372036854775807):
        invoke('signed-boundary-' + str(value), request('ping', value), error=-32602)
    ping = b'{"jsonrpc":"2.0","id":1,"method":"ping"}'
    invoke('exact-input-limit', b' ' * (LIMIT - len(ping)) + ping, error=-32602)
    original_case_count = len(cases)
    assert original_case_count == 80, original_case_count
    # Positive scalar-ID and full-size ping controls are independent of the
    # modern session's mandatory per-request metadata state.
    fresh()
    for value in (-9223372036854775808, 9223372036854775807):
        answer = invoke('fresh-signed-boundary-' + str(value), request('ping', value))
        assert answer == {'jsonrpc': '2.0', 'id': value, 'result': {}}
    answer = invoke('fresh-exact-input-limit', b' ' * (LIMIT - len(ping)) + ping)
    assert answer == {'jsonrpc': '2.0', 'id': 1, 'result': {}}
    invoke('notification-before-initialize',
           {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, closed=True)
    assert args.flat.read_bytes() == flat and (root / SOURCE).read_bytes() == source
    assert args.sdk_flat.read_bytes() == sdk.raw and (root / SDK_SOURCE).read_bytes() == sdk_source
    report = {'scope': 'CURRENT_TYPED_SDK_SERVICE_SESSION_COMPONENT', 'passed': True, 'count': len(cases),
              'source_profile': SOURCE_PROFILE, 'original_case_count': original_case_count,
              'sdk_source_sha256': sha256(sdk_source).hexdigest(), 'sdk_flat_sha256': sha256(sdk.raw).hexdigest(),
              'sdk_descriptor_bytes': 160, 'sdk_workspace_bytes': 32768,
              'historical_observer_rewritten': False, 'historical_qualification_transferred': False,
              'whole_cold_qualified': False,
              'flat_sha256': sha256(flat).hexdigest(), 'source_sha256': sha256(source).hexdigest(),
              'dispatch_grants_effect_authority': False, 'whole_mcp_server_qualified': False, 'cases': cases}
    (args.output / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'passed': True, 'count': len(cases), 'flat_sha256': report['flat_sha256']}), flush=True)
    del entry
    image_memory.close()


if __name__ == '__main__':
    main()
