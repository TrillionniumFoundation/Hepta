"""Actual stdio MCP with durable exact-intent replay and one cell deadline.

This client has no domain-service fallback. Its binding checker is supplied by
the source-pinned installed-release qualification reader. A transport failure
leaves the original request pending; only that identical request may resume.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import fcntl
import json
import os
from pathlib import Path
import select
import stat
import time

from jsonschema import Draft202012Validator

from tools.hia_agent_native_transport import MCPStdio, QualificationFailure, strict_jsonrpc_message

TOOLS = frozenset((
    "hia_describe", "hia_artifact", "hia_read", "hia_context", "hia_inspect",
    "hia_candidate", "hia_verify", "hia_emit", "hia_evaluate", "hia_adopt",
    "hia_rollback",
))
SCHEMA = "hepta.hia.maintenance-mcp-journal.v3"
MAX_FRAME = 4 << 20
MAX_JOURNAL = 64 << 20
MAX_CALLS = 192


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def require(ok, message):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_MCP: " + message)


class PendingOutcome(RuntimeError):
    """The existing operation remains bound; this does not mean it failed."""


class CellMCPStdio(MCPStdio):
    """Keep writes and reads inside the same original absolute cell interval."""

    def __init__(self, command, *, deadline_ns, **kwargs):
        require(type(deadline_ns) is int, "absolute transport deadline")
        self.cell_deadline_ns = deadline_ns
        self.write_failed = False
        super().__init__(command, **kwargs)

    def _deadline_ns(self):
        return min(self.cell_deadline_ns,
                   time.monotonic_ns() + int(self.timeout * 1_000_000_000))

    def _write(self, value, deadline_ns):
        if self.write_failed:
            raise PendingOutcome("close the original failed write transport before reconnecting")
        data = encoded(value) + b"\n"
        require(len(data) <= MAX_FRAME, "MCP request frame extent")
        descriptor = self.process.stdin.fileno()
        os.set_blocking(descriptor, False)
        offset = 0
        try:
            while offset < len(data):
                remaining = deadline_ns - time.monotonic_ns()
                if remaining <= 0:
                    raise TimeoutError("original MCP write deadline expired; outcome is unknown")
                unused, writable, exceptional = select.select(
                    [], [descriptor], [descriptor], remaining / 1_000_000_000)
                if exceptional:
                    raise BrokenPipeError("original MCP input pipe failed")
                if not writable:
                    continue
                # A readiness wakeup never extends the original deadline.
                if time.monotonic_ns() >= deadline_ns:
                    raise TimeoutError("original MCP write deadline expired; outcome is unknown")
                try:
                    count = os.write(descriptor, data[offset:])
                except BlockingIOError:
                    continue
                if count <= 0:
                    raise BrokenPipeError("original MCP input pipe closed")
                offset += count
        except BaseException:
            # In particular, a partial frame cannot be followed by another
            # request on this stream. The original intent remains pending.
            self.write_failed = True
            raise

    def notify(self, method, params):
        self._write({"jsonrpc": "2.0", "method": method, "params": params}, self._deadline_ns())

    def rpc(self, method, params):
        self.counter += 1
        request = {"jsonrpc": "2.0", "id": self.counter, "method": method, "params": params}
        deadline_ns = self._deadline_ns()
        self._write(request, deadline_ns)
        while True:
            if time.monotonic_ns() >= deadline_ns:
                raise TimeoutError("original MCP response deadline expired; outcome is unknown")
            response = self._read_message(deadline_ns / 1_000_000_000)
            if time.monotonic_ns() >= deadline_ns:
                raise TimeoutError("original MCP response deadline expired; outcome is unknown")
            self.protocol_records.append({"request": request, "response": response})
            if not isinstance(response, dict):
                raise QualificationFailure("MCP server emitted a non-object JSON-RPC message")
            if "id" not in response:
                if response.get("jsonrpc") != "2.0" or not isinstance(response.get("method"), str):
                    raise QualificationFailure("MCP server emitted a malformed notification")
                continue
            if type(response["id"]) is not type(request["id"]) or response["id"] != request["id"]:
                continue
            if (response.get("jsonrpc") != "2.0"
                    or ("error" in response) == ("result" in response)):
                raise QualificationFailure("MCP server emitted a malformed matching response")
            if "error" in response:
                raise QualificationFailure(f"MCP {method} error: {response['error']}")
            return response["result"]


def domain_result(result):
    require(type(result) is dict and result.get("isError", False) is False,
            "failed or malformed MCP tool wrapper")
    variants = []
    structured = result.get("structuredContent")
    if type(structured) is dict and "contract_version" in structured:
        variants.append(structured)
    for part in result.get("content", []):
        if type(part) is dict and part.get("type") == "text":
            try:
                value = strict_jsonrpc_message(part["text"])
            except (ValueError, AssertionError, TypeError):
                continue
            if type(value) is dict and "contract_version" in value:
                variants.append(value)
    require(variants and all(encoded(item) == encoded(variants[0]) for item in variants),
            "missing or conflicting typed domain envelopes")
    return deepcopy(variants[0])


class DurableMCP:
    def __init__(self, *, command, cwd, env, catalog_raw, journal_path,
                 origin_ns, deadline_ns, parent_binding, check_parent,
                 resume=False):
        require(type(command) is list and command and all(type(x) is str for x in command)
                and Path(command[0]).is_absolute(), "explicit absolute server argv")
        require(type(origin_ns) is int and type(deadline_ns) is int
                and origin_ns < deadline_ns, "original monotonic cell interval")
        require(callable(check_parent), "installed-parent reader is mandatory")
        self.command, self.cwd, self.env = deepcopy(command), str(cwd), deepcopy(env)
        self.origin_ns, self.deadline_ns = origin_ns, deadline_ns
        self.parent_binding, self.check_parent = deepcopy(parent_binding), check_parent
        require(type(self.parent_binding) is dict
                and type(self.parent_binding.get("auxiliary_inventory")) is list,
                "parent qualification must freeze the complete auxiliary inventory")
        auxiliary = self.parent_binding["auxiliary_inventory"]
        require(all(type(row) is dict and type(row.get("name")) is str and row["name"]
                    and not row["name"].startswith("hia_") for row in auxiliary),
                "invalid parent-qualified auxiliary tool row")
        self.auxiliary = {row["name"]: deepcopy(row) for row in auxiliary}
        require(len(self.auxiliary) == len(auxiliary), "duplicate auxiliary tool")
        self.catalog_raw = bytes(catalog_raw)
        catalog = strict_jsonrpc_message(self.catalog_raw)
        require(type(catalog) is dict and type(catalog.get("tools")) is list, "catalog")
        require(all(type(row) is dict and type(row.get("name")) is str
                    for row in catalog["tools"]), "catalog tool rows")
        self.tools = {row["name"]: row for row in catalog["tools"]}
        require(len(catalog["tools"]) == len(self.tools) and set(self.tools) == TOOLS,
                "the same exact eleven business tools are required")
        self.inputs = {name: Draft202012Validator(row["inputSchema"]) for name, row in self.tools.items()}
        self.outputs = {name: Draft202012Validator(row["outputSchema"]) for name, row in self.tools.items()}
        self.transport = None
        self.pending = None
        self.request_keys = {}
        self.calls = 0
        self.wire_calls = 0
        self.sequence = 0
        self.previous = "0" * 64
        self.fd = None
        self.journal_broken = False
        self.journal_path = Path(journal_path)
        require(self.journal_path.is_absolute()
                and self.journal_path.parent.resolve(strict=True) == self.journal_path.parent,
                "journal parent must be an existing physical absolute directory")
        parent_info = self.journal_path.parent.stat()
        require(parent_info.st_uid == os.geteuid() and stat.S_IMODE(parent_info.st_mode) == 0o700,
                "journal parent must be owned and private")
        self.parent_identity = (parent_info.st_dev, parent_info.st_ino)
        self.journal_size = 0
        self.boot_id = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        self.header = {
            "schema": SCHEMA, "kind": "header", "boot_id": self.boot_id,
            "origin_ns": origin_ns, "deadline_ns": deadline_ns, "command": self.command,
            "cwd": self.cwd, "environment": self.env,
            "catalog_sha256": sha256(self.catalog_raw).hexdigest(),
            "parent_binding": self.parent_binding,
        }
        # Environment must be an explicit public, credential-free allowlist.
        require(type(self.env) is dict and set(self.env) <= {
            "PATH", "LANG", "LC_ALL", "PYTHONDONTWRITEBYTECODE", "RUST_LOG"},
            "environment outside the frozen noncredential allowlist")
        flags = os.O_RDWR | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
        if not resume:
            flags |= os.O_CREAT | os.O_EXCL
        try:
            # One descriptor owns both replay and every later append. Its
            # nonblocking exclusive writer lock survives until close().
            self.fd = os.open(self.journal_path, flags, 0o600)
            try:
                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise ValueError("journal already has an exclusive writer") from error
            self.journal_stamp = self._journal_info()
            if resume:
                self._load()
            else:
                self._append(self.header)
                parent_fd = os.open(self.journal_path.parent,
                                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
                try:
                    os.fsync(parent_fd)
                finally:
                    os.close(parent_fd)
        except BaseException:
            if self.fd is not None:
                os.close(self.fd)
                self.fd = None
            raise

    def remaining_ns(self):
        return max(0, self.deadline_ns - time.monotonic_ns())

    @staticmethod
    def _stamp(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
                info.st_size, info.st_mtime_ns, info.st_ctime_ns)

    def _journal_info(self):
        require(self.fd is not None, "journal writer is closed")
        parent = self.journal_path.parent.lstat()
        require(self.journal_path.parent.resolve(strict=True) == self.journal_path.parent
                and stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.geteuid()
                and stat.S_IMODE(parent.st_mode) == 0o700
                and (parent.st_dev, parent.st_ino) == self.parent_identity,
                "journal parent changed or is no longer private")
        opened, named = os.fstat(self.fd), self.journal_path.lstat()
        require(stat.S_ISREG(opened.st_mode) and opened.st_uid == os.geteuid()
                and opened.st_nlink == 1 and stat.S_IMODE(opened.st_mode) == 0o600
                and 0 <= opened.st_size <= MAX_JOURNAL
                and self._stamp(opened) == self._stamp(named),
                "journal descriptor/path identity, ownership or extent changed")
        return self._stamp(opened)

    def _load(self):
        before = self._journal_info()
        parts, offset = [], 0
        while offset < before[5]:
            part = os.pread(self.fd, min(65536, before[5] - offset), offset)
            require(part, "short journal read")
            parts.append(part)
            offset += len(part)
        raw = b"".join(parts)
        require(self._journal_info() == before == self.journal_stamp
                and raw.endswith(b"\n"), "changed or partial journal")
        self.journal_size = len(raw)
        for number, line in enumerate(raw.splitlines()):
            envelope = strict_jsonrpc_message(line)
            require(type(envelope) is dict and set(envelope) == {"sequence", "previous_sha256", "event"}
                    and type(envelope["sequence"]) is int and envelope["sequence"] == number
                    and envelope["previous_sha256"] == self.previous, "journal chain")
            event = envelope["event"]
            require(type(event) is dict, "journal event")
            if number == 0:
                require(encoded(event) == encoded(self.header),
                        "resume may not change source, parent, boot or budget")
            else:
                self._apply(event)
            self.previous = sha256(line).hexdigest()
            self.sequence += 1

    def _apply(self, event):
        require(type(event) is dict and type(event.get("kind")) is str, "journal event kind")
        kind = event["kind"]
        if kind == "intent":
            require(self.pending is None and self.calls < MAX_CALLS, "pending intent or call bound")
            request = event["request"]
            require(type(request) is dict and set(request) == {"tool", "arguments"}
                    and request["tool"] in TOOLS, "closed recorded business request")
            self.inputs[request["tool"]].validate(request["arguments"])
            key = event["request"]["arguments"].get("request_key")
            if key is not None:
                require(key not in self.request_keys
                        or encoded(self.request_keys[key]) == encoded(event["request"]),
                        "request key changed body or business tool")
                self.request_keys[key] = deepcopy(event["request"])
            self.pending = deepcopy(event["request"])
            self.calls += 1
        elif kind == "terminal":
            require(self.pending is not None and encoded(event["request"]) == encoded(self.pending),
                    "terminal changed original request")
            response = event["response"]
            self.outputs[self.pending["tool"]].validate(response)
            require(response["status"] in {"completed", "rejected"}, "pending or unknown is not terminal")
            self.pending = None
        elif kind == "dispatch":
            require(self.pending is not None and encoded(event["request"]) == encoded(self.pending)
                    and self.wire_calls < MAX_CALLS, "exact original dispatch and wire-call bound")
            self.wire_calls += 1
        elif kind in {"accepted", "unknown"}:
            require(self.pending is not None and encoded(event["request"]) == encoded(self.pending),
                    "observation changed original request")
            if kind == "accepted":
                self.outputs[self.pending["tool"]].validate(event["response"])
                require(event["response"]["status"] == "accepted", "invalid accepted observation")
        elif kind not in {"connected", "closed"}:
            raise ValueError("unknown durable journal event")

    def _append(self, event):
        require(self.fd is not None and not self.journal_broken,
                "journal writer is closed or has an unresolved write failure")
        # Validate the complete transition without changing live state or a
        # single durable byte. A rejected 193rd intent must remain reopenable.
        preview = object.__new__(DurableMCP)
        preview.__dict__ = dict(self.__dict__)
        preview.pending = deepcopy(self.pending)
        preview.request_keys = deepcopy(self.request_keys)
        if type(event) is dict and event.get("kind") == "header":
            require(self.sequence == 0 and encoded(event) == encoded(self.header), "journal header")
        else:
            preview._apply(event)
        envelope = {"sequence": self.sequence, "previous_sha256": self.previous, "event": event}
        raw = encoded(envelope)
        require(len(raw) <= MAX_FRAME and self.journal_size + len(raw) + 1 <= MAX_JOURNAL,
                "journal capacity exhausted before dispatch")
        data = raw + b"\n"
        try:
            require(self._journal_info() == self.journal_stamp, "journal changed before append")
            offset = 0
            while offset < len(data):
                count = os.write(self.fd, data[offset:])
                require(count > 0, "short journal append")
                offset += count
            os.fsync(self.fd)
            after = self._journal_info()
            require(after[:5] == self.journal_stamp[:5]
                    and after[5] == self.journal_size + len(data)
                    and os.pread(self.fd, len(data), self.journal_size) == data,
                    "journal append identity or readback changed")
            self.journal_stamp = after
        except BaseException:
            # A partially persisted event must never be followed by more
            # records, including a manufactured "unknown" observation.
            self.journal_broken = True
            raise
        self.journal_size += len(data)
        self.previous = sha256(raw).hexdigest()
        self.sequence += 1
        self.pending, self.request_keys = preview.pending, preview.request_keys
        self.calls, self.wire_calls = preview.calls, preview.wire_calls

    def _parent_unchanged(self):
        require(encoded(self.check_parent()) == encoded(self.parent_binding), "installed release parent changed")

    def connect(self):
        require(self.fd is not None and not self.journal_broken, "journal writer is unavailable")
        require(self.transport is None, "close original transport before reconnecting")
        require(self.remaining_ns() > 0, "original cell deadline expired")
        self._parent_unchanged()
        require(self.remaining_ns() > 0, "deadline during parent admission")
        transport = CellMCPStdio(self.command, cwd=self.cwd, env=self.env,
                                timeout=min(30, self.remaining_ns() / 1e9),
                                deadline_ns=self.deadline_ns)
        try:
            actual, cursor = [], None
            for _ in range(16):
                require(self.remaining_ns() > 0, "deadline during tool discovery")
                transport.timeout = min(30, self.remaining_ns() / 1e9)
                response = transport.rpc("tools/list", {} if cursor is None else {"cursor": cursor})
                require(type(response) is dict and type(response.get("tools")) is list, "tool list")
                actual.extend(response["tools"])
                next_cursor = response.get("nextCursor")
                if next_cursor is None:
                    break
                require(type(next_cursor) is str and next_cursor and next_cursor != cursor, "tool cursor")
                cursor = next_cursor
            else:
                raise ValueError("tool list page bound")
            require(all(type(row) is dict and type(row.get("name")) is str
                        for row in actual), "actual tool row shape")
            mapping = {row["name"]: row for row in actual}
            require(len(mapping) == len(actual)
                    and set(mapping) == TOOLS | set(self.auxiliary), "actual tool inventory differs")
            for name, expected in self.tools.items():
                require(all(encoded(mapping[name].get(key)) == encoded(expected[key])
                            for key in ("inputSchema", "outputSchema")), "actual schema differs: " + name)
            for name, expected in self.auxiliary.items():
                require(encoded(mapping[name]) == encoded(expected), "actual auxiliary tool differs: " + name)
            self._parent_unchanged()
            require(self.remaining_ns() > 0, "deadline during connected parent admission")
            self._append({"kind": "connected", "monotonic_ns": time.monotonic_ns(),
                          "initialize": transport.initialized, "tools": actual})
            self.transport = transport
        except BaseException:
            transport.close()
            raise

    def call(self, tool, arguments):
        require(self.fd is not None and not self.journal_broken, "journal writer is unavailable")
        require(tool in TOOLS and type(arguments) is dict, "business request shape")
        request = {"tool": tool, "arguments": deepcopy(arguments)}
        self.inputs[tool].validate(arguments)
        if self.pending is None:
            require(self.transport is not None and self.remaining_ns() > 0, "no live bounded transport")
            key = arguments.get("request_key")
            require(key is None or key not in self.request_keys
                    or encoded(self.request_keys[key]) == encoded(request),
                    "request key changed body or business tool")
            self._parent_unchanged()
            require(self.remaining_ns() > 0, "deadline during request parent admission")
            self._append({"kind": "intent", "request": request, "monotonic_ns": time.monotonic_ns()})
        else:
            require(encoded(request) == encoded(self.pending),
                    "unresolved original operation forbids any replacement request")
        return self.resume_pending()

    def resume_pending(self):
        require(self.fd is not None and not self.journal_broken, "journal writer is unavailable")
        require(self.pending is not None and self.transport is not None, "original request and transport required")
        request = deepcopy(self.pending)
        while True:
            # Replaying an already durable request is still a new dispatch.
            # Re-admit its original installation before every wire attempt.
            self._parent_unchanged()
            remaining = self.remaining_ns()
            if remaining <= 0:
                raise PendingOutcome("original cell deadline expired; retain exact pending request")
            if self.wire_calls >= MAX_CALLS:
                raise PendingOutcome("original wire-call bound exhausted; retain exact pending request")
            try:
                self._append({"kind": "dispatch", "request": request,
                              "monotonic_ns": time.monotonic_ns()})
                remaining = self.remaining_ns()
                if remaining <= 0:
                    raise PendingOutcome("deadline during durable dispatch; retain exact pending request")
                self.transport.timeout = min(30, remaining / 1e9)
                wrapper = self.transport.rpc("tools/call", {
                    "name": request["tool"], "arguments": deepcopy(request["arguments"])})
                response = domain_result(wrapper)
                self.outputs[request["tool"]].validate(response)
                self._parent_unchanged()
                if response["status"] in {"completed", "rejected"}:
                    self._append({"kind": "terminal", "request": request, "response": response,
                                  "monotonic_ns": time.monotonic_ns()})
                    return response
                if response["status"] != "accepted":
                    raise PendingOutcome("server reported an unknown original outcome")
                self._append({"kind": "accepted", "request": request, "response": response,
                              "monotonic_ns": time.monotonic_ns()})
            except BaseException as error:
                if not self.journal_broken:
                    self._append({"kind": "unknown", "request": request, "error_type": type(error).__name__,
                                  "error": str(error)[:2048], "monotonic_ns": time.monotonic_ns()})
                raise PendingOutcome("original MCP request remains pending") from error
            time.sleep(min(0.05, self.remaining_ns() / 1e9))

    def disconnect(self):
        if self.transport is not None:
            transport, self.transport = self.transport, None
            transport.close()
            if self.journal_broken:
                return
            self._parent_unchanged()
            self._append({"kind": "closed", "monotonic_ns": time.monotonic_ns(),
                          "server_returncode": transport.process.returncode,
                          "pending_original_request": deepcopy(self.pending),
                          "remote_jobs_termination_inferred": False})

    def close(self):
        try:
            self.disconnect()
        finally:
            if self.fd is not None:
                os.close(self.fd)
                self.fd = None
