"""Bounded stdio MCP transport used by HIA qualification and fresh clients.

This module carries no HIA grammar, examples, optimizer or task fixture.
"""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import select
import stat
import subprocess
import tempfile
import time


MAX_CATALOG_PAGES = 128
MAX_CATALOG_TOOLS = 4096
MAX_CATALOG_BYTES = 4 * 1024 * 1024
MAX_OBSERVATION_EVENT_BYTES = 8192
MAX_OBSERVATION_JOURNAL_BYTES = 32 * 1024 * 1024
_OBSERVATION_EVENTS = frozenset(("session_opened", "rpc_prepared", "request_write_progress",
    "request_written", "response_read_progress", "response_received", "owner_observed",
    "phase_started", "phase_completed", "phase_left_without_completion"))
_OBSERVATION_TOOLS = frozenset(("hia_describe", "hia_artifact", "hia_read", "hia_context",
    "hia_inspect", "hia_candidate", "hia_verify", "hia_emit", "hia_evaluate", "hia_adopt",
    "hia_rollback", "hia_slot_status", "process_list", "process_status", "process_read",
    "process_wait", "process_cancel", "other"))
_OBSERVATION_METHODS = frozenset(("initialize", "tools/list", "tools/call",
                                "notifications/initialized", "other"))
_OBSERVATION_PHASES = frozenset(("source_check_before", "transport_call", "source_check_after"))


def _observation_owner(value):
    if not isinstance(value, dict):
        return None
    result = {}
    for key, limit in (("host", 128), ("job_id", 192)):
        item = value.get(key)
        if type(item) is not str or not 0 < len(item) <= limit or re.fullmatch(r"[A-Za-z0-9_.:-]+", item) is None:
            return None
        result[key] = item
    if "request_sha256" in value:
        item = value["request_sha256"]
        if type(item) is not str or re.fullmatch(r"[0-9a-f]{64}", item) is None:
            return None
        result["request_sha256"] = item
    return result


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


class QualificationFailure(AssertionError):
    pass


class MCPTransportFailure(QualificationFailure):
    """A failed observation leaves the original operation outcome unknown."""


