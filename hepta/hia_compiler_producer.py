"""Explicit operator-selected compiler producer for the one-request worker.

Selection does not grant arbitrary tool callers executable or path authority.
The existing selfhost builder owns native execution and its original deadline;
this adapter only binds that producer to the Agent's profiles and receipts.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
import json
from pathlib import Path
import time

from .hia_program_selfhost import PROFILE, SCHEMA, TARGET, _Selection, build_program_selfhost

_ACTIVE = ContextVar("hia_operator_compiler_producer", default=None)
IDENTITY_SCHEMA = "hepta.hia.agent.compiler-producer.v1"
SELFHOST_SCALAR_SHARED_DELIVERY = "selfhost-scalar-shared-v1"


def _delivery_selection(delivery_profile, linker, linker_sha256):
    """Keep the two operator-selected delivery protocols distinct."""
    from .hia_selfhost_link import SHARED_SCALAR_LINK_V1
    if delivery_profile is not None and (type(delivery_profile) is not str or
            delivery_profile not in {SELFHOST_SCALAR_SHARED_DELIVERY, SHARED_SCALAR_LINK_V1}):
        raise ValueError("unknown operator-selected selfhost delivery profile")
    if delivery_profile == SHARED_SCALAR_LINK_V1:
        if linker is None or linker_sha256 is None:
            raise ValueError("selfhost shared delivery profile, linker and SHA256 must be selected together with a compiler")
    elif linker is not None or linker_sha256 is not None:
        raise ValueError("selfhost shared delivery profile, linker and SHA256 must be selected together with a compiler")


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def exact_json(actual, expected):
    """Typed JSON identity: booleans cannot stand in for counts or statuses."""
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        return (actual.keys() == expected.keys()
                and all(exact_json(actual[key], value) for key, value in expected.items()))
    if type(expected) is list:
        return (len(actual) == len(expected)
                and all(exact_json(left, right) for left, right in zip(actual, expected)))
    return actual == expected


class SelfhostProducer:
    kind = "selfhost"
    codegen_backend = "hia-selfhost"

    def __init__(self, manifest, manifest_sha256, *, delivery_profile=None,
                 linker=None, linker_sha256=None):
        _delivery_selection(delivery_profile, linker, linker_sha256)
        self.delivery_profile = delivery_profile
        self.manifest = Path(manifest).absolute()
        self.selection = _Selection(self.manifest, manifest_sha256)
        self.linker = None
        if delivery_profile is not None and delivery_profile != SELFHOST_SCALAR_SHARED_DELIVERY:
            from .hia_selfhost_link import PinnedScalarLinker
            self.linker = PinnedScalarLinker(linker, linker_sha256)

    def description(self):
        self.selection.check()
        value = self.selection.value
        description = {"schema": IDENTITY_SCHEMA, "kind": self.kind, "profile": PROFILE,
                "target": TARGET, "manifest_schema": SCHEMA,
                "compiler_manifest_sha256": self.selection.sha256,
                "compiler_executable_sha256": value["executable_sha256"],
                "compiler_source_sha256": dict(value["source_sha256"]),
                "compiler_cold_report_sha256": value["cold_report_sha256"],
                "compiler_provenance": {key: value[key] for key in
                    ("compiler_sha256", "frontend_sha256", "packer_sha256")},
                "qualification": "development" if value["cold_report_sha256"] is None else
                    "operator_pinned_cold_report_identity_not_independent_replay",
                "whole_worker_self_hosted": False}
        if self.linker is not None:
            description["delivery"] = self.linker.description()
        elif self.delivery_profile == SELFHOST_SCALAR_SHARED_DELIVERY:
            description["delivery_profile"] = self.delivery_profile
        return description

    def backend_identity(self, worker_source_sha256):
        return sha256(_wire({"producer": self.description(),
                             "worker_source_sha256": worker_source_sha256})).hexdigest()

    def build(self, program, output, *, kind, machine_plan, timeout_seconds,
              foreign_buffer_exports=()):
        deadline = time.monotonic() + timeout_seconds
        self.selection.check()
        result = build_program_selfhost(program, output, manifest=self.manifest,
            manifest_sha256=self.selection.sha256, kind=kind, machine_plan=machine_plan,
            foreign_buffer_exports=foreign_buffer_exports, timeout_seconds=deadline - time.monotonic())
        self.selection.check()
        if time.monotonic() >= deadline:
            from .hia_program_selfhost import SelfhostBuildRejected
            raise SelfhostBuildRejected("E_HIA_SELFHOST_TIMEOUT", "producer exhausted its original compilation budget")
        return result

    def check_receipt(self, receipt, program, data):
        """Check the retained producer observation against the exact subject."""
        from .hia_agent_store import reject
        selected = self.description()
        exports = sorted(program.scalar_entrypoints)
        value = program.as_dict()
        value["exports"] = exports
        compiler_wire = _wire(value)
        expected = {"schema": "hepta.hia.program.selfhost-native.v1", "ok": True,
                    "status": "native_emitted_not_executed", "profile": PROFILE,
                    "target": TARGET, "kind": "object",
                    "input_sha256": program.input_sha256, "core_sha256": program.sha256,
                    "compiler_wire_sha256": sha256(compiler_wire).hexdigest(),
                    "artifact_sha256": sha256(data).hexdigest(), "artifact_bytes": len(data),
                    "object_sha256": sha256(data).hexdigest(), "exports": exports}
        expected.update({key: selected[key] for key in (
            "compiler_manifest_sha256", "compiler_executable_sha256",
            "compiler_source_sha256", "compiler_cold_report_sha256", "compiler_provenance")})
        if (type(receipt) is not dict
                or any(not exact_json(receipt.get(key), expected_value) for key, expected_value in expected.items())):
            reject("E_HIA_RECEIPT_BINDING", "selfhost producer receipt differs from its exact inputs")
        capture = receipt.get("capture")
        completed = {"returncode": 0, "execution": "sealed-memfd-exec", "leader_reaped": True,
            "stdout_complete": True, "stderr_complete": True, "stderr_bytes": 0,
            "stdin_sha256": sha256(compiler_wire).hexdigest(), "stdin_written_bytes": len(compiler_wire),
            "stdout_sha256": sha256(data).hexdigest(), "stdout_bytes": len(data)}
        if (type(capture) is not dict
                or any(not exact_json(capture.get(key), value) for key, value in completed.items())):
            reject("E_HIA_RECEIPT_BINDING", "selfhost receipt lacks its completed native compilation")
        claims = receipt.get("claims")
        required_claims = {"native_representation_and_codegen": True,
            "python_emitter_used": False, "external_linker_used": False,
            "fallback_used": False, "compiler_executed": True,
            "generated_program_executed": False, "hosted_cli_and_publication": True,
            "operator_pin_is_correctness_proof": False,
            "whole_native_delivery_qualified": False, "production_activated": False}
        if not exact_json(claims, required_claims):
            reject("E_HIA_RECEIPT_BINDING", "selfhost receipt scope differs from its producer")


def selected_compiler_producer():
    return _ACTIVE.get()


@contextmanager
def compiler_producer_scope(manifest=None, manifest_sha256=None, *, delivery_profile=None,
                            linker=None, linker_sha256=None):
    """An explicit worker scope; no environment or tool-argument selection."""
    if (manifest is None) != (manifest_sha256 is None):
        raise ValueError("selfhost compiler manifest and SHA256 must be selected together")
    _delivery_selection(delivery_profile, linker, linker_sha256)
    if delivery_profile == SELFHOST_SCALAR_SHARED_DELIVERY and manifest is None:
        raise ValueError("selfhost delivery profile requires both compiler manifest and SHA256")
    if delivery_profile is not None and manifest is None:
        raise ValueError("selfhost shared delivery profile, linker and SHA256 must be selected together with a compiler")
    if _ACTIVE.get() is not None:
        raise ValueError("a compiler producer is already selected in this worker scope")
    producer = None if manifest is None else SelfhostProducer(manifest, manifest_sha256,
        delivery_profile=delivery_profile, linker=linker, linker_sha256=linker_sha256)
    token = _ACTIVE.set(producer)
    try:
        yield producer
    finally:
        _ACTIVE.reset(token)
