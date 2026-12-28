"""Explicit hosted Android arm64 objects from the reviewed primitive A64 lowering.

This target owns its admission, source identity and publication. It calls the
shared instruction selector directly, never the Linux public producer. Android
reserves x18: A64Code does not allocate it or x19-x28, and its paired frames
preserve x29/x30. The profile has no FP/SIMD, varargs, TLS, machine-plan, Bionic,
JNI, App, selfhosting or device-execution claim.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_program import VerifiedProgram, verify_program
from .hia_program_aarch64_direct import (
    CORE_SCHEMAS, IMPORTS, MAX_ARTIFACT_BYTES, MAX_FRAME_BYTES, MAX_TEXT_BYTES,
    SUPPORTED_OPCODES, WIDTHS, HIAProgramAArch64DirectRejected, _Emitter,
    _declared_source_identity, _reject_native_helper_selections,
)
from .hia_native_aarch64_byte_abi import normalize_exports
from .object_symbols import inspect_object_symbols

TARGET = "aarch64-linux-android"
PROFILE = "hepta.hia.program.android-arm64-direct-object-hosted.v1"


class AndroidArm64DirectRejected(ValueError):
    """The request is outside the explicit Android primitive object contract."""


def _reject(message):
    raise AndroidArm64DirectRejected("E_HIA_ANDROID_ARM64_DIRECT: " + message)


def _shared(function, *args):
    try:
        return function(*args)
    except HIAProgramAArch64DirectRejected as error:
        raise AndroidArm64DirectRejected("E_HIA_ANDROID_ARM64_DIRECT: " + str(error)) from error


def _source_identity():
    files = dict(_shared(_declared_source_identity))
    for name in ("hia_android_arm64_direct.py", "hia_core_api.py", "hia_routes.py"):
        files[name] = sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
    return tuple(sorted(files.items()))


def _identity_digest(identity):
    return sha256(json.dumps(dict(identity), sort_keys=True,
                             separators=(",", ":")).encode()).hexdigest()


def android_arm64_direct_object_profile():
    """Describe supported object production without asserting target execution."""
    return {
        "profile": PROFILE, "target": TARGET, "producer": "hosted-python",
        "isa": "AArch64", "format": "ELF64", "machine": 183,
        "core_schemas": sorted(CORE_SCHEMAS), "composite_schemas": [],
        "scalar_types": sorted(WIDTHS) + ["bool", "unit"],
        "opcodes": sorted(SUPPORTED_OPCODES), "permitted_imports": sorted(IMPORTS),
        "kinds": ["object"], "max_text_bytes": MAX_TEXT_BYTES,
        "max_artifact_bytes": MAX_ARTIFACT_BYTES, "max_frame_bytes": MAX_FRAME_BYTES,
        "machine_plan_supported": False, "foreign_buffer_exports_supported": True,
        "relocations": ["R_AARCH64_CALL26"], "publication": "new-path-only",
        "native_helper_selection": "rejected", "external_linker_kinds": [],
        "abi_scope": "Android LP64 integer AAPCS64; x18 untouched; paired FP/LR frames; synchronous borrowed bytes",
        "fp_simd_varargs_tls_supported": False, "self_hosted_compiler": False,
        "mcp_producer_available": False, "native_execution_qualified": False,
        "backend_refinement_proved": False, "bionic_jni_or_app_delivery_qualified": False,
        "whole_native_delivery_qualified": False,
        "source_identity_scope": "hosted-declared-source-bytes.v1",
    }


@dataclass(frozen=True)
class AndroidArm64DirectObject:
    object_bytes: bytes
    text_bytes: bytes
    core_sha256: str
    input_sha256: str
    source_identity: tuple[tuple[str, str], ...]
    exports: tuple[str, ...]
    function_frames: tuple[tuple[str, int], ...]
    foreign_buffer_exports: tuple[tuple[str, int], ...]
    profile: str = PROFILE
    target: str = TARGET

    @property
    def sha256(self):
        return sha256(self.object_bytes).hexdigest()

    @property
    def implementation_sha256(self):
        return _identity_digest(self.source_identity)


def emit_android_arm64_direct_object(program, *, target=TARGET, machine_plan=None,
                                    foreign_buffer_exports=()):
    """Reverify primitive Core and directly select Android integer A64 bytes."""
    if type(target) is not str or target != TARGET:
        _reject("explicit Android arm64 target required")
    if machine_plan is not None:
        _reject("Linux machine-plan contracts are not Android contracts")
    _shared(_reject_native_helper_selections)
    if not isinstance(program, VerifiedProgram) or program.structured_bytes is not None:
        _reject("an immutable primitive VerifiedProgram is required")
    before = _source_identity()
    checked = verify_program(program)
    if (checked.canonical_bytes != program.canonical_bytes
            or checked.input_sha256 != program.input_sha256):
        _reject("reverified Core identity differs")
    foreign = _shared(normalize_exports, foreign_buffer_exports, checked)
    emitter = _Emitter(checked.as_dict(), checked.scalar_entrypoints, foreign)
    text, obj = _shared(emitter.render)
    if not 0 < len(text) <= MAX_TEXT_BYTES or len(obj) > MAX_ARTIFACT_BYTES:
        _reject("direct object exceeds its retained byte limits")
    exports = tuple(sorted(emitter.exports))
    inventory = inspect_object_symbols(obj, "ELF64", 183)
    if inventory["defined"] != frozenset(exports) or not inventory["undefined"] <= IMPORTS:
        _reject("object symbols differ from the closed Android integer runtime ABI")
    if before != _source_identity():
        _reject("declared verifier/selector source changed during emission")
    return AndroidArm64DirectObject(obj, text, checked.sha256, checked.input_sha256,
        before, exports, tuple(emitter.frames), foreign)


def build_android_arm64_direct_object(document, output, *, target=TARGET,
                                     foreign_buffer_exports=(), machine_plan=None):
    """Publish an exact new Android relocatable object; do not link or execute."""
    if type(target) is not str or target != TARGET or machine_plan is not None:
        _reject("Android object target without a machine plan required")
    _shared(_reject_native_helper_selections)
    image = emit_android_arm64_direct_object(verify_program(document), target=target,
                                             foreign_buffer_exports=foreign_buffer_exports)
    destination = Path(os.path.abspath(output))
    if (destination.exists() or destination.is_symlink() or not destination.parent.is_dir()
            or destination.parent.resolve() != destination.parent):
        _reject("a new output with an ordinary existing parent is required")
    with tempfile.TemporaryDirectory(prefix=".hia-android-direct-", dir=destination.parent) as temporary:
        stage = Path(temporary) / "program.o"
        with stage.open("xb") as stream:
            stream.write(image.object_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        if _source_identity() != image.source_identity:
            _reject("source changed before Android object publication")
        publication = publish_verified(stage, destination, image.object_bytes)
        try:
            if _source_identity() != image.source_identity:
                _reject("source changed during Android object publication")
            verify_published(stage, destination, image.object_bytes)
        except BaseException:
            withdraw_own_link(stage, destination)
            raise
    return {
        "schema": "hepta.hia.android-arm64-direct-object-build.v1",
        "ok": True, "status": "hosted_direct_android_arm64_object_published",
        **android_arm64_direct_object_profile(), "kind": "object", "output": str(destination),
        "artifact_sha256": publication["sha256"], "artifact_bytes": publication["bytes"],
        "machine_text_sha256": sha256(image.text_bytes).hexdigest(),
        "machine_text_bytes": len(image.text_bytes), "core_sha256": image.core_sha256,
        "input_sha256": image.input_sha256, "implementation_sha256": image.implementation_sha256,
        "source_identity": dict(image.source_identity), "exports": list(image.exports),
        "function_frames": dict(image.function_frames),
        "foreign_buffer_exports": [list(row) for row in image.foreign_buffer_exports],
        "binary_inventory": {key: sorted(value) for key, value in
                             inspect_object_symbols(image.object_bytes, "ELF64", 183).items()},
        "direct_machine_code": True, "llvm_ir_used": False, "llvm_codegen_used": False,
        "assembler_used": False, "external_linker_used": False, "fallback_used": False,
        "runtime_assumptions": [
            "Android arm64 LP64 integer calling convention; x18 reserved to the platform",
            "the declared allocator, byte-memory and abort imports obey their C semantics",
            "foreign ranges remain live, sized, exclusive as declared and synchronous",
            "linker, loaded mappings, device execution and cleanup require separate observations",
            "source snapshots assume a trusted fresh hosted Python process",
        ],
    }
