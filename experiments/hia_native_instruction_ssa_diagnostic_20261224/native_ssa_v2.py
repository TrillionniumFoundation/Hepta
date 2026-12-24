"""Explicit development image only. No ordinary or installed selector change."""
import ctypes
import struct
from hashlib import sha256
from pathlib import Path
from hepta.hia_core_admission_native import (
    NativeCoreAdmission, ERROR_CODES, CORE_ERROR_MESSAGES, scratch_sizes, MAX_BYTES,
)
from hepta.hia_core_diagnostic_protocol import decode_diagnostic, TRAILER_BYTES
from hepta.hia_json_preflight_native import _installed_json_image

SCHEMA = "hepta.hia.core-admission-ssa-development.v2"
SOURCE_SHA256 = "c08d5d5321eb8054b394912d6474bd9d391ca0aa33b13b8ae1cd195f7c0d1441"
IMAGE_SHA256 = "acf0cd91a549f33baba7b3544644b4f07ad957592235b30b9f5de730c46868e7"


def decode_v2(state, arena, source_bytes, status):
    """Validate the distinct v2 marker, preserve original v1 bounds decoder."""
    base = len(state) - TRAILER_BYTES
    if base < 0:
        raise RuntimeError("invalid native v2 diagnostic trailer")
    version = struct.unpack_from("<Q", state, base + 8)[0]
    reason = struct.unpack_from("<Q", state, base + 152)[0]
    if version != 2 or reason not in (0, 1):
        raise RuntimeError("invalid native v2 diagnostic version/reason")
    # The original decoder still owns every other structural and bounds field.
    # Restore native witness bytes even if decoding refuses.
    struct.pack_into("<Q", state, base + 8, 1)
    struct.pack_into("<Q", state, base + 152, 0)
    try:
        location, related = decode_diagnostic(state, arena, source_bytes, status)
    finally:
        struct.pack_into("<Q", state, base + 8, version)
        struct.pack_into("<Q", state, base + 152, reason)
    if reason:
        keys = {"kind", "path", "function", "block", "operation",
                "function_index", "block_index", "value"}
        if (status != 0xfffffff5 or type(location) is not dict
                or set(location) != keys or location["kind"] != "instruction"
                or location["value"] not in related or not related):
            raise RuntimeError("invalid native v2 undefined-value reason context")
        path = "/functions/{function_index}/blocks/{block_index}/ops/{operation}".format(**location)
        if location["path"] != path:
            raise RuntimeError("invalid native v2 undefined-value path")
    return location, related, reason


class NativeCoreAdmissionSSA2(NativeCoreAdmission):
    def _result_v2(self, wire):
        if type(wire) is not bytes:
            raise TypeError("exact JSON bytes required")
        if len(wire) > MAX_BYTES:
            return 0xfffffffe, None, (), 0
        state_size, arena_size = scratch_sizes(len(wire))
        source = ctypes.create_string_buffer(wire, max(1, len(wire)))
        state = ctypes.create_string_buffer(state_size)
        arena = ctypes.create_string_buffer(arena_size)
        result = self._entry(source, len(wire), state, state_size, arena, arena_size)
        if result not in {0, 0xfffffffd, *ERROR_CODES}:
            raise RuntimeError("invalid native v2 whole Core admission result")
        if result == 0xfffffffd:
            return result, None, (), 0
        location, related, reason = decode_v2(state, arena, len(wire), result)
        return result, location, related, reason

    def _result(self, wire):
        return self._result_v2(wire)[:3]

    def admit(self, wire):
        from hepta.hia_program import HIAProgramRejected
        result, location, related, reason = self._result_v2(wire)
        if result == 0xfffffffd:
            raise RuntimeError("native v2 whole Core scratch/ABI refusal")
        if not result:
            return
        if reason == 1:
            fn, block, missing = (location[k] for k in ("function", "block", "value"))
            rendered = HIAProgramRejected(
                f"{fn}/{block}: undefined/nonlocal value {missing}", ERROR_CODES[result],
                location={"function":fn, "block":block, "operation":location["operation"],
                          "kind":"instruction"}, related_values=related)
            rendered.native_location = dict(location)
            rendered.native_related_values = related
            rendered.native_diagnostic_reason = reason
            raise rendered
        raise HIAProgramRejected(CORE_ERROR_MESSAGES.get(result, "native primitive Core admission rejected"),
                                 ERROR_CODES[result], location=location, related_values=related)


def selected_development_image(manifest, source, expected_manifest_sha256):
    """Explicit exact caller pins; no fallback or ordinary selector registration."""
    manifest, source = Path(manifest), Path(source)
    if sha256(manifest.read_bytes()).hexdigest() != expected_manifest_sha256:
        raise ValueError("exact development manifest identity mismatch")
    if sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("exact development source identity mismatch")
    image = _installed_json_image(str(manifest), source, SCHEMA, NativeCoreAdmissionSSA2)
    if image.image_sha256 != IMAGE_SHA256 or image.admitted_source_sha256 != SOURCE_SHA256:
        raise ValueError("exact development image identity mismatch")
    return image
