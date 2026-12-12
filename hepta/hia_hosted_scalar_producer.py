"""Administrator-selected, hosted ARM64 object producer for the Agent worker.

This adapter retains the existing finite public emitters and their refusal
semantics. It does not execute target code or turn a source snapshot, object
inventory, or producer receipt into an independent machine-code proof.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import time

from .hia_arm64_scalar import (
    PROFILE as MACOS_PROFILE, TARGET as MACOS_TARGET, _checked_scalar,
    _require_hosted_selection, _source_snapshot,
    build_macos_arm64_scalar_object, macos_arm64_scalar_object_profile,
)
from .hia_android_arm64_scalar import (
    PROFILE as ANDROID_PROFILE, TARGET as ANDROID_TARGET,
    build_android_arm64_scalar_object, android_arm64_scalar_object_profile,
)
from .object_symbols import inspect_object_symbols

PROFILES = (MACOS_PROFILE, ANDROID_PROFILE)
PROOF_PROFILE = "hepta.hia.arm64-scalar-supplied-object-semantics.v1"
IDENTITY_SCHEMA = "hepta.hia.agent.hosted-scalar-object-producer.v1"
BUILD_SCHEMA = "hepta.hia.agent.hosted-scalar-object-build.v1"
RECEIPT_SCHEMA = "hepta.hia.agent.build.hosted-scalar-object.v1"
OBJECT_SCHEMA = "hepta.hia.agent.build-object.hosted-scalar.v1"
NATIVE_OWNER_PROFILE = "hepta.hia.program.arm64-scalar-hia-lowering-object.v1"
NATIVE_IDENTITY_SCHEMA = "hepta.hia.agent.native-arm64-object-producer.v1"
NATIVE_BUILD_SCHEMA = "hepta.hia.agent.native-arm64-object-build.v1"
NATIVE_RECEIPT_SCHEMA = "hepta.hia.agent.build.native-arm64-object.v1"
NATIVE_OBJECT_SCHEMA = "hepta.hia.agent.build-object.native-arm64.v1"
_ACTIVE = ContextVar("hia_operator_hosted_scalar_object_producer", default=None)


def _reject(message):
    from .hia_agent_store import reject
    reject("E_HIA_HOSTED_SCALAR_PROFILE", message, phase="codegen")


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


@dataclass(frozen=True)
class HostedScalarObjectProducer:
    profile: str
    proof_profile: str | None = None
    owner_profile: str | None = None
    lowering_manifest: str | None = None
    lowering_manifest_sha256: str | None = None
    container_manifest: str | None = None
    container_manifest_sha256: str | None = None
    _lowering_selection: object = field(default=None, init=False, repr=False, compare=False)
    _container_selection: object = field(default=None, init=False, repr=False, compare=False)

    def __post_init__(self):
        if type(self.profile) is not str or self.profile not in PROFILES:
            raise ValueError("unknown administrator-selected hosted scalar object profile")
        if self.proof_profile is not None and (type(self.proof_profile) is not str or self.proof_profile != PROOF_PROFILE):
            raise ValueError("unknown administrator-selected hosted scalar object proof profile")
        fields = (self.owner_profile, self.lowering_manifest, self.lowering_manifest_sha256,
                  self.container_manifest, self.container_manifest_sha256)
        if any(value is not None for value in fields):
            if (not all(type(value) is str and value for value in fields)
                    or self.owner_profile != NATIVE_OWNER_PROFILE):
                raise ValueError("the native ARM64 owner requires its exact profile and all four manifest fields")
        self.check_selection()
        if self.owner_profile is not None:
            from .hia_arm64_scalar_lowering_native import Arm64ScalarLoweringSelection
            from .hia_arm64_object_container_native import Arm64ObjectContainerSelection
            lowering = Arm64ScalarLoweringSelection(
                self.lowering_manifest, self.lowering_manifest_sha256)
            container = Arm64ObjectContainerSelection(
                self.container_manifest, self.container_manifest_sha256)
            if dict(lowering.identity)["compiler_sha256"] != dict(container.identity)["compiler_sha256"]:
                _reject("the selected ARM64 lowering and container owners require the same compiler SHA256")
            object.__setattr__(self, "_lowering_selection", lowering)
            object.__setattr__(self, "_container_selection", container)
            self.check_selection()

    @property
    def codegen_backend(self):
        return "hia-native-arm64" if self.owner_profile is not None else "hia-direct"

    @property
    def build_schema(self):
        return NATIVE_BUILD_SCHEMA if self.owner_profile is not None else BUILD_SCHEMA

    @property
    def receipt_schema(self):
        return NATIVE_RECEIPT_SCHEMA if self.owner_profile is not None else RECEIPT_SCHEMA

    @property
    def object_schema(self):
        return NATIVE_OBJECT_SCHEMA if self.owner_profile is not None else OBJECT_SCHEMA

    def owner_binding(self):
        if self.owner_profile is None:
            return {}
        if self._lowering_selection is None or self._container_selection is None:
            _reject("the selected ARM64 native owners have not been admitted")
        self._lowering_selection.check()
        self._container_selection.check()
        lowering = dict(self._lowering_selection.identity)
        container = dict(self._container_selection.identity)
        if lowering["compiler_sha256"] != container["compiler_sha256"]:
            _reject("the selected ARM64 lowering and container compiler identities differ")
        return {"hosted_scalar_object_owner_profile": self.owner_profile,
                "lowering_identity": lowering, "container_identity": container,
                "compiler_sha256": lowering["compiler_sha256"]}

    def check_selection(self):
        from .hia_compiler_producer import selected_compiler_producer
        from .hia_native_helpers import native_helpers_identity
        _require_hosted_selection()
        if selected_compiler_producer() is not None or native_helpers_identity():
            _reject("hosted scalar objects cannot replace a selected native helper or selfhost compiler")
        if self._lowering_selection is not None or self._container_selection is not None:
            self.owner_binding()

    def description(self):
        self.check_selection()
        profile = (macos_arm64_scalar_object_profile() if self.profile == MACOS_PROFILE
                   else android_arm64_scalar_object_profile())
        result = {**profile, "schema": IDENTITY_SCHEMA, "kind": "hosted-scalar-object",
                "mcp_producer_available": True, "administrator_selected": True,
                "codegen_backend": "hia-direct", "output_kind": "object",
                "lowering_selection": "canonical", "verification_claims": ["core_admission"],
                "encoding_check_supported": False, "behavior_equivalence_supported": False,
                "lowering_refinement_supported": False, "evaluate_supported": False,
                "adopt_supported": False, "rollback_supported": False,
                "worker_host": "Linux; object target is not executed by this adapter"}
        if self.owner_profile is not None:
            from .hia_arm64_scalar_native_lowering import arm64_scalar_native_lowering_profile
            native = arm64_scalar_native_lowering_profile(result["target"])
            result.update(native)
            result.update(schema=NATIVE_IDENTITY_SCHEMA, kind="native-arm64-object",
                          profile=self.profile, mcp_producer_available=True,
                          administrator_selected=True, codegen_backend=self.codegen_backend,
                          lowering_selection="canonical",
                          source_identity_scope="installed-worker-source-and-two-native-owner-selections.v1",
                          worker_host="Linux x86-64; selected HIA owners run on the host, not the ARM target",
                          **self.owner_binding())
        if self.proof_profile is not None:
            result.update(hosted_scalar_object_proof_profile=self.proof_profile,
                          verification_claims=["core_admission", "lowering_refinement"],
                          lowering_refinement_supported=True,
                          lowering_refinement_subject="exact retained supplied scalar object only",
                          proof_requires_fresh_owned_cli_terminal=True)
        return result

    def backend_identity(self, worker_source_sha256):
        return sha256(_wire({"producer": self.description(),
                             "worker_source_sha256": worker_source_sha256})).hexdigest()

    def admit(self, program):
        self.check_selection()
        return _checked_scalar(program)[0]

    def build(self, program, output, *, kind, machine_plan, timeout_seconds,
              foreign_buffer_exports=()):
        if kind != "object" or machine_plan is not None or foreign_buffer_exports != ():
            _reject("hosted ARM64 accepts only canonical scalar objects without plans or foreign buffers")
        if (type(timeout_seconds) not in (int, float) or
                not math.isfinite(timeout_seconds) or timeout_seconds <= 0):
            _reject("hosted object compilation requires a positive finite remaining budget")
        deadline = time.monotonic() + timeout_seconds
        checked = self.admit(program)
        builder, target = ((build_macos_arm64_scalar_object, MACOS_TARGET)
                           if self.profile == MACOS_PROFILE else
                           (build_android_arm64_scalar_object, ANDROID_TARGET))
        if self.owner_profile is None:
            receipt = builder(checked.as_dict(), output, target=target)
        else:
            from .hia_arm64_scalar_native_lowering import build_arm64_scalar_object_with_native_lowering
            receipt = build_arm64_scalar_object_with_native_lowering(
                checked.as_dict(), output, target=target,
                lowering_manifest=self.lowering_manifest,
                lowering_manifest_sha256=self.lowering_manifest_sha256,
                container_manifest=self.container_manifest,
                container_manifest_sha256=self.container_manifest_sha256)
        self.check_receipt(receipt, checked, Path(output).read_bytes())
        if time.monotonic() >= deadline:
            _reject("hosted object compilation exhausted its original budget")
        return receipt

    def check_receipt(self, receipt, program, data):
        """Bind retained bytes to the selected producer; not an ISA proof."""
        checked = self.admit(program)
        if self.owner_profile is not None:
            return self._check_native_receipt(receipt, checked, data)
        macos = self.profile == MACOS_PROFILE
        target, fmt, machine = ((MACOS_TARGET, "MACHO64", 0x0100000c) if macos else
                                (ANDROID_TARGET, "ELF64", 183))
        # The public receipts and object inspector both expose C names after
        # normalizing Darwin's on-disk underscore prefix.
        exports = sorted(checked.scalar_entrypoints)
        if type(data) is not bytes or not 0 < len(data) <= 65536:
            _reject("retained ARM64 object bytes are outside the finite object budget")
        inventory = inspect_object_symbols(data, fmt, machine)
        expected = {"schema": ("hepta.hia.macos-arm64-scalar-object-build.v1" if macos else
                               "hepta.hia.android-arm64-scalar-object-build.v1"),
            "status": ("hosted_direct_macos_arm64_scalar_object_published" if macos else
                       "hosted_direct_android_arm64_scalar_object_published"),
            "profile": self.profile, "target": target, "format": fmt, "kind": "object",
            "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
            "artifact_sha256": sha256(data).hexdigest(), "artifact_bytes": len(data),
            "source_snapshot_sha256": _source_snapshot(), "exports": exports,
            "publication_receipt": {"sha256": sha256(data).hexdigest(), "bytes": len(data)}}
        if (type(receipt) is not dict or
                any(receipt.get(key) != value for key, value in expected.items()) or
                inventory["defined"] != frozenset(exports) or inventory["undefined"]):
            _reject("hosted scalar receipt differs from its source, target, Core or retained object")
        for key, value in {"ok": True, "source_files_stable": True,
                "llvm_ir_used": False, "external_assembler_used": False,
                "external_linker_used": False, "fallback_used": False, "self_hosted": False,
                "backend_refinement_proved": False, "native_execution_established": False,
                "loaded_python_correspondence_proved": False}.items():
            if receipt.get(key) is not value:
                _reject("hosted scalar receipt claims differ from the finite producer scope")
        if (type(receipt.get("text_sha256")) is not str or
                re.fullmatch("[0-9a-f]{64}", receipt["text_sha256"]) is None or
                type(receipt.get("text_bytes")) is not int or
                not 0 < receipt["text_bytes"] <= len(data) or
                type(receipt.get("frame_bytes")) is not int or
                not 0 <= receipt["frame_bytes"] <= 560 or receipt["frame_bytes"] % 16):
            _reject("hosted scalar receipt has an invalid finite text or frame observation")
        return {"format": fmt, "machine": machine, "defined": exports, "undefined": []}

    def _check_native_receipt(self, receipt, checked, data):
        """Read actual two-owner bytes and identities; never regenerate them."""
        from .hia_arm64_scalar_native_lowering import arm64_scalar_native_lowering_profile
        from .hia_arm64_object_format import bind_arm64_scalar_object
        target = MACOS_TARGET if self.profile == MACOS_PROFILE else ANDROID_TARGET
        profile = arm64_scalar_native_lowering_profile(target)
        owners = self.owner_binding()
        exports = sorted(checked.scalar_entrypoints)
        if type(data) is not bytes or not 0 < len(data) <= profile["max_object_bytes"]:
            _reject("retained native ARM64 object exceeds its selected finite object budget")
        parsed = bind_arm64_scalar_object(data, exports[0], target)
        inventory = inspect_object_symbols(data, profile["format"], profile["machine"])
        expected = {**profile,
            "schema": "hepta.hia.arm64-scalar-native-lowering-object-build.v1",
            "status": "native_lowered_arm64_scalar_object_published",
            "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
            "artifact_sha256": sha256(data).hexdigest(), "artifact_bytes": len(data),
            "text_sha256": sha256(parsed.text).hexdigest(), "text_bytes": len(parsed.text),
            "source_snapshot_sha256": _source_snapshot(), "exports": exports,
            "lowering_identity": owners["lowering_identity"],
            "container_identity": owners["container_identity"],
            "compiler_sha256": owners["compiler_sha256"],
            "native_owners_share_compiler_sha256": True,
            "ok": True, "source_files_stable": True,
            "publication_receipt": {"sha256": sha256(data).hexdigest(), "bytes": len(data)}}
        if (type(receipt) is not dict
                or any(receipt.get(key) != value for key, value in expected.items())
                or any(type(value) is bool and receipt.get(key) is not value
                       for key, value in expected.items())
                or inventory["defined"] != frozenset(exports) or inventory["undefined"]
                or type(receipt.get("frame_bytes")) is not int
                or not 16 <= receipt["frame_bytes"] <= 560 or receipt["frame_bytes"] % 16):
            _reject("native ARM64 receipt differs from its two selected owners, Core or actual object bytes")
        return {"format": profile["format"], "machine": profile["machine"],
                "defined": exports, "undefined": []}


def selected_hosted_scalar_producer():
    return _ACTIVE.get()


@contextmanager
def hosted_scalar_producer_scope(profile=None, *, proof_profile=None, owner_profile=None,
        lowering_manifest=None, lowering_manifest_sha256=None,
        container_manifest=None, container_manifest_sha256=None):
    """A worker option, never a target or executable supplied by a tool caller."""
    if _ACTIVE.get() is not None:
        raise ValueError("a hosted scalar object producer is already selected")
    selected = (owner_profile, lowering_manifest, lowering_manifest_sha256,
                container_manifest, container_manifest_sha256)
    if profile is None and proof_profile is not None:
        raise ValueError("hosted scalar proof selection requires an explicit hosted object producer")
    if profile is None and any(value is not None for value in selected):
        raise ValueError("native ARM64 owner selection requires an explicit ARM object producer")
    producer = None if profile is None else HostedScalarObjectProducer(
        profile, proof_profile, owner_profile, lowering_manifest, lowering_manifest_sha256,
        container_manifest, container_manifest_sha256)
    token = _ACTIVE.set(producer)
    try:
        yield producer
    finally:
        _ACTIVE.reset(token)