class MCPDiagnosticJournal:
    """Append bounded metadata to one original private inode; never a receipt.

    No command, environment, argument body, error text or response body is
    accepted. Digests bind these observations to the existing call journal.
    A partial final line remains partial after an I/O failure; it is not repaired.
    """

    def __init__(self, directory, name="transport-observations.jsonl"):
        self.directory = Path(directory)
        if (not self.directory.is_absolute() or self.directory.resolve(strict=True) != self.directory
                or type(name) is not str or re.fullmatch(r"[A-Za-z0-9_.-]{1,96}", name) is None
                or name in (".", "..")):
            raise ValueError("private original diagnostic directory and basename required")
        self.name, self.failed, self.closed = name, False, False
        self.sequence = self.written = 0
        self.directory_fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.fd = None
        try:
            self.directory_identity = self._directory_stat()
            self.fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW,
                              0o600, dir_fd=self.directory_fd)
            self.file_identity = os.fstat(self.fd)
            self.file_version = self._file_version(self.file_identity)
            self._check_identity()
            # Publish this new inode and its entry in the already supplied
            # private directory before an event or any observed RPC can start.
            # The caller owns persistence of the directory's parent entry.
            os.fsync(self.fd)
            os.fsync(self.directory_fd)
            self._check_identity()
        except BaseException:
            self.close()
            raise

    def _directory_stat(self):
        value = os.fstat(self.directory_fd)
        path = os.stat(self.directory, follow_symlinks=False)
        if (not stat.S_ISDIR(value.st_mode) or value.st_uid != os.geteuid()
                or value.st_mode & 0o077 or (value.st_dev, value.st_ino) != (path.st_dev, path.st_ino)):
            raise OSError("diagnostic directory identity or private ownership changed")
        return value

    @staticmethod
    def _file_version(value):
        return value.st_size, value.st_mtime_ns, value.st_ctime_ns

    def _check_identity(self, *, check_version=True):
        directory = self._directory_stat()
        if (directory.st_dev, directory.st_ino) != (self.directory_identity.st_dev, self.directory_identity.st_ino):
            raise OSError("diagnostic directory identity changed")
        value = os.fstat(self.fd)
        path = os.stat(self.name, dir_fd=self.directory_fd, follow_symlinks=False)
        expected = self.file_identity
        if (not stat.S_ISREG(value.st_mode) or value.st_uid != os.geteuid()
                or stat.S_IMODE(value.st_mode) != 0o600 or value.st_nlink != 1
                or (value.st_dev, value.st_ino) != (expected.st_dev, expected.st_ino)
                or (value.st_dev, value.st_ino) != (path.st_dev, path.st_ino)
                or value.st_size != self.written
                or (check_version and self._file_version(value) != self.file_version)):
            raise OSError("diagnostic file identity, mode or extent changed")

    @staticmethod
    def _checked_event(value):
        if (type(value) is not dict or type(value.get("event")) is not str
                or value["event"] not in _OBSERVATION_EVENTS):
            raise ValueError("bounded diagnostic event required")
        integers = {"controller_pid", "rpc_id", "frame_bytes", "written_bytes", "chunk_bytes",
                    "buffered_bytes", "response_bytes", "elapsed_ns", "phase_sequence"}
        hashes = {"request_sha256", "call_sha256", "response_sha256", "buffered_sha256"}
        booleans = {"response_id_matches", "owner_envelope_identity_consistent", "terminal_publication_confirmed"}
        enums = {"method": _OBSERVATION_METHODS, "tool": _OBSERVATION_TOOLS,
                 "phase": _OBSERVATION_PHASES,
                 "domain_status": frozenset(("accepted", "unknown", "completed", "rejected", "other")),
                 "owner_state": frozenset(("accepted", "unknown", "launching", "running", "succeeded",
                                           "failed", "cancelled", "timed_out", "retired_unobserved"))}
        for key, item in value.items():
            if key == "event":
                continue
            if key in integers:
                valid = type(item) is int and 0 <= item < 1 << 63
            elif key in hashes:
                valid = type(item) is str and re.fullmatch(r"[0-9a-f]{64}", item) is not None
            elif key in booleans:
                valid = type(item) is bool
            elif key in enums:
                valid = type(item) is str and item in enums[key]
            elif key == "owner_reference":
                valid = type(item) is dict and _observation_owner(item) == item
            else:
                valid = False
            if not valid:
                raise ValueError("unexpected or malformed diagnostic field")
        return value

    def __call__(self, event):
        if self.failed or self.closed:
            raise OSError("original diagnostic journal is unavailable")
        try:
            event = self._checked_event(event)
            row = {"schema": "hepta.hia.mcp-observation.v1", "sequence": self.sequence + 1,
                   "monotonic_ns": str(time.monotonic_ns()), **event}
            raw = json_bytes(row) + b"\n"
            if len(raw) > MAX_OBSERVATION_EVENT_BYTES or self.written + len(raw) > MAX_OBSERVATION_JOURNAL_BYTES:
                raise OSError("diagnostic journal exceeded its fixed byte bound")
            self._check_identity()
            offset = 0
            while offset < len(raw):
                count = os.write(self.fd, raw[offset:])
                if count <= 0:
                    raise OSError("diagnostic write made no progress")
                offset += count
            self.written += len(raw)
            os.fsync(self.fd)
            self._check_identity(check_version=False)
            self.file_version = self._file_version(os.fstat(self.fd))
            self.sequence += 1
        except BaseException:
            self.failed = True
            raise

    @contextmanager
    def phase(self, phase, **metadata):
        self({"event": "phase_started", "phase": phase, **metadata})
        sequence, started = self.sequence, time.monotonic_ns()
        try:
            yield
        except BaseException:
            # The body may already have fenced the stream after a sink failure.
            # A secondary diagnostic failure must not replace its interruption
            # or original error, and must never cause the RPC to be resubmitted.
            if not self.failed:
                try:
                    self({"event": "phase_left_without_completion", "phase": phase,
                          "phase_sequence": sequence, "elapsed_ns": time.monotonic_ns() - started, **metadata})
                except BaseException:
                    self.failed = True
            raise
        self({"event": "phase_completed", "phase": phase,
              "phase_sequence": sequence, "elapsed_ns": time.monotonic_ns() - started, **metadata})

    def close(self):
        if not self.closed:
            self.closed = True
            if self.fd is not None:
                os.close(self.fd)
            os.close(self.directory_fd)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()


