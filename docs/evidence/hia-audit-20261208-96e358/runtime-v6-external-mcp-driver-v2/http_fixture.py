"""Bounded local HTTP transport fixture; no Runtime, Worker or HIA code."""
import json
import socket
import sys

behavior, count = sys.argv[1], int(sys.argv[2])
assert 1 <= count <= 7
listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
listener.bind(('127.0.0.1', 0))
listener.listen(1)
listener.settimeout(5)
print(listener.getsockname()[1], flush=True)
accepted = 0
for _index in range(count):
    connection, peer = listener.accept()
    assert peer[0] == '127.0.0.1'
    accepted += 1
    with connection:
        connection.settimeout(5)
        raw = bytearray()
        while b'\r\n\r\n' not in raw:
            part = connection.recv(65536)
            assert part
            raw.extend(part)
            assert len(raw) <= 65536
        header, body = bytes(raw).split(b'\r\n\r\n', 1)
        lines = header.split(b'\r\n')
        assert lines[0] == b'POST /mcp HTTP/1.1'
        fields = dict((name.lower(), value.strip()) for name, value in
                      (line.split(b':', 1) for line in lines[1:]))
        size = int(fields['content-length'.encode()])
        assert 0 < size <= 65536
        while len(body) < size:
            part = connection.recv(size - len(body))
            assert part
            body += part
        assert len(body) == size
        request = json.loads(body)
        session = None
        chunked = False
        content_type = b'application/json'
        if fields.get(b'authorization') != b'Bearer local-fixture-private-token':
            status, result = 401, {'error': 'fixture unauthorized'}
        elif b'origin' in fields:
            status, result = 403, {'error': 'fixture origin refused'}
        elif request['method'] == 'initialize':
            status, session = 200, b'local-fixture-session'
            result = {'jsonrpc': '2.0', 'id': request['id'], 'result': {
                'protocolVersion': '2025-03-26', 'capabilities': {},
                'serverInfo': {'name': 'local-http-fixture', 'version': '1'}}}
        elif 'id' not in request:
            assert fields.get(b'mcp-session-id') == b'local-fixture-session'
            status, result = 202, None
        else:
            assert fields.get(b'mcp-session-id') == b'local-fixture-session'
            assert fields.get(b'mcp-protocol-version') == b'2025-03-26'
            status = 200
            if request['method'] == 'tools/list':
                value = {'tools': [{'name': 'fixture_tool', 'inputSchema': {'type': 'object'}}]}
                content_type, chunked = b'text/event-stream', True
            elif request['method'] == 'tools/call':
                domain = {'contract_version': 'hepta.hia.agent-native.v1', 'status': 'completed',
                          'fixture_only': True, 'integer': 18446744073709551615}
                value = {'structuredContent': domain,
                         'content': [{'type': 'text', 'text': json.dumps(domain)}], 'isError': False}
            else:
                value = {'fixture_only': True, 'integer': 18446744073709551615}
            result = {'jsonrpc': '2.0', 'id': request['id'], 'result': value}
            if behavior == 'session_change':
                session = b'different-fixture-session'
            if behavior == 'duplicate':
                content_type = b'text/event-stream'
        payload = b'' if result is None else json.dumps(result).encode()
        if content_type == b'text/event-stream':
            payload = b'data: ' + payload + b'\n\n'
            if behavior == 'duplicate' and request['method'] != 'initialize':
                payload += payload
        response = [b'HTTP/1.1 ' + str(status).encode() + b' Fixture',
                    b'Connection: close', b'Content-Type: ' + content_type]
        if session is not None:
            response.append(b'Mcp-Session-Id: ' + session)
        if chunked:
            response.append(b'Transfer-Encoding: chunked')
            encoded = b''.join(hex(len(payload[i:i + 9]))[2:].encode() + b'\r\n'
                               + payload[i:i + 9] + b'\r\n' for i in range(0, len(payload), 9))
            encoded += b'0\r\n\r\n'
        else:
            response.append(b'Content-Length: ' + str(len(payload)).encode())
            encoded = payload
        if behavior == 'extra' and request['method'] == 'fixture/value':
            encoded += b'EXTRA'
        response_header = b'\r\n'.join(response) + b'\r\n\r\n'
        connection.sendall(response_header[:17])
        connection.sendall(response_header[17:] + encoded)
listener.close()
print(json.dumps({'fixture_connections_accepted': accepted, 'HIA_or_Runtime_executed': False}), flush=True)
