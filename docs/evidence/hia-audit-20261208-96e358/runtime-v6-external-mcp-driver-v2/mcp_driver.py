"""Finite transport drivers for the separately frozen HIA MCP control plan.

These are administrator-side audit clients, not new tool permissions. Their
source pins do not populate any future Runtime/Worker/native executable tuple.
Every actual execution still needs the outer complete-input admission and
independent durable Worker-job reconciliation.
"""
from __future__ import annotations

import errno
import hashlib
import http.client
import importlib.util
import io
import math
import os
from pathlib import Path
import re
import select
import socket
import subprocess
import time


def _load_reference(filename, expected_sha256):
    path = Path(__file__).with_name(filename)
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise RuntimeError('audit driver reference bytes changed: ' + filename)
    spec = importlib.util.spec_from_file_location('hia_audit_' + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    # Execute the exact bytes just checked, without a second pathname read.
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


wire = _load_reference('wire_observer.py',
    '78199602787b7dd95542f00a26c55804c4bca39122a4820132c30087e340fc3c')
legacy = _load_reference('reference_f5_transport.py',
    'dc6693aa41c9fe381e706defbd88beb6e08ad00749f879040da84afcdab72d5f')
process_owner = _load_reference('runtime_workflow_owner_v2.py',
    '62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f')

QualificationFailure = legacy.QualificationFailure
MCPTransportFailure = legacy.MCPTransportFailure
RPC_SECONDS = 180
OWNER_SECONDS = 3
MAX_HTTP_HEADERS = 65536


class RpcError(QualificationFailure):
    """A real JSON-RPC error, distinct from local schema or transport failure."""

    def __init__(self, method, response):
        self.method = method
        self.response = response
        self.error = response['error']
        super().__init__('observed JSON-RPC error for ' + method)


class FiniteClient(legacy.MCPStdio):
    """Reuse the original call/list_tools methods and their unchanged bounds."""

    def _common(self, capture_directory, aggregate_deadline, envelope_mode):
        if (type(aggregate_deadline) not in (int, float)
                or not math.isfinite(aggregate_deadline)
                or aggregate_deadline - time.monotonic() <= OWNER_SECONDS):
            raise QualificationFailure('original aggregate has no remaining admission/owner budget')
        if envelope_mode not in wire.ENVELOPE_MODES:
            raise QualificationFailure('explicit envelope mode is invalid')
        self.aggregate_deadline = aggregate_deadline
        self.envelope_mode = envelope_mode
        self.timeout = RPC_SECONDS
        self.counter = 0
        self.protocol_records = []
        self.failures = []
        self.closed = False
        self.write_failed = False
        self.close_report = None
        self.journal = wire.CaptureJournal(capture_directory)

    def _deadline(self, supplied=None):
        result = min(time.monotonic() + RPC_SECONDS,
                     self.aggregate_deadline - OWNER_SECONDS)
        if supplied is not None:
            if type(supplied) not in (int, float) or not math.isfinite(supplied):
                raise QualificationFailure('invalid supplied deadline')
            result = min(result, supplied)
        if time.monotonic() >= result:
            raise TimeoutError('original MCP/aggregate deadline expired')
        return result

    def _domain_result(self, result):
        try:
            return wire.hia_envelope(result, mode=self.envelope_mode)
        except wire.WireFailure as error:
            raise QualificationFailure('HIA envelope observation failed') from error

    def _record_failure(self, where, error):
        self.failures.append({'where': where, 'type': type(error).__name__,
                              'message': str(error)})

    def _initialize(self):
        deadline = self._deadline()
        self.initialized = self.rpc('initialize', {
            'protocolVersion': '2025-03-26', 'capabilities': {},
            'clientInfo': {'name': 'hia-agent-native-qualification', 'version': '1'}},
            deadline=deadline)
        self.notify('notifications/initialized', {}, deadline=deadline)

    def _result(self, method, request, observations):
        terminal = []
        for observed in observations:
            self.protocol_records.append({'request': request, 'response': observed['message']})
            if observed['kind'] != 'notification':
                terminal.append(observed)
        if len(terminal) != 1:
            raise MCPTransportFailure('complete response did not contain exactly one original terminal')
        observed = terminal[0]
        if observed['kind'] == 'error':
            raise RpcError(method, observed['message'])
        return observed['message']['result']

    def __enter__(self):
        return self

    def __exit__(self, exception_type, _value, _traceback):
        report = self.close()
        if exception_type is None and not report['transport_observation_complete']:
            raise MCPTransportFailure('complete transport/owner closure was not established')


class ObservedStdio(FiniteClient):
    """One explicitly owned Runtime child; all pipe I/O stays single-threaded."""

    def __init__(self, command, *, cwd, env, capture_directory, aggregate_deadline,
                 owner, envelope_mode='strict_dual'):
        if (type(command) not in (list, tuple) or not command
                or any(type(value) is not str or not value or '\0' in value for value in command)
                or not Path(command[0]).is_absolute() or not Path(cwd).is_absolute()
                or type(env) is not dict
                or any(type(key) is not str or type(value) is not str
                       or '\0' in key or '\0' in value for key, value in env.items())):
            raise QualificationFailure('Runtime argv/cwd/environment must be explicitly supplied')
        if (not isinstance(owner, process_owner.WorkflowProcessOwner)
                or not owner.enabled or owner.hold or owner.children()):
            raise QualificationFailure('fresh single-threaded process owner is not admitted')
        self._common(capture_directory, aggregate_deadline, envelope_mode)
        self.owner = owner
        self.process = None
        self.observer = wire.ObservedBytes(self.journal, framing='stdio')
        self.stdout_eof = self.stderr_eof = False
        self.stderr_head = bytearray()
        self.observations = []
        self.write_in_progress = False
        try:
            self.journal.record('stdio.runtime.launch.intent', wire.json_bytes({
                'command': list(command), 'cwd': str(cwd),
                'environment_keys': sorted(env),
                'environment_value_sha256': {
                    key: hashlib.sha256(value.encode()).hexdigest() for key, value in sorted(env.items())},
                'aggregate_deadline_monotonic': aggregate_deadline,
                'independent_worker_terminal_observation_required': True}))
            self._deadline()
            self.process = subprocess.Popen(command, cwd=cwd, env=env,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                bufsize=0, start_new_session=True)
            for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
                os.set_blocking(stream.fileno(), False)
            self.journal.record('stdio.runtime.launched', wire.json_bytes({
                'identity': self.owner.identity(self.process.pid)}))
            self._initialize()
        except BaseException as error:
            self._record_failure('initialize', error)
            self.close()
            raise

    def _check_write_channel(self):
        if self.closed or self.write_failed or self.observer.failed:
            raise MCPTransportFailure('stdio submission is fenced; original outcome remains unknown')

    def _fence_write(self):
        self.write_failed = True
        if self.process is not None and self.process.stdin is not None and not self.process.stdin.closed:
            try:
                self.process.stdin.close()
            except OSError as error:
                self._record_failure('stdin_close', error)

    def _readers(self):
        readers = []
        if not self.stdout_eof:
            readers.append(self.process.stdout.fileno())
        if not self.stderr_eof:
            readers.append(self.process.stderr.fileno())
        return readers

    def _consume_ready(self, ready):
        for descriptor in ready:
            try:
                raw = os.read(descriptor, 65536)
            except (BlockingIOError, InterruptedError):
                continue
            is_stdout = descriptor == self.process.stdout.fileno()
            if not raw:
                if is_stdout:
                    self.stdout_eof = True
                else:
                    self.stderr_eof = True
                self.journal.record('stdio.stdout.eof' if is_stdout else 'stdio.stderr.eof', b'')
                continue
            if is_stdout:
                if self.observer.failed:
                    self.journal.record('stdio.stdout.after_protocol_failure.chunk', raw)
                    continue
                observations = self.observer.incoming(raw)
                if self.write_in_progress and any(item['kind'] != 'notification' for item in observations):
                    raise MCPTransportFailure('server terminal arrived before the original request write completed')
                self.observations.extend(observations)
            else:
                self.journal.record('stdio.stderr.chunk', raw)
                self.stderr_head.extend(raw[:max(0, 65536 - len(self.stderr_head))])

    def _drain_ready(self, deadline):
        while self._readers():
            if time.monotonic() >= deadline:
                raise TimeoutError('stdio drain exceeded the original deadline')
            readable, _, _ = select.select(self._readers(), [], [], 0)
            if not readable:
                break
            self._consume_ready(readable)

    def _write_message(self, message, deadline):
        self._check_write_channel()
        try:
            self._drain_ready(deadline)
            if self.stdout_eof:
                raise MCPTransportFailure('stdio EOF preceded new request admission')
            if any(item['kind'] != 'notification' for item in self.observations):
                raise MCPTransportFailure('unconsumed terminal precedes a new request')
            # All bytes and the exact request ID are durable before the first write.
            payload, intent = self.observer.outgoing(message)
            offset = 0
            self.write_in_progress = True
            while offset < len(payload):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError('stdio request write exceeded the original deadline')
                readable, writable, _ = select.select(
                    self._readers(), [self.process.stdin.fileno()], [], min(remaining, 1))
                self._consume_ready(readable)
                if not writable:
                    continue
                try:
                    count = os.write(self.process.stdin.fileno(), payload[offset:])
                except (BlockingIOError, InterruptedError):
                    continue
                if count <= 0:
                    raise MCPTransportFailure('stdio write made no progress')
                offset += count
                self.journal.record('stdio.write.progress', wire.json_bytes({
                    'intent_sequence': intent['sequence'], 'written_total': offset,
                    'intent_bytes': len(payload)}))
            self.write_in_progress = False
            if time.monotonic() >= deadline:
                raise TimeoutError('stdio request write completed after the original deadline')
        except BaseException as error:
            self.write_in_progress = False
            self._record_failure('write', error)
            self._fence_write()
            raise

    def notify(self, method, params, *, deadline=None):
        self._write_message({'jsonrpc': '2.0', 'method': method, 'params': params},
                            self._deadline(deadline))

    def rpc(self, method, params, *, deadline=None):
        self._check_write_channel()
        deadline = self._deadline(deadline)
        self.counter += 1
        request = {'jsonrpc': '2.0', 'id': self.counter, 'method': method, 'params': params}
        self._write_message(request, deadline)
        try:
            while True:
                if time.monotonic() >= deadline:
                    raise TimeoutError('stdio response exceeded the original deadline')
                if any(item['kind'] != 'notification' for item in self.observations):
                    # Drain everything already available before returning a result.
                    self._drain_ready(deadline)
                    observations, self.observations = self.observations, []
                    return self._result(method, request, observations)
                if self.stdout_eof:
                    raise MCPTransportFailure('stdio ended before the original terminal response')
                readable, _, _ = select.select(self._readers(), [], [],
                    min(max(0, deadline - time.monotonic()), 1))
                self._consume_ready(readable)
        except RpcError:
            raise
        except BaseException as error:
            self._record_failure('rpc', error)
            self._fence_write()
            raise

    def stderr(self):
        return bytes(self.stderr_head).decode('utf-8', errors='replace')

    def close(self):
        if self.closed:
            return self.close_report
        owner_result = None
        try:
            self._fence_write()
            # Keep the original first graceful-close wait, bounded by aggregate.
            grace_end = min(time.monotonic() + 10, self.aggregate_deadline - OWNER_SECONDS)
            while self.process is not None and time.monotonic() < grace_end:
                if self.stdout_eof and self.stderr_eof and self.process.poll() is not None:
                    break
                readable, _, _ = select.select(self._readers(), [], [],
                    min(max(0, grace_end - time.monotonic()), 0.05))
                try:
                    self._consume_ready(readable)
                except BaseException as error:
                    self._record_failure('close_pipe_observation', error)
                    if self.journal.failed:
                        break
        except BaseException as error:
            self._record_failure('graceful_close', error)
        finally:
            # This is the unchanged 3-second owner. A late finish cannot pass.
            owner_result = self.owner.finish(self.process)
            for name in ('stdin', 'stdout', 'stderr'):
                stream = None if self.process is None else getattr(self.process, name)
                if stream is not None and not stream.closed:
                    try:
                        stream.close()
                    except OSError as error:
                        self._record_failure('pipe_close', error)
        clean_owner = bool(owner_result['complete'] and owner_result.get('observed_echild')
            and not owner_result.get('live_children_killed')
            and not owner_result.get('interrupted_signals') and not owner_result.get('errors'))
        protocol_complete = False
        capture = None
        try:
            self.journal.record('stdio.runtime.owner.terminal', wire.json_bytes(owner_result))
            if self.stdout_eof and self.stderr_eof and not self.observer.failed:
                self.observer.finish()
                capture = self.observer.capture_seal
                protocol_complete = True
            else:
                # Failed protocol data can still have a complete byte-only seal.
                capture = self.journal.seal()
        except BaseException as error:
            self._record_failure('capture_terminal', error)
        self.closed = True
        self.close_report = {'schema': 'hepta.audit.external-stdio-driver-terminal.v1',
            'process_returncode': None if self.process is None else self.process.returncode,
            'process_owner': owner_result, 'stdout_eof': self.stdout_eof,
            'stderr_eof': self.stderr_eof, 'protocol_complete': protocol_complete,
            'capture_seal': capture, 'failures': list(self.failures),
            'transport_observation_complete': bool(clean_owner and protocol_complete
                and not self.failures and self.process is not None and self.process.returncode == 0
                and time.monotonic() <= self.aggregate_deadline),
            'durable_worker_jobs_terminal_verified': False,
            'external_mcp_control_plan_qualified': False}
        self.journal.close()
        return self.close_report


class _RetainedBuffer(io.BytesIO):
    """Allow the standard HTTP decoder's close while retaining its final offset."""

    def close(self):
        self.decoder_closed_at = self.tell()


class _BufferedSocket:
    def __init__(self, raw):
        self.buffer = _RetainedBuffer(raw)

    def makefile(self, _mode):
        return self.buffer


def decode_http_response(header, encoded_body):
    """Decode one complete connection-close response; no network side effects."""
    if (type(header) is not bytes or type(encoded_body) is not bytes
            or not header.endswith(b'\r\n\r\n') or len(header) > MAX_HTTP_HEADERS):
        raise MCPTransportFailure('incomplete or oversized HTTP header')
    lines = header[:-4].split(b'\r\n')
    if re.fullmatch(rb'HTTP/1\.[01] [1-5][0-9][0-9](?: [\x20-\x7e]*)?', lines[0]) is None:
        raise MCPTransportFailure('fixed HTTP/1 response status line is malformed')
    fields = {}
    for line in lines[1:]:
        name, separator, value = line.partition(b':')
        if not separator or re.fullmatch(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+", name) is None:
            raise MCPTransportFailure('HTTP response header name/folding is invalid')
        if any(byte < 32 and byte != 9 or byte == 127 for byte in value):
            raise MCPTransportFailure('HTTP response header contains control bytes')
        key = name.lower().decode('ascii')
        value = value.strip(b' \t')
        if key in fields:
            raise MCPTransportFailure('fixed HTTP response has duplicate header names')
        fields[key] = value
    length, transfer = fields.get('content-length'), fields.get('transfer-encoding')
    if length is not None and (not length.isdigit() or transfer is not None):
        raise MCPTransportFailure('ambiguous HTTP body length/transfer encoding')
    if transfer is not None and transfer.lower() != b'chunked':
        raise MCPTransportFailure('unsupported HTTP transfer coding')
    if fields.get('content-encoding', b'identity').lower() != b'identity':
        raise MCPTransportFailure('fixed client did not request encoded HTTP content')
    buffered = _BufferedSocket(header + encoded_body)
    response = http.client.HTTPResponse(buffered, method='POST')
    try:
        response.begin()
        body = response.read(wire.MAX_CAPTURE_BYTES + 1)
        # Even a small claimed Content-Length cannot conceal an extra response.
        position = buffered.buffer.tell()
        if len(body) > wire.MAX_CAPTURE_BYTES or position != len(header) + len(encoded_body):
            raise MCPTransportFailure('HTTP response has oversized or unconsumed extra body bytes')
        if length is not None and len(body) != int(length):
            raise MCPTransportFailure('HTTP EOF truncates the declared response body')
        return {'status': response.status, 'fields': fields, 'body': body}
    except (http.client.HTTPException, OSError, ValueError) as error:
        raise MCPTransportFailure('HTTP body framing is incomplete or invalid') from error
    finally:
        response.close()


class ObservedLoopbackHTTP(FiniteClient):
    """Numeric loopback, one connection per POST, no redirects/proxy/reconnect.

    An outer owner starts and closes the independently configured HTTP Runtime.
    pump_auxiliary may only drain that owner's existing bounded log pipes. This
    driver itself starts no server or Worker and never infers their completion.
    """

    def __init__(self, *, port, token, capture_directory, aggregate_deadline,
                 pump_auxiliary=None, envelope_mode='strict_dual'):
        if type(port) is not int or not 1 <= port <= 65535:
            raise QualificationFailure('fixed loopback port is invalid')
        if type(token) is not bytes or not token or any(not 33 <= byte <= 126 for byte in token):
            raise QualificationFailure('HTTP token must be explicit private visible ASCII bytes')
        self._common(capture_directory, aggregate_deadline, envelope_mode)
        self.port = port
        self.token = token
        self.token_sha256 = hashlib.sha256(token).hexdigest()
        self.session = None
        self.sequence = wire.RpcSequence()
        self.pump_auxiliary = pump_auxiliary
        self.active_socket = None
        self.exchange_records = []
        self.initialized = None

    def initialize(self):
        if self.sequence.phase != 'new':
            raise QualificationFailure('HTTP initialization cannot replace an existing session')
        self._initialize()
        return self.initialized

    def _check_write_channel(self):
        if self.closed or self.write_failed:
            raise MCPTransportFailure('HTTP submission is fenced; original outcome remains unknown')

    def _wait(self, connection, deadline, *, reading=False, writing=False):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('HTTP exchange exceeded the original deadline')
        if self.pump_auxiliary is not None:
            self.pump_auxiliary(deadline)
        ready, writable, exceptional = select.select(
            [connection] if reading else [], [connection] if writing else [],
            [connection], min(remaining, 1))
        if exceptional:
            raise MCPTransportFailure('loopback socket reported an exceptional state')
        return bool(ready if reading else writable)

    def _exchange(self, message, deadline, *, auth='normal', origin=None):
        self._check_write_channel()
        if auth not in ('normal', 'missing', 'wrong') or origin not in (None, b'https://example.invalid'):
            raise QualificationFailure('only the fixed HTTP entry controls are permitted')
        body = wire.json_bytes(message)
        if len(body) > wire.MAX_FRAME_BYTES:
            raise QualificationFailure('HTTP request exceeds the original 4 MiB frame bound')
        credential = self.token if auth == 'normal' else b'hepta-audit-deliberately-invalid-token'
        if auth == 'wrong' and credential == self.token:
            raise QualificationFailure('fixed wrong token unexpectedly equals actual authority')
        header_lines = [b'POST /mcp HTTP/1.1', b'Host: 127.0.0.1:' + str(self.port).encode(),
            b'Accept: application/json, text/event-stream', b'Content-Type: application/json',
            b'MCP-Protocol-Version: 2025-03-26', b'Connection: close',
            b'Content-Length: ' + str(len(body)).encode()]
        if auth != 'missing':
            header_lines.append(b'Authorization: Bearer ' + credential)
        if self.session is not None:
            header_lines.append(b'Mcp-Session-Id: ' + self.session)
        if origin is not None:
            header_lines.append(b'Origin: ' + origin)
        payload = b'\r\n'.join(header_lines) + b'\r\n\r\n' + body
        # Header evidence is explicitly redacted metadata, never called raw.
        self.journal.record('http.request.headers.redacted', wire.json_bytes({
            'method': 'POST', 'host': '127.0.0.1', 'port': self.port, 'path': '/mcp',
            'protocol_version': '2025-03-26', 'connection': 'close',
            'accept': ['application/json', 'text/event-stream'], 'content_type': 'application/json',
            'body_bytes': len(body), 'authorization_present': auth != 'missing',
            'authorization_token_sha256': None if auth == 'missing' else hashlib.sha256(credential).hexdigest(),
            'session_sha256': None if self.session is None else hashlib.sha256(self.session).hexdigest(),
            'origin': None if origin is None else origin.decode('ascii')}))
        intent = self.journal.record('http.request.body.intent', body)
        connection = None
        header = bytearray()
        encoded_body = bytearray()
        header_complete = False
        try:
            self._deadline(deadline)
            connection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.active_socket = connection
            connection.setblocking(False)
            result = connection.connect_ex(('127.0.0.1', self.port))
            if result not in (0, errno.EINPROGRESS, errno.EWOULDBLOCK, errno.EALREADY):
                raise OSError(result, 'fixed loopback connect failed')
            while result != 0:
                if not self._wait(connection, deadline, writing=True):
                    continue
                result = connection.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
                if result:
                    raise OSError(result, 'fixed loopback connect failed')
            if connection.getpeername() != ('127.0.0.1', self.port):
                raise MCPTransportFailure('HTTP peer differs from the fixed numeric loopback')
            offset = 0
            while offset < len(payload):
                if not self._wait(connection, deadline, writing=True):
                    continue
                try:
                    count = connection.send(payload[offset:])
                except (BlockingIOError, InterruptedError):
                    continue
                if count <= 0:
                    raise MCPTransportFailure('HTTP send made no progress')
                offset += count
                self.journal.record('http.write.progress', wire.json_bytes({
                    'intent_sequence': intent['sequence'], 'wire_bytes_sent': offset,
                    'full_wire_bytes': len(payload), 'raw_headers_captured': False}))
            while True:
                if not self._wait(connection, deadline, reading=True):
                    continue
                try:
                    raw = connection.recv(65536)
                except (BlockingIOError, InterruptedError):
                    continue
                if not raw:
                    self.journal.record('http.connection.eof', b'')
                    break
                if not header_complete:
                    header.extend(raw)
                    separator = header.find(b'\r\n\r\n')
                    if separator < 0:
                        if len(header) > MAX_HTTP_HEADERS:
                            raise MCPTransportFailure('HTTP response header exceeds fixed capacity')
                        continue
                    raw = bytes(header[separator + 4:])
                    del header[separator + 4:]
                    if len(header) > MAX_HTTP_HEADERS:
                        raise MCPTransportFailure('HTTP response header exceeds fixed capacity')
                    header_complete = True
                if raw:
                    self.journal.record('http.response.encoded_body.chunk', raw)
                    encoded_body.extend(raw)
                    if len(encoded_body) > wire.MAX_CAPTURE_BYTES:
                        raise MCPTransportFailure('HTTP encoded body exceeds total capture capacity')
            if not header_complete:
                raise MCPTransportFailure('HTTP EOF truncated the status/header section')
            decoded = decode_http_response(bytes(header), bytes(encoded_body))
            fields = decoded['fields']
            received_session = fields.get('mcp-session-id')
            if received_session is not None and (not received_session
                    or any(not 33 <= byte <= 126 for byte in received_session)):
                raise MCPTransportFailure('HTTP session ID is not visible ASCII')
            record = {'status': decoded['status'],
                'content_type': fields.get('content-type', b'').decode('latin-1'),
                'session_sha256': None if received_session is None else hashlib.sha256(received_session).hexdigest(),
                'encoded_body_bytes': len(encoded_body), 'decoded_body_bytes': len(decoded['body']),
                'decoded_body_sha256': hashlib.sha256(decoded['body']).hexdigest(),
                'complete_connection_eof': True, 'raw_headers_captured': False,
                'header_names': sorted(fields), 'request_intent_sequence': intent['sequence']}
            self.journal.record('http.response.headers.redacted', wire.json_bytes(record))
            self.journal.record('http.response.decoded_body', decoded['body'])
            self.exchange_records.append(record)
            if time.monotonic() >= deadline:
                raise TimeoutError('HTTP completed after the original deadline')
            return decoded
        except BaseException as error:
            self._record_failure('http_exchange', error)
            self.write_failed = True
            raise
        finally:
            header_error = None
            if header:
                try:
                    self.journal.record('http.response.header.byte_digest', wire.json_bytes({
                        'bytes': len(header), 'sha256': hashlib.sha256(header).hexdigest(),
                        'header_complete': header_complete, 'raw_headers_captured': False}))
                except BaseException as error:
                    self._record_failure('http_header_digest', error)
                    self.write_failed = True
                    header_error = error
            if connection is not None:
                connection.close()
            self.active_socket = None
            if header_error is not None:
                raise MCPTransportFailure('HTTP header evidence was not durable; current observation refused') from header_error

    def _post(self, message, deadline):
        self.sequence.outgoing(message)
        decoded = self._exchange(message, deadline)
        fields, body = decoded['fields'], decoded['body']
        received_session = fields.get('mcp-session-id')
        if message.get('method') == 'initialize':
            if received_session is None:
                raise MCPTransportFailure('fixed stateful HTTP profile did not issue a session')
            self.session = received_session
        elif received_session is not None and received_session != self.session:
            raise MCPTransportFailure('HTTP response tried to replace the original session')
        if 'id' not in message:
            if decoded['status'] != 202 or body:
                raise MCPTransportFailure('notification did not receive an empty HTTP 202')
            return []
        if decoded['status'] != 200:
            raise MCPTransportFailure('RPC HTTP status is not 200: ' + str(decoded['status']))
        content_type = fields.get('content-type', b'').split(b';', 1)[0].strip().lower()
        if content_type == b'application/json':
            framer = wire.JsonBodyFramer()
        elif content_type == b'text/event-stream':
            framer = wire.SseFramer()
        else:
            raise MCPTransportFailure('unsupported HTTP MCP response content type')
        frames = []
        for offset in range(0, len(body), 65536):
            frames.extend(framer.feed(body[offset:offset + 65536]))
        frames.extend(framer.finish())
        # Validate the whole, fully closed body before returning any terminal.
        return [self.sequence.incoming(frame) for frame in frames]

    def rpc(self, method, params, *, deadline=None):
        self._check_write_channel()
        deadline = self._deadline(deadline)
        self.counter += 1
        request = {'jsonrpc': '2.0', 'id': self.counter, 'method': method, 'params': params}
        try:
            return self._result(method, request, self._post(request, deadline))
        except RpcError:
            raise
        except BaseException as error:
            self._record_failure('http_rpc', error)
            self.write_failed = True
            raise

    def notify(self, method, params, *, deadline=None):
        try:
            self._post({'jsonrpc': '2.0', 'method': method, 'params': params},
                       self._deadline(deadline))
        except BaseException as error:
            self._record_failure('http_notify', error)
            self.write_failed = True
            raise

    def probe_entry(self, kind):
        """Actual HTTP entry refusal probe; no local tool-schema substitute."""
        if self.sequence.phase != 'new' or kind not in ('missing', 'wrong', 'origin'):
            raise QualificationFailure('entry probes must precede fixed session initialization')
        response = self._exchange({'jsonrpc': '2.0', 'id': 'auth-' + kind,
            'method': 'initialize', 'params': {'protocolVersion': '2025-03-26',
                'capabilities': {}, 'clientInfo': {'name': 'hia-agent-native-qualification', 'version': '1'}}},
            self._deadline(), auth=kind if kind != 'origin' else 'normal',
            origin=b'https://example.invalid' if kind == 'origin' else None)
        expected = 403 if kind == 'origin' else 401
        if response['status'] != expected:
            self.write_failed = True
            raise QualificationFailure('actual HTTP entry refusal differs from fixed status')
        return {'status': response['status'], 'body': response['body'],
                'worker_semantic_refusal_inferred': False}

    def close(self):
        if self.closed:
            return self.close_report
        protocol_complete = False
        capture = None
        try:
            if self.active_socket is not None:
                raise MCPTransportFailure('HTTP socket remains owned and open')
            self.sequence.finish()
            protocol_complete = not self.write_failed
        except BaseException as error:
            self._record_failure('http_close', error)
        try:
            self.journal.record('http.client.closed', wire.json_bytes({
                'connection_open': self.active_socket is not None,
                'same_session_sha256': None if self.session is None else hashlib.sha256(self.session).hexdigest(),
                'protocol_complete': protocol_complete,
                'runtime_process_terminal_verified': False,
                'durable_worker_jobs_terminal_verified': False}))
            capture = self.journal.seal()
        except BaseException as error:
            self._record_failure('http_capture_terminal', error)
        self.closed = True
        self.token = b''
        self.close_report = {'schema': 'hepta.audit.external-http-client-terminal.v1',
            'capture_seal': capture, 'protocol_complete': protocol_complete,
            'failures': list(self.failures),
            'transport_observation_complete': bool(protocol_complete and capture is not None
                and not self.failures and time.monotonic() <= self.aggregate_deadline),
            'runtime_process_terminal_verified': False,
            'durable_worker_jobs_terminal_verified': False,
            'external_mcp_control_plan_qualified': False}
        self.journal.close()
        return self.close_report