class MCPStdio:
    """An actual newline-delimited MCP client with bounded waits and readback.

    The server command is administrator supplied on this CLI, never a HIA tool
    argument. A nonterminal HIA operation is observed by replaying its exact
    original call; a fresh request key is never manufactured for a retry.
    """

    def __init__(self, command, *, cwd=None, env=None, timeout=180, observer=None):
        self.timeout = timeout
        self.observer = observer
        self.stderr_file = tempfile.TemporaryFile(mode="w+b")
        self.process = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=self.stderr_file,
                                        bufsize=0, start_new_session=True)
        self.counter = 0
        self.pending_bytes = b""
        self.protocol_records = []
        self.write_failed = False
        try:
            self._observe({"event": "session_opened", "controller_pid": self.process.pid})
            os.set_blocking(self.process.stdin.fileno(), False)
            deadline = time.monotonic() + self.timeout
            self.initialized = self.rpc("initialize", {
                "protocolVersion": "2025-03-26", "capabilities": {},
                "clientInfo": {"name": "hia-agent-native-qualification", "version": "1"}},
                deadline=deadline)
            self.notify("notifications/initialized", {}, deadline=deadline)
        except BaseException:
            self.close()
            raise

    def _observe(self, event):
        observer = getattr(self, "observer", None)
        if observer is not None:
            try:
                observer(event)
            except BaseException as error:
                # A diagnostic failure may follow a partial/full write or a
                # response. Fence this stream; never resubmit an original call.
                self._fence_write()
                if not isinstance(error, Exception):
                    raise
                raise MCPTransportFailure("MCP diagnostic sink failed; operation outcome is unknown") from error

    @staticmethod
    def _request_metadata(message, payload):
        method = message.get("method")
        result = {"method": method if type(method) is str and method in _OBSERVATION_METHODS else "other",
                  "request_sha256": sha256(payload).hexdigest(), "frame_bytes": len(payload)}
        if type(message.get("id")) is int:
            result["rpc_id"] = message["id"]
        params = message.get("params")
        if method == "tools/call" and isinstance(params, dict):
            name = params.get("name")
            result["tool"] = name if type(name) is str and name in _OBSERVATION_TOOLS else "other"
            result["call_sha256"] = sha256(json_bytes(params)).hexdigest()
            if type(name) is str and name in {"process_status", "process_read", "process_wait", "process_cancel"}:
                owner = _observation_owner(params.get("arguments"))
                if owner is not None:
                    result["owner_reference"] = owner
        return result

    def _response_metadata(self, request, response):
        raw = json_bytes(response)
        result = {"rpc_id": request["id"],
                  # JSON booleans are not numeric RPC IDs. Numerically equal
                  # JSON numbers (such as 1 and 1.0) share this observation;
                  # the original transport admission comparison is unchanged.
                  "response_id_matches": (isinstance(response, dict)
                      and type(response.get("id")) in (int, float)
                      and response.get("id") == request["id"]),
                  "response_sha256": sha256(raw).hexdigest(), "response_bytes": len(raw)}
        if not isinstance(response, dict):
            return result
        # Retain only a typed HIA operation reference. This is an observation,
        # not a new terminal receipt or an authorization to observe another job.
        try:
            envelope = self._domain_result(response.get("result", {}))
        except (QualificationFailure, TypeError, ValueError, AttributeError):
            return result
        status = envelope.get("status")
        result["domain_status"] = status if type(status) is str and status in {"accepted", "unknown", "completed", "rejected"} else "other"
        owner = _observation_owner(envelope.get("operation"))
        if owner is not None:
            result["owner_reference"] = owner
            # Only the envelope's internal request-ID/digest consistency is
            # checked here. The independent response_id_matches field records
            # RPC-ID matching; neither field authorizes this owner or proves its
            # completion or its binding to the current request's parameters.
            result["owner_envelope_identity_consistent"] = self._pending_operation_identity(envelope) is not None
        return result

    def _check_write_channel(self):
        if self.write_failed:
            raise MCPTransportFailure("MCP request stream is closed after a failed write; operation outcome is unknown")

    def _fence_write(self):
        self.write_failed = True
        # A partial JSON frame cannot be followed by another request. Closing
        # this unbuffered pipe does not wait for or cancel the remote operation.
        try:
            self.process.stdin.close()
        except OSError:
            pass

    def _write_message(self, message, deadline):
        self._check_write_channel()
        if time.monotonic() >= deadline:
            raise TimeoutError("MCP request deadline expired before encoding; operation outcome is unknown")
        payload = memoryview(json_bytes(message) + b"\n")
        offset = 0
        try:
            observed = getattr(self, "observer", None) is not None
            metadata = self._request_metadata(message, payload) if observed else None
            if observed:
                self._observe({"event": "rpc_prepared", **metadata})
            descriptor = self.process.stdin.fileno()
            while offset < len(payload):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("MCP request write deadline expired; operation outcome is unknown")
                try:
                    _, ready, _ = select.select([], [descriptor], [], min(remaining, 1))
                    if not ready:
                        if self.process.poll() is not None:
                            raise MCPTransportFailure("MCP server exited during request write; operation outcome is unknown")
                        continue
                    if time.monotonic() >= deadline:
                        raise TimeoutError("MCP request write deadline expired; operation outcome is unknown")
                    written = os.write(descriptor, payload[offset:])
                except (BlockingIOError, InterruptedError):
                    continue
                if written <= 0:
                    raise MCPTransportFailure("MCP request write made no progress; operation outcome is unknown")
                offset += written
                if observed:
                    self._observe({"event": "request_write_progress", "written_bytes": offset, **metadata})
            if observed:
                self._observe({"event": "request_written", "written_bytes": offset, **metadata})
            if time.monotonic() >= deadline:
                raise TimeoutError("MCP request write deadline expired; operation outcome is unknown")
        except TimeoutError:
            self._fence_write()
            raise
        except OSError as error:
            self._fence_write()
            raise MCPTransportFailure("MCP request write failed; operation outcome is unknown") from error
        except BaseException:
            self._fence_write()
            raise

    def notify(self, method, params, *, deadline=None):
        local_deadline = time.monotonic() + self.timeout
        deadline = local_deadline if deadline is None else min(deadline, local_deadline)
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        self._write_message(message, deadline)

    def _read_message(self, deadline):
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("MCP response deadline expired; operation outcome is unknown")
            if b"\n" in self.pending_bytes:
                line, self.pending_bytes = self.pending_bytes.split(b"\n", 1)
                if line.strip():
                    return json.loads(line)
                continue
            ready, _, _ = select.select([self.process.stdout], [], [], min(remaining, 1))
            if not ready:
                if self.process.poll() is not None:
                    raise MCPTransportFailure("MCP server exited; operation outcome is unknown: " + self.stderr())
                continue
            chunk = os.read(self.process.stdout.fileno(), 65536)
            if not chunk:
                raise MCPTransportFailure("MCP stream closed; operation outcome is unknown: " + self.stderr())
            self.pending_bytes += chunk
            if getattr(self, "observer", None) is not None:
                self._observe({"event": "response_read_progress", "rpc_id": self.counter,
                    "chunk_bytes": len(chunk), "buffered_bytes": len(self.pending_bytes),
                    "buffered_sha256": sha256(self.pending_bytes).hexdigest()})
            if len(self.pending_bytes) > 4 * 1024 * 1024:
                raise QualificationFailure("MCP response exceeded qualification client limit")

    def rpc(self, method, params, *, deadline=None):
        self._check_write_channel()
        local_deadline = time.monotonic() + self.timeout
        deadline = local_deadline if deadline is None else min(deadline, local_deadline)
        if time.monotonic() >= deadline:
            raise TimeoutError("MCP response deadline expired before request admission")
        self.counter += 1
        request = {"jsonrpc": "2.0", "id": self.counter, "method": method, "params": params}
        self._write_message(request, deadline)
        while True:
            response = self._read_message(deadline)
            self.protocol_records.append({"request": request, "response": response})
            if getattr(self, "observer", None) is not None:
                self._observe({"event": "response_received", **self._response_metadata(request, response)})
            if time.monotonic() >= deadline:
                raise TimeoutError("MCP response deadline expired; operation outcome is unknown")
            # JSON Boolean IDs cannot match this client's numeric request IDs.
            if (type(response.get("id")) not in (int, float)
                    or response.get("id") != request["id"]):
                continue
            if "error" in response:
                raise QualificationFailure(f"MCP {method} error: {response['error']}")
            return response["result"]

    @staticmethod
    def _domain_result(result):
        structured = result.get("structuredContent")
        if isinstance(structured, dict) and "contract_version" in structured:
            return structured
        for content in result.get("content", []):
            if content.get("type") == "text":
                try:
                    value = json.loads(content["text"])
                except (ValueError, TypeError):
                    continue
                if isinstance(value, dict) and "contract_version" in value:
                    return value
        raise QualificationFailure("MCP tool returned no typed HIA envelope: " + json.dumps(result))

    @staticmethod
    def _pending_operation_identity(result):
        operation = result.get("operation")
        if (result.get("contract_version") != "hepta.hia.agent-native.v1"
                or not isinstance(operation, dict)):
            return None
        host, job, digest = (operation.get(name)
                             for name in ("host", "job_id", "request_sha256"))
        if (not isinstance(host, str) or not host
                or not isinstance(job, str) or not job
                or not isinstance(digest, str) or len(digest) != 64
                or any(character not in "0123456789abcdef" for character in digest)
                or result.get("request_id") != "hia_" + digest):
            return None
        return result["contract_version"], host, job, digest

    def call(self, tool, arguments):
        deadline = time.monotonic() + self.timeout
        # Freeze the original JSON call even if its caller later mutates a dict.
        params = json.loads(json_bytes({"name": tool, "arguments": arguments}))
        pending, unknown, identity = None, None, None
        while True:
            if pending is not None and time.monotonic() >= deadline:
                return unknown if unknown is not None else pending
            try:
                result = self._domain_result(self.rpc(
                    "tools/call", params, deadline=deadline))
                if time.monotonic() >= deadline:
                    raise TimeoutError("MCP tool response deadline expired; operation outcome is unknown")
            except (TimeoutError, MCPTransportFailure):
                if pending is None:
                    raise
                # A failed observation keeps the last original job handle;
                # it grants neither completion nor a replacement request key.
                return unknown if unknown is not None else pending
            observed = self._pending_operation_identity(result)
            status = result.get("status")
            if identity is not None and (
                    result.get("contract_version") != identity[0]
                    or ((status in ("accepted", "unknown") or "operation" in result)
                        and observed != identity)):
                failure = MCPTransportFailure(
                    "MCP observation changed the original operation; outcome is unknown")
                failure.original_operation = dict(zip(
                    ("host", "job_id", "request_sha256"), identity[1:]))
                raise failure
            if status != "accepted":
                error = result.get("error")
                if not (status == "unknown" and isinstance(error, dict)
                        and error.get("code") == "HIA_OPERATION_UNKNOWN"
                        and error.get("phase") == "runtime_observation"
                        and error.get("retry_action") == "observe_original"
                        and observed is not None
                        and (pending is None or identity is not None)):
                    # Completed domain envelopes omit operation. Runtime has
                    # already checked this exact request, original job, fresh
                    # terminal proof, and the complete bound Worker report.
                    return result
                # Only the same bound Runtime operation may be observed again.
                # Later accepted replies cannot erase an unresolved unknown.
                unknown = result
            if pending is None:
                identity = observed
            pending = result
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return unknown if unknown is not None else pending
            time.sleep(min(0.05, remaining))

    def list_tools(self):
        # Discovery is one bounded operation even when the server paginates it.
        # A repeated cursor cannot restart that budget or grow the catalog forever.
        deadline = time.monotonic() + self.timeout
        tools, names, cursors = [], set(), set()
        params, total_bytes = {}, 0
        for _ in range(MAX_CATALOG_PAGES):
            result = self.rpc("tools/list", params, deadline=deadline)
            if time.monotonic() >= deadline:
                raise TimeoutError("MCP tool discovery deadline expired")
            if not isinstance(result, dict) or not isinstance(result.get("tools"), list):
                raise QualificationFailure("MCP tools/list omitted a tool array")
            total_bytes += len(json_bytes(result))
            if total_bytes > MAX_CATALOG_BYTES or len(tools) + len(result["tools"]) > MAX_CATALOG_TOOLS:
                raise QualificationFailure("MCP tool catalog exceeded qualification client limit")
            for tool in result["tools"]:
                name = tool.get("name") if isinstance(tool, dict) else None
                if not isinstance(name, str) or not name or name in names:
                    raise QualificationFailure("MCP tool catalog has a malformed or repeated tool name")
                names.add(name)
                tools.append(tool)
            # MCP ends pagination by omitting nextCursor. A present cursor is
            # an opaque string, including an empty string; JSON null is not an
            # alternate end marker and cannot certify a complete observation.
            if "nextCursor" not in result:
                return tools
            cursor = result["nextCursor"]
            if not isinstance(cursor, str) or cursor in cursors:
                raise QualificationFailure("MCP tool catalog has an invalid or repeated cursor")
            cursors.add(cursor)
            params = {"cursor": cursor}
        raise QualificationFailure("MCP tool catalog exceeded qualification page limit")

    def stderr(self):
        self.stderr_file.flush()
        return os.pread(self.stderr_file.fileno(), 65536, 0).decode("utf-8", errors="replace")

    def close(self):
        if self.process.stdin and not self.process.stdin.closed:
            try:
                self.process.stdin.close()
            except OSError:
                pass
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        if self.process.stdout and not self.process.stdout.closed:
            self.process.stdout.close()
        self.stderr_file.close()

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()
