"""Bounded byte observation for the fixed single-request HIA MCP profile.

This module opens no network connection, starts no process, grants no Worker
authority and performs no HIA semantic admission. An outer owner supplies the
actual transport, deadlines, complete close/drain and terminal reconciliation.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
from pathlib import Path


MAX_FRAME_BYTES = 4 * 1024 * 1024
MAX_CAPTURE_BYTES = 64 * 1024 * 1024
MAX_CAPTURE_RECORDS = 16384
# These guards do not introduce a smaller catalog/content domain than the
# original 4 MiB frame and Python JSON parser. Nodes need at least one wire
# byte; the default parser's recursion bound is reached below depth 1024.
MAX_JSON_DEPTH = 1024
MAX_JSON_NODES = MAX_FRAME_BYTES
HIA_CONTRACT = 'hepta.hia.agent-native.v1'
ENVELOPE_MODES = frozenset(('strict_dual', 'text_only_compat', 'structured_optional_text'))


class WireFailure(ValueError):
    """Failed observation cannot establish a remote operation's outcome."""


def json_bytes(value):
    validate_json_value(value)
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf-8')


def validate_json_value(value):
    pending = [(value, 0)]
    nodes = 0
    while pending:
        item, depth = pending.pop()
        nodes += 1
        if nodes > MAX_JSON_NODES or depth > MAX_JSON_DEPTH:
            raise WireFailure('JSON complexity exceeds fixed observer capacity')
        kind = type(item)
        if kind is dict:
            for key, child in item.items():
                if type(key) is not str:
                    raise WireFailure('JSON object key is not a string')
                key.encode('utf-8', errors='strict')
                pending.append((child, depth + 1))
        elif kind is list:
            pending.extend((child, depth + 1) for child in item)
        elif kind is str:
            item.encode('utf-8', errors='strict')
        elif kind is float:
            if not math.isfinite(item):
                raise WireFailure('nonfinite JSON number')
        elif kind not in (int, bool, type(None)):
            raise WireFailure('unsupported non-JSON value')


def strict_json(raw):
    if type(raw) is not bytes or not raw or len(raw) > MAX_FRAME_BYTES:
        raise WireFailure('JSON input is not a nonempty bounded immutable byte frame')

    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise WireFailure('duplicate JSON object field')
            result[key] = value
        return result

    def reject_constant(_value):
        raise WireFailure('non-JSON numeric constant')

    try:
        value = json.loads(raw.decode('utf-8', errors='strict'),
                           object_pairs_hook=unique_fields, parse_constant=reject_constant)
        validate_json_value(value)
        return value
    except (ValueError, UnicodeError, RecursionError) as error:
        if isinstance(error, WireFailure):
            raise
        raise WireFailure('invalid complete UTF-8 JSON frame') from error


def exact_equal(left, right):
    """Do not let Python's True == 1 or 1.0 == 1 hide a wire disagreement."""
    pending = [(left, right)]
    while pending:
        a, b = pending.pop()
        if type(a) is not type(b):
            return False
        if type(a) is dict:
            if a.keys() != b.keys():
                return False
            pending.extend((a[key], b[key]) for key in a)
        elif type(a) is list:
            if len(a) != len(b):
                return False
            pending.extend(zip(a, b))
        elif a != b:
            return False
    return True


