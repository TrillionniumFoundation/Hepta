"""Retain actual compiler stdin before launch, without granting semantic authority.

The ordinary artifact namespace owns the originals; temporary compilation
directories and failed compilers cannot remove them. Only bounded references
enter receipts. These records do not claim a compiler or target execution.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import math
import os
import threading
import time
import uuid

SCHEMA = "hepta.hia.compiler-stdin-custody.v1"
REQUEST_KIND = "compiler-stdin-request"
STDIN_KIND = "compiler-stdin-original"
RECORD_KIND = "compiler-stdin-custody"
COMPILER_FIELDS = (
    "compiler_manifest_sha256", "compiler_executable_sha256",
    "compiler_source_sha256", "compiler_cold_report_sha256", "compiler_provenance",
)


def _same_json(left, right):
    """Preserve JSON literal identity, including nested bool/int/float values."""
    try:
        canonical = lambda value: json.dumps(value, sort_keys=True, indent=2, allow_nan=False)
        return type(left) is type(right) and canonical(left) == canonical(right)
    except (ValueError, TypeError, RecursionError):
        return False


def _reject(message):
    from .hia_program_selfhost import SelfhostBuildRejected
    raise SelfhostBuildRejected("E_HIA_SELFHOST_STDIN_CUSTODY", message)


def _remaining(deadline):
    from .hia_program_selfhost import SelfhostBuildRejected
    if type(deadline) not in (int, float) or not math.isfinite(deadline):
        _reject("the original finite compilation deadline is required")
    if time.monotonic() >= deadline:
        raise SelfhostBuildRejected("E_HIA_SELFHOST_TIMEOUT",
                                   "stdin retention exhausted the original build deadline")


def _directories(store):
    from .hia_program_selfhost import _OutputDirectory
    root = _OutputDirectory(store.root)
    try:
        artifacts = _OutputDirectory(store.artifacts)
    except BaseException:
        root.close()
        raise
    return root, artifacts


def _read_original(store, reference, kind, metadata=None):
    """Join the issued namespace to its no-follow physical original."""
    from .hia_program_selfhost import _read
    from .hia_agent_store import MAX_ARTIFACT_BYTES
    raw, actual_metadata = store.get(reference, kind=kind)
    original = _read(store.artifacts / reference["sha256"], MAX_ARTIFACT_BYTES)
    if (original.raw != raw or sha256(raw).hexdigest() != reference["sha256"]
            or metadata is not None and not _same_json(actual_metadata, metadata)):
        _reject("retained artifact bytes or metadata differ from their original binding")
    return raw, original


class CompilerStdinCustody:
    """An internal single-use owner, not a caller-supplied publication callback."""
    def __init__(self, store, request, installation, *, deadline):
        from .hia_agent_store import AgentStore, decode_data, wire
        _remaining(deadline)
        if type(store) is not AgentStore:
            _reject("the current AgentStore owner is required")
        self.request = wire(request)
        request = decode_data(self.request)
        if (type(request) is not dict or request.get("tool") not in {"hia_emit", "hia_verify"}
                or type(request.get("arguments")) is not dict
                or request["tool"] == "hia_verify" and
                    "encoding_check" not in request["arguments"].get("claims", [])):
            _reject("an actual emit or encoding-check request binding is required")
        self.installation = decode_data(wire(installation))
        self.store, self.paths = store, (store.root, store.artifacts)
        self.owner = {"pid": os.getpid(), "parent_pid": os.getppid(),
                      "thread_id": threading.get_ident(), "created_ns": time.monotonic_ns()}
        self.invocation = uuid.uuid4().hex
        self.request_id = "r-" + sha256(self.request).hexdigest()
        self.tool, self.deadline = request["tool"], deadline
        self.bound, self.used, self.reference = None, False, None
        self.attempt_reference = None
        _remaining(deadline)

    def _check_owner(self):
        if ((os.getpid(), threading.get_ident()) !=
                (self.owner["pid"], self.owner["thread_id"])
                or (self.store.root, self.store.artifacts) != self.paths):
            _reject("stdin custody owner or artifact namespace changed")

    def bind(self, program, selection):
        from .hia_program_selfhost import _Selection, compiler_provenance
        self._check_owner()
        _remaining(self.deadline)
        if self.bound is not None or self.used or type(selection) is not _Selection:
            _reject("stdin custody requires one actual compiler selection")
        self.bound = {
            "core_sha256": program.sha256, "input_sha256": program.input_sha256,
            "compiler_manifest_sha256": selection.sha256,
            "compiler_executable_sha256": selection.value["executable_sha256"],
            "compiler_source_sha256": deepcopy(selection.value["source_sha256"]),
            "compiler_cold_report_sha256": selection.value["cold_report_sha256"],
            "compiler_provenance": compiler_provenance(selection.value),
        }
        _remaining(self.deadline)

    def _put_exact(self, raw, kind, metadata, deadline, directories):
        from .hia_program_selfhost import _identity
        _remaining(deadline)
        self._check_owner()
        for directory in directories:
            directory.check()
        reference = self.store.put(raw, kind, metadata)
        # An error after publication can use this originally issued reference;
        # it must not create a replacement diagnostic after the deadline.
        if kind == RECORD_KIND:
            self.reference = deepcopy(reference)
        elif kind == REQUEST_KIND:
            self.attempt_reference = deepcopy(reference)
        _remaining(deadline)
        retained, original = _read_original(self.store, reference, kind, metadata)
        if retained != raw:
            _reject("compiler stdin publication did not retain the supplied bytes")
        _remaining(deadline)
        descriptor = os.open(reference["sha256"], os.O_RDONLY | os.O_NOFOLLOW |
                             os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=directories[1].fd)
        try:
            if _identity(os.fstat(descriptor)) != original.identity:
                _reject("compiler stdin artifact changed before durable admission")
            os.fsync(descriptor)
            if _identity(os.fstat(descriptor)) != original.identity:
                _reject("compiler stdin artifact changed during durable admission")
        finally:
            os.close(descriptor)
        os.fsync(directories[1].fd)
        for directory in directories:
            directory.check()
        _remaining(deadline)
        return reference

    def retain(self, raw, *, deadline):
        """Retain the exact object later sliced by _run's os.write calls."""
        from .hia_agent_store import wire
        from .hia_program_selfhost import MAX_INPUT_BYTES
        self._check_owner()
        _remaining(deadline)
        deadline = min(self.deadline, deadline)
        _remaining(deadline)
        if (self.used or self.bound is None or type(raw) is not bytes
                or not 0 < len(raw) <= MAX_INPUT_BYTES):
            _reject("one original immutable bounded compiler stdin is required")
        self.used = True
        record = {"schema": SCHEMA, "invocation": self.invocation,
            "request_id": self.request_id, "tool": self.tool, "owner": deepcopy(self.owner),
            "installation": deepcopy(self.installation), **deepcopy(self.bound),
            "stdin_bytes": len(raw), "stdin_sha256": sha256(raw).hexdigest(),
            "retained_before_launch": True, "execution_observed": False}
        with self.store.lock:
            # Both journals run emission and encoding-check outside an effect
            # transaction. Never commit another effect, or issue a reference
            # that its failed transaction could subsequently roll back.
            if self.store.db.in_transaction:
                _reject("stdin originals must be retained outside an effect transaction")
            directories = _directories(self.store)
            try:
                request_ref = self._put_exact(self.request, REQUEST_KIND,
                    {**record, "retained_before_launch": False}, deadline, directories)
                stdin_ref = self._put_exact(raw, STDIN_KIND,
                    {"schema": SCHEMA, "invocation": self.invocation,
                     "request": request_ref, "binding": record}, deadline, directories)
                record.update(request=request_ref, stdin=stdin_ref)
                reference = self._put_exact(wire(record), RECORD_KIND, {}, deadline, directories)
            finally:
                for directory in reversed(directories):
                    directory.close()
        return deepcopy(reference)

    def attach_failure(self, error):
        # Already-issued references only: no new work after the deadline.
        reference = self.reference or self.attempt_reference
        if reference is not None:
            error.details_artifact = deepcopy(reference)


