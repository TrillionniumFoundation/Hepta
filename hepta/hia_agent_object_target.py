"""Administrator-selected hosted ARM object emission, with no execution authority.

Selection is process-local worker configuration, never an Agent request field.
The ordinary Linux producer remains the default when the selector is absent.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from hashlib import sha256
import json
import struct

MACOS = "macos-arm64-scalar-xor-object-hosted-v2"
ANDROID = "android-arm64-scalar-xor-object-hosted-v2"
TARGET_NAMES = (MACOS, ANDROID)
_selected = ContextVar("hia_hosted_object_target", default=None)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


@dataclass(frozen=True)
class HostedObjectTarget:
    name: str
    target: str
    profile: str
    object_format: str
    receipt_schema: str

    def validate_selection(self):
        from .hia_compiler_producer import selected_compiler_producer
        from .hia_arm64_scalar import _require_hosted_selection
        if selected_compiler_producer() is not None:
            raise ValueError("hosted object targets cannot select a selfhost compiler")
        _require_hosted_selection()

    def description(self):
        if self.name == MACOS:
            from .hia_arm64_scalar import macos_arm64_scalar_xor_v2_object_profile
            return macos_arm64_scalar_xor_v2_object_profile()
        if self.name == ANDROID:
            from .hia_android_arm64_scalar import android_arm64_scalar_xor_v2_object_profile
            return android_arm64_scalar_xor_v2_object_profile()
        raise ValueError("unknown hosted object target")

    def backend_identity(self, worker_sha256):
        # The actual installed worker digest covers Python, routing and assets.
        return sha256(_canonical({
            "schema": "hepta.hia.agent.hosted-object-backend-identity.v1",
            "worker_sha256": worker_sha256,
            "selection": self.name, "producer_profile": self.description(),
        })).hexdigest()

    def build(self, program, output):
        self.validate_selection()
        if self.name == MACOS:
            from .hia_arm64_scalar import build_macos_arm64_scalar_xor_v2_object
            return build_macos_arm64_scalar_xor_v2_object(program, output)
        if self.name == ANDROID:
            from .hia_android_arm64_scalar import build_android_arm64_scalar_xor_v2_object
            return build_android_arm64_scalar_xor_v2_object(program, output)
        raise ValueError("unknown hosted object target")

    def check_receipt(self, receipt, program, object_bytes):
        from .hia_arm64_scalar import _source_snapshot, _checked_scalar_xor_v2
        self.validate_selection()
        _checked_scalar_xor_v2(program)
        if type(receipt) is not dict or type(object_bytes) is not bytes:
            raise ValueError("hosted object receipt or bytes are invalid")
        expected = {
            **self.description(), "schema": self.receipt_schema, "ok": True,
            "core_sha256": program.sha256, "input_sha256": program.input_sha256,
            "artifact_sha256": sha256(object_bytes).hexdigest(),
            "artifact_bytes": len(object_bytes), "source_files_stable": True,
            "source_snapshot_sha256": _source_snapshot(),
            "exports": [program.as_dict()["functions"][0]["name"]],
            "loaded_python_correspondence_proved": False,
        }
        for key, value in expected.items():
            if key not in receipt or _canonical(receipt[key]) != _canonical(value):
                raise ValueError("hosted object receipt differs at " + key)
        if self.name == MACOS:
            valid = (len(object_bytes) >= 32
                     and struct.unpack_from("<I", object_bytes, 0)[0] == 0xfeedfacf
                     and struct.unpack_from("<I", object_bytes, 4)[0] == 0x100000c
                     and struct.unpack_from("<I", object_bytes, 12)[0] == 1)
        else:
            valid = (len(object_bytes) >= 64 and object_bytes[:7] == b"\x7fELF\x02\x01\x01"
                     and struct.unpack_from("<HH", object_bytes, 16) == (1, 183))
        if not valid:
            raise ValueError("hosted object bytes differ from the selected container and ISA")


_TARGETS = {
    MACOS: HostedObjectTarget(MACOS, "arm64-apple-macos13",
        "hepta.hia.program.macos-arm64-scalar-xor-object-hosted.v2", "MACHO64",
        "hepta.hia.macos-arm64-scalar-xor-object-build.v2"),
    ANDROID: HostedObjectTarget(ANDROID, "aarch64-linux-android",
        "hepta.hia.program.android-arm64-scalar-xor-object-hosted.v2", "ELF64",
        "hepta.hia.android-arm64-scalar-xor-object-build.v2"),
}


def selected_hosted_object_target():
    return _selected.get()


@contextmanager
def hosted_object_target_scope(name=None):
    if name is None:
        selected = None
    else:
        if type(name) is not str or name not in _TARGETS:
            raise ValueError("unknown administrator hosted object target")
        selected = _TARGETS[name]
        selected.validate_selection()
    token = _selected.set(selected)
    try:
        yield selected
    finally:
        _selected.reset(token)


def apply_object_profiles(selection, bodies, common):
    """Replace one service's profiles; never add a caller-selectable driver."""
    producer = selection.description()
    bodies["compiler"].update(hosted_object_target=selection.name,
                              producer_profile=selection.profile)
    bodies["target"] = {
        "schema": "hepta.hia.agent.target-profile.v1", "triple": selection.target,
        "isa": "aarch64", "abi": ("Apple AArch64 unsigned register scalars"
            if selection.name == MACOS else "Android AArch64 unsigned register scalars; x18 untouched"),
        "operating_system": "macOS" if selection.name == MACOS else "Android",
        "features": ["baseline-aarch64", "object-emission-only"],
        "target_hardware_observed": False, "context_is_execution_authority": False,
    }
    bodies["backend"] = {
        **common, "schema": "hepta.hia.agent.backend-profile.v1",
        "profile": selection.profile, "target": selection.target,
        "hosted_object_target": selection.name, "producer": "hosted-python",
        "core_schemas": producer["core_schemas"], "opcodes": producer["opcodes"],
        "scalar_types": producer["scalar_types"], "functions": 1, "blocks": 1,
        "max_parameters": producer["max_parameters"], "max_operations": producer["max_operations"],
        "results": 1, "effects": [], "runtime_imports": [], "format": selection.object_format,
        "output_kinds": ["object"], "codegen_kinds": ["canonical"],
        "foreign_buffer_exports": False, "machine_plans": False,
        "object_emission_external_tool": False, "shared_linker": None,
        "self_hosted": False, "hosted_admission_and_publication": True,
        "evaluation_enabled": False, "adoption_enabled": False, "rollback_enabled": False,
        "slot_acquisition_enabled": False, "lease_invocation_enabled": False,
        "native_execution_observed": False, "universal_backend_refinement_proved": False,
        "native_helper_selections": "rejected", "whole_native_delivery_qualified": False,
    }
    bodies["lowering"].update(
        rules="one straight-line unsigned scalar function; fixed AArch64 stack slots and scratch registers",
        hosted_object_target=selection.name, target=selection.target,
        output_kinds=["object"], inspection="unsupported", profitability_passes=[])
    bodies["plan"].update(supported_schemas=[], choices="unsupported by the selected hosted object target")
    bodies["validation"].update(
        canonical_core_to_machine_refinement="unsupported",
        machine_plan_refinement="unsupported by the selected hosted object target",
        encoding_check="rerun the same selected hosted producer and compare complete object bytes; no independent semantic proof")
    bodies["validation"]["independent_native_refinement"] = {
        "available": False, "status": "unsupported",
        "reason": "no independent ARM machine checker or execution admission in this object-only profile",
        "execution_authority_granted": False,
    }