def hia_envelope(result, *, mode='strict_dual'):
    """Explicit compatibility choices; a structured/text conflict never falls back.

    strict_dual retains the original 43-group qualification requirement.
    text_only_compat permits a sole text representation only when structured
    content is absent. structured_optional_text permits a structured object
    without a JSON text mirror. These modes do not change the fixed protocol.
    """
    if mode not in ENVELOPE_MODES or type(result) is not dict:
        raise WireFailure('unknown envelope mode or non-object tool result')
    content = result.get('content')
    if type(content) is not list:
        raise WireFailure('tool result lacks its content array')
    parsed_text = []
    for block in content:
        if type(block) is not dict or type(block.get('type')) is not str:
            raise WireFailure('malformed content block')
        if block['type'] != 'text':
            continue
        if type(block.get('text')) is not str:
            raise WireFailure('text block lacks text')
        try:
            raw = block['text'].encode('utf-8', errors='strict')
        except UnicodeError as error:
            raise WireFailure('text block has no exact UTF-8 representation') from error
        # Ordinary prose is permitted by MCP. JSON-looking malformed text is
        # not silently skipped as if it were a harmless alternate description.
        try:
            parsed = strict_json(raw)
        except WireFailure:
            if mode == 'strict_dual' or raw.lstrip()[:1] in (b'{', b'[', b'"'):
                raise
            continue
        parsed_text.append(parsed)
    has_structured = 'structuredContent' in result
    if has_structured:
        structured = result['structuredContent']
        if type(structured) is not dict:
            raise WireFailure('HIA structured content is not an object')
        validate_json_value(structured)
        if any(not exact_equal(structured, text) for text in parsed_text):
            raise WireFailure('structured and text JSON representations disagree')
        if not parsed_text and mode != 'structured_optional_text':
            raise WireFailure('selected HIA mode requires the JSON text mirror')
        value = structured
    else:
        if mode != 'text_only_compat' or not parsed_text:
            raise WireFailure('selected HIA mode requires structured content')
        value = parsed_text[0]
        if any(not exact_equal(value, text) for text in parsed_text):
            raise WireFailure('multiple text JSON representations disagree')
    if type(value) is not dict or value.get('contract_version') != HIA_CONTRACT:
        raise WireFailure('tool result lacks the exact HIA contract envelope')
    status = value.get('status')
    if status not in ('completed', 'accepted', 'rejected', 'unknown'):
        raise WireFailure('unknown HIA operation status')
    if mode == 'strict_dual' and 'isError' not in result:
        raise WireFailure('fixed qualification profile requires explicit isError')
    is_error = result.get('isError', False)
    if type(is_error) is not bool or is_error != (status in ('rejected', 'unknown')):
        raise WireFailure('isError disagrees with the HIA envelope status')
    return value