def check_retained_stdin(store, receipt, program, installation, *, request=None,
                         request_fields=None, deadline=None):
    """Read original artifacts; never reconstruct compiler stdin from Core."""
    from .hia_agent_store import decode_data, wire
    from .hia_program_selfhost import MAX_INPUT_BYTES
    if deadline is not None:
        _remaining(deadline)
    capture = receipt.get("capture") if type(receipt) is dict else None
    if type(capture) is not dict or type(capture.get("stdin_original")) is not dict:
        _reject("compiler receipt lacks its pre-launch original stdin reference")
    directories = _directories(store)
    try:
        original, _ = _read_original(store, capture["stdin_original"], RECORD_KIND, {})
        record = decode_data(original)
        fields = {"schema", "invocation", "request_id", "tool", "owner", "installation",
            "core_sha256", "input_sha256", *COMPILER_FIELDS, "stdin_bytes", "stdin_sha256",
            "retained_before_launch", "execution_observed", "request", "stdin"}
        if (type(record) is not dict or set(record) != fields or record["schema"] != SCHEMA
                or record["retained_before_launch"] is not True or record["execution_observed"] is not False
                or not _same_json(record["installation"], installation)
                or record["core_sha256"] != program.sha256 or record["input_sha256"] != program.input_sha256
                or any(not _same_json(record[name], receipt.get(name)) for name in COMPILER_FIELDS)):
            _reject("original compiler stdin source or subject binding differs")
        owner = record["owner"]
        observed = capture.get("stdin_owner")
        if (type(owner) is not dict or set(owner) != {"pid", "parent_pid", "thread_id", "created_ns"}
                or any(type(owner[k]) is not int or owner[k] < 0 for k in owner)
                or owner["pid"] == 0 or owner["thread_id"] == 0
                or type(record["invocation"]) is not str or len(record["invocation"]) != 32
                or any(c not in "0123456789abcdef" for c in record["invocation"])
                or type(observed) is not dict or set(observed) != {"compiler_pid", "parent_pid", "invocation"}
                or type(observed["compiler_pid"]) is not int or observed["compiler_pid"] <= 0
                or type(observed["parent_pid"]) is not int
                or observed["parent_pid"] != owner["pid"] or observed["invocation"] != record["invocation"]):
            _reject("original compiler stdin owner differs from the actual capture")
        binding = {k: v for k, v in record.items() if k not in {"request", "stdin"}}
        raw, _ = _read_original(store, record["stdin"], STDIN_KIND,
            {"schema": SCHEMA, "invocation": record["invocation"],
             "request": record["request"], "binding": binding})
        if (not 0 < len(raw) <= MAX_INPUT_BYTES or type(record["stdin_bytes"]) is not int
                or record["stdin_bytes"] != len(raw)
                or record["stdin_sha256"] != sha256(raw).hexdigest()
                or type(capture.get("stdin_bytes")) is not int or capture["stdin_bytes"] != len(raw)
                or type(capture.get("stdin_written_bytes")) is not int or capture["stdin_written_bytes"] != len(raw)
                or capture.get("stdin_sha256") != record["stdin_sha256"]
                or receipt.get("compiler_wire_sha256") != record["stdin_sha256"]):
            _reject("original compiler stdin differs from the actual written stream")
        request_raw, _ = _read_original(store, record["request"], REQUEST_KIND,
            {**binding, "retained_before_launch": False})
        actual_request = decode_data(request_raw)
        if (record["request_id"] != "r-" + sha256(request_raw).hexdigest()
                or type(actual_request) is not dict or actual_request.get("tool") != record["tool"]
                or record["tool"] not in {"hia_emit", "hia_verify"}
                or type(actual_request.get("arguments")) is not dict
                or record["tool"] == "hia_verify" and
                    "encoding_check" not in actual_request["arguments"].get("claims", [])
                or request is not None and request_raw != wire(request)
                or request_fields is not None and (record["tool"] != "hia_emit" or
                    any(k not in actual_request["arguments"] or
                        not _same_json(actual_request["arguments"][k], v) for k, v in request_fields.items()))):
            _reject("original compiler stdin belongs to a different Agent request")
        for directory in directories:
            directory.check()
        if deadline is not None:
            _remaining(deadline)
        return record
    finally:
        for directory in reversed(directories):
            directory.close()
