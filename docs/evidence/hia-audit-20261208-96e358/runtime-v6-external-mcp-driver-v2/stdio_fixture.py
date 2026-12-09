"""Local transport fixture only; never imports or executes Runtime/HIA code."""
import json
import os
import sys

mode = sys.argv[1]
if mode == 'stderr_pressure':
    remaining = b'local fixture stderr\n' * 12000
    while remaining:
        count = os.write(2, remaining)
        remaining = remaining[count:]

for line in sys.stdin.buffer:
    request = json.loads(line)
    if 'id' not in request:
        continue
    method = request['method']
    if method == 'initialize':
        value = {'protocolVersion': '2025-03-26', 'capabilities': {},
                 'serverInfo': {'name': 'local-byte-fixture', 'version': '1'}}
    elif method == 'tools/list':
        value = {'tools': [{'name': 'fixture_tool', 'inputSchema': {'type': 'object'}}]}
    elif method == 'tools/call':
        domain = {'contract_version': 'hepta.hia.agent-native.v1',
                  'status': 'completed', 'fixture_only': True,
                  'integer': 18446744073709551615}
        value = {'structuredContent': domain,
                 'content': [{'type': 'text', 'text': json.dumps(domain)}], 'isError': False}
        if mode == 'conflict':
            value['content'][0]['text'] = json.dumps(dict(domain, integer=18446744073709551614))
    elif method == 'fixture/error':
        response = {'jsonrpc': '2.0', 'id': request['id'],
                    'error': {'code': -32602, 'message': 'fixture schema refusal'}}
        sys.stdout.buffer.write(json.dumps(response).encode() + b'\n')
        sys.stdout.buffer.flush()
        continue
    else:
        value = {'fixture_only': True}
    response = {'jsonrpc': '2.0', 'id': request['id'], 'result': value}
    if method != 'initialize' and mode == 'wrong_id':
        response['id'] = True
    raw = json.dumps(response).encode() + b'\n'
    if method != 'initialize' and mode == 'partial_eof':
        sys.stdout.buffer.write(raw[:-3])
        sys.stdout.buffer.flush()
        raise SystemExit(0)
    if method != 'initialize' and mode == 'duplicate':
        raw += raw
    sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()