class CaptureJournal:
    """Create-only raw records, each fsynced before its integrity metadata.

    Every directory from the filesystem root to the capture is retained and
    checked against its declared pathname, including at the end of seal.
    These are observed identity checks, not a lock against future renames.
    The outer owner must authorize the parent and constrain transport reads.
    HTTP authorization headers must not be passed here; the independently
    protected token file and its pin are separate authority.
    """

    def __init__(self, directory, *, max_bytes=MAX_CAPTURE_BYTES, max_records=MAX_CAPTURE_RECORDS):
        if (type(max_bytes) is not int or not 0 < max_bytes <= MAX_CAPTURE_BYTES
                or type(max_records) is not int or not 0 < max_records <= MAX_CAPTURE_RECORDS):
            raise WireFailure('invalid or enlarged capture capacity')
        self.directory = Path(directory)
        if (not self.directory.is_absolute() or '..' in self.directory.parts
                or len(self.directory.parts) < 2):
            raise WireFailure('capture requires an absolute path without parent references')
        self.max_bytes, self.max_records = max_bytes, max_records
        self.total_bytes, self.sequence = 0, 0
        self.failed, self.closed = False, False
        self.sealed = False
        self.records = []
        self._bindings = []
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        try:
            self._remember_directory(None, os.open(self.directory.anchor, flags))
            for component in self.directory.parts[1:-1]:
                self._remember_directory(component, os.open(
                    component, flags, dir_fd=self._bindings[-1][1]))
            self._check()
            parent_fd = self._bindings[-1][1]
            os.mkdir(self.directory.name, mode=0o700, dir_fd=parent_fd)
            os.fsync(parent_fd)
            self._remember_directory(self.directory.name, os.open(
                self.directory.name, flags, dir_fd=parent_fd))
            self.descriptor, self.identity = self._bindings[-1][1:]
            if (self.identity.st_uid != os.geteuid()
                    or self.identity.st_mode & 0o7777 != 0o700):
                raise WireFailure('capture directory is not private and owned by this user')
            self._check()
        except BaseException:
            self.failed = True
            self.close()
            raise

    @staticmethod
    def _directory_identity(observed):
        return (observed.st_dev, observed.st_ino, observed.st_uid,
                observed.st_gid, observed.st_mode)

    def _remember_directory(self, name, descriptor):
        try:
            observed = os.fstat(descriptor)
            if not stat.S_ISDIR(observed.st_mode):
                raise WireFailure('capture path component is not a directory')
        except BaseException:
            os.close(descriptor)
            raise
        self._bindings.append((name, descriptor, observed))

    def _check(self):
        if self.failed or self.closed or self.sealed:
            raise WireFailure('capture is fenced or closed; outcome remains unknown')
        try:
            for index, (name, descriptor, original) in enumerate(self._bindings):
                observed = os.fstat(descriptor)
                bound = (os.stat(self.directory.anchor, follow_symlinks=False) if index == 0
                         else os.stat(name, dir_fd=self._bindings[index - 1][1],
                                      follow_symlinks=False))
                if (not stat.S_ISDIR(observed.st_mode) or not stat.S_ISDIR(bound.st_mode)
                        or self._directory_identity(observed) != self._directory_identity(original)
                        or self._directory_identity(bound) != self._directory_identity(original)):
                    raise WireFailure('capture directory or parent pathname identity changed')
        except (OSError, WireFailure) as error:
            self.failed = True
            raise WireFailure('capture directory or parent pathname is no longer bound') from error

    def _write_file(self, name, raw):
        descriptor = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                             0o600, dir_fd=self.descriptor)
        try:
            position = 0
            while position < len(raw):
                try:
                    written = os.write(descriptor, raw[position:])
                except InterruptedError:
                    continue
                if written <= 0:
                    raise WireFailure('capture write made no progress')
                position += written
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def record(self, label, raw):
        self._check()
        if type(label) is not str or re.fullmatch(r'[a-z][a-z0-9_.:-]{0,95}', label) is None:
            raise WireFailure('invalid capture label')
        if type(raw) is not bytes:
            raise WireFailure('capture requires immutable raw bytes')
        if self.sequence >= self.max_records or self.total_bytes + len(raw) > self.max_bytes:
            self.failed = True
            raise WireFailure('capture capacity exceeded; no complete observation')
        sequence = self.sequence + 1
        name = f'{sequence:08d}.bin'
        metadata = {'sequence': sequence, 'label': label, 'raw_file': name,
                    'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        try:
            self._write_file(name, raw)
            self._write_file(f'{sequence:08d}.json', json_bytes(metadata) + b'\n')
            os.fsync(self.descriptor)
            self._check()
        except BaseException:
            self.failed = True
            raise
        self.sequence = sequence
        self.total_bytes += len(raw)
        self.records.append(metadata)
        return metadata

    def seal(self):
        """Reread every raw byte and metadata file; extra files prevent a seal."""
        self._check()
        try:
            expected_names = {f'{i:08d}.{suffix}' for i in range(1, self.sequence + 1)
                              for suffix in ('bin', 'json')}
            if set(os.listdir(self.descriptor)) != expected_names:
                raise WireFailure('capture directory has missing or unexpected artifacts')
            reread = []
            for record in self.records:
                for name, expected_bytes, expected_sha in (
                        (record['raw_file'], record['bytes'], record['sha256']),
                        (f'{record["sequence"]:08d}.json',
                         len(json_bytes(record)) + 1,
                         hashlib.sha256(json_bytes(record) + b'\n').hexdigest())):
                    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                                 dir_fd=self.descriptor)
                    try:
                        before = os.fstat(fd)
                        if (not stat.S_ISREG(before.st_mode)
                                or before.st_size != expected_bytes or before.st_nlink != 1
                                or before.st_uid != self.identity.st_uid
                                or before.st_mode & 0o7777 != 0o600):
                            raise WireFailure('capture file ownership, mode or complete extent changed')
                        digest, count = hashlib.sha256(), 0
                        while True:
                            chunk = os.read(fd, 65536)
                            if not chunk:
                                break
                            count += len(chunk)
                            if count > expected_bytes:
                                raise WireFailure('capture grew during final readback')
                            digest.update(chunk)
                        after = os.fstat(fd)
                        identity = lambda st: (st.st_dev, st.st_ino, st.st_mode, st.st_uid,
                            st.st_gid, st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
                        if (count != expected_bytes or digest.hexdigest() != expected_sha
                                or identity(before) != identity(after)
                                or identity(after) != identity(os.stat(
                                    name, dir_fd=self.descriptor, follow_symlinks=False))):
                            raise WireFailure('capture bytes or identity changed during final readback')
                    finally:
                        os.close(fd)
                    reread.append({'name': name, 'bytes': count, 'sha256': digest.hexdigest()})
            if set(os.listdir(self.descriptor)) != expected_names:
                raise WireFailure('capture artifact inventory changed during final readback')
            # A retained FD still reads the old directory after rename. Rebind
            # the entire declared path after the final byte/inventory reread.
            self._check()
            self.sealed = True
            return {'schema': 'hepta.audit.raw-wire-capture-seal.v2',
                    'records': self.sequence, 'raw_bytes': self.total_bytes, 'files': reread,
                    'directory': str(self.directory),
                    'declared_path_and_parent_chain_bound_at_final_readback': True,
                    'all_supplied_bytes_and_records_reread': True,
                    'transport_process_terminal_verified': False,
                    'remote_operation_completion_inferred': False}
        except BaseException:
            self.failed = True
            raise

    def close(self):
        if not self.closed:
            try:
                for _name, descriptor, _identity in reversed(self._bindings):
                    os.close(descriptor)
            finally:
                self.closed = True


class NdjsonFramer:
    def __init__(self):
        self.pending = b''
        self.closed = False

    def feed(self, raw):
        if self.closed or type(raw) is not bytes:
            raise WireFailure('closed NDJSON framer or mutable input')
        self.pending += raw
        if len(self.pending) > MAX_FRAME_BYTES:
            raise WireFailure('NDJSON pending bytes exceed original 4 MiB bound')
        frames = []
        while b'\n' in self.pending:
            line, self.pending = self.pending.split(b'\n', 1)
            if line.strip():
                frames.append(strict_json(line))
        return frames

    def finish(self):
        if self.closed:
            raise WireFailure('NDJSON framer was already finalized')
        self.closed = True
        if self.pending.strip():
            raise WireFailure('EOF truncates an unterminated NDJSON frame')
        return []


class JsonBodyFramer:
    """One application/json HTTP response body; its owner supplies actual EOF."""

    def __init__(self):
        self.pending = b''
        self.closed = False

    def feed(self, raw):
        if self.closed or type(raw) is not bytes:
            raise WireFailure('closed HTTP JSON body or mutable input')
        self.pending += raw
        if len(self.pending) > MAX_FRAME_BYTES:
            raise WireFailure('HTTP JSON body exceeds original 4 MiB bound')
        return []

    def finish(self):
        if self.closed:
            raise WireFailure('HTTP JSON body was already finalized')
        self.closed = True
        return [strict_json(self.pending)]


class SseFramer:
    """UTF-8 event framing only; no reconnect, resume, retry or network action."""

    def __init__(self):
        self.pending = b''
        self.data = []
        self.event_type = b''
        self.last_event_id = b''
        self.event_bytes = 0
        self.first_line = True
        self.closed = False

    def _line(self, line):
        try:
            line.decode('utf-8', errors='strict')
        except UnicodeError as error:
            raise WireFailure('SSE line is not complete UTF-8') from error
        if self.first_line:
            self.first_line = False
            if line.startswith(b'\xef\xbb\xbf'):
                line = line[3:]
        if not line:
            frames = []
            if self.data:
                if self.event_type not in (b'', b'message'):
                    raise WireFailure('unhandled SSE event type in fixed MCP profile')
                frames.append(strict_json(b'\n'.join(self.data)))
            self.data, self.event_type, self.event_bytes = [], b'', 0
            return frames
        if line.startswith(b':'):
            return []
        field, separator, value = line.partition(b':')
        if not separator:
            value = b''
        if value.startswith(b' '):
            value = value[1:]
        if field == b'data':
            self.event_bytes += len(value) + 1
            if self.event_bytes > MAX_FRAME_BYTES:
                raise WireFailure('SSE event exceeds original 4 MiB bound')
            self.data.append(value)
        elif field == b'event':
            self.event_type = value
        elif field == b'id' and b'\0' not in value:
            self.last_event_id = value
        # retry and unknown fields are retained in raw capture, never acted on.
        return []

    def feed(self, raw):
        if self.closed or type(raw) is not bytes:
            raise WireFailure('closed SSE framer or mutable input')
        self.pending += raw
        if len(self.pending) > MAX_FRAME_BYTES:
            raise WireFailure('SSE pending bytes exceed original 4 MiB bound')
        frames = []
        while self.pending:
            positions = [p for p in (self.pending.find(b'\r'), self.pending.find(b'\n')) if p >= 0]
            if not positions:
                break
            end = min(positions)
            if self.pending[end:end + 1] == b'\r' and end + 1 == len(self.pending):
                break
            width = 2 if self.pending[end:end + 2] == b'\r\n' else 1
            line, self.pending = self.pending[:end], self.pending[end + width:]
            frames.extend(self._line(line))
        return frames

    def finish(self):
        if self.closed:
            raise WireFailure('SSE framer was already finalized')
        self.closed = True
        frames = []
        # A bare CR is a complete SSE line delimiter, including at HTTP EOF.
        if self.pending.endswith(b'\r'):
            frames.extend(self._line(self.pending[:-1]))
            self.pending = b''
        # SSE discards an event lacking a final empty line. Qualification must
        # report that incomplete observation instead of claiming a response.
        if self.pending or self.data:
            raise WireFailure('EOF truncates an incomplete SSE event or line')
        return frames


class RpcSequence:
    """Strict single outstanding request, retaining initialize/notify order.

    MCP 2025-03-26 permits batches and server requests. This fixed audit client
    sends one request at a time and has no server-request handler. Such frames
    are unsupported here, not forbidden by the general MCP specification.
    """

    def __init__(self, *, protocol_version='2025-03-26'):
        self.protocol_version = protocol_version
        self.phase = 'new'
        self.pending = None
        self.used_ids = set()
        self.terminals = set()

    def outgoing(self, message):
        if type(message) is not dict or message.get('jsonrpc') != '2.0':
            raise WireFailure('outgoing request is not one JSON-RPC object')
        method = message.get('method')
        if type(method) is not str or not method or 'result' in message or 'error' in message:
            raise WireFailure('outgoing JSON-RPC request shape is invalid')
        if 'params' in message and type(message['params']) not in (dict, list):
            raise WireFailure('outgoing params are not structured JSON')
        if 'id' not in message:
            if method != 'notifications/initialized' or self.phase != 'need_initialized' or self.pending is not None:
                raise WireFailure('unexpected outgoing notification or initialization order')
            self.phase = 'ready'
            return
        request_id = message['id']
        if type(request_id) not in (int, str):
            raise WireFailure('fixed request ID must be an exact integer or string')
        identity = (type(request_id), request_id)
        if self.pending is not None or identity in self.used_ids:
            raise WireFailure('concurrent request or repeated JSON-RPC request ID')
        if method == 'initialize':
            if self.phase != 'new':
                raise WireFailure('initialize is repeated or out of order')
            params = message.get('params')
            if type(params) is not dict or params.get('protocolVersion') != self.protocol_version:
                raise WireFailure('initialize version differs from the frozen profile')
        elif self.phase != 'ready':
            raise WireFailure('request precedes completed initialization')
        self.used_ids.add(identity)
        self.pending = {'id': request_id, 'identity': identity, 'method': method}
        self.phase = 'waiting'

    def incoming(self, message):
        if type(message) is not dict or message.get('jsonrpc') != '2.0':
            raise WireFailure('batch or non-object frame is unsupported by the fixed profile')
        if 'id' not in message:
            if (type(message.get('method')) is not str or not message['method']
                    or 'result' in message or 'error' in message or self.phase == 'new'):
                raise WireFailure('malformed or out-of-order server notification')
            if 'params' in message and type(message['params']) not in (dict, list):
                raise WireFailure('notification params are not structured JSON')
            return {'kind': 'notification', 'message': message}
        if 'method' in message:
            raise WireFailure('fixed profile has no server-request handler')
        response_id = message['id']
        if type(response_id) not in (int, str):
            raise WireFailure('response ID has the wrong exact JSON type')
        identity = (type(response_id), response_id)
        if identity in self.terminals:
            raise WireFailure('multiple terminal responses for one JSON-RPC request')
        if self.pending is None or identity != self.pending['identity']:
            raise WireFailure('response ID has no matching outstanding original request')
        if ('result' in message) == ('error' in message):
            raise WireFailure('response must contain exactly one result or error')
        method = self.pending['method']
        if 'error' in message:
            error = message['error']
            if type(error) is not dict or type(error.get('code')) is not int or type(error.get('message')) is not str:
                raise WireFailure('malformed JSON-RPC error')
            self.phase = 'init_failed' if method == 'initialize' else 'ready'
            kind = 'error'
        else:
            if method == 'initialize':
                result = message['result']
                if type(result) is not dict or result.get('protocolVersion') != self.protocol_version:
                    raise WireFailure('negotiated version differs from the fixed profile')
                self.phase = 'need_initialized'
            else:
                self.phase = 'ready'
            kind = 'result'
        self.terminals.add(identity)
        self.pending = None
        return {'kind': kind, 'message': message}

    def finish(self):
        if self.pending is not None or self.phase != 'ready':
            raise WireFailure('transport ended with an unresolved request or incomplete initialization')


class ObservedBytes:
    """Capture complete supplied chunks before parsing or trusting any response."""

    def __init__(self, journal, *, framing):
        if framing not in ('stdio', 'sse'):
            raise WireFailure('unsupported fixed observation framing')
        self.journal = journal
        self.framing = framing
        self.framer = NdjsonFramer() if framing == 'stdio' else SseFramer()
        self.sequence = RpcSequence()
        self.failed = False
        self.closed = False

    def outgoing(self, message):
        if self.failed or self.closed:
            raise WireFailure('observation is fenced or closed')
        try:
            raw = json_bytes(message) + (b'\n' if self.framing == 'stdio' else b'')
            self.sequence.outgoing(message)
            record = self.journal.record(self.framing + '.request.intent', raw)
            return raw, record
        except BaseException:
            self.failed = True
            raise

    def incoming(self, raw):
        if self.failed or self.closed:
            raise WireFailure('observation is fenced or closed')
        try:
            self.journal.record(self.framing + '.response.chunk', raw)
            # Validate every complete frame in this received chunk before any
            # successful result from it can escape to the application.
            return [self.sequence.incoming(frame) for frame in self.framer.feed(raw)]
        except BaseException:
            self.failed = True
            raise

    def finish(self):
        if self.failed or self.closed:
            raise WireFailure('observation failed or is already closed')
        try:
            final_frames = [self.sequence.incoming(frame) for frame in self.framer.finish()]
            self.sequence.finish()
            self.journal.record(self.framing + '.observed.eof', b'')
            self.capture_seal = self.journal.seal()
            self.closed = True
            return final_frames
        except BaseException:
            self.failed = True
            raise
