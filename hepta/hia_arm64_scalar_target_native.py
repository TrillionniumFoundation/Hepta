"""Pinned HIA finite scalar-target decisions over original Core byte strings.

Whole Core admission and origin checks must precede this separate policy. It
does not validate general Core, emit an object, prove refinement, or activate
the existing six-owner composition. Python owns image/buffer custody only.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import re

from .hia_json_decode_native import arena_sizes
from .hia_json_preflight_native import (
    MAX_BYTES, MAX_IMAGE_BYTES, NativeHiaJsonImage, _installed_json_image,
    _source_resource_path,
)
from .hia_native_helpers import _decode, _path, _read

SOURCE = _source_resource_path("examples/hia_bootstrap/arm64_scalar_target.hepta")
SCHEMA = "hepta.hia.arm64-scalar-target-native.v1"
PROFILE = "hepta.hia.arm64-scalar-target-admission.v1"
HOST = "linux-x86_64-lp64"
CORE_MAX_NODES = 262144
CORE_MAX_DEPTH = 64
TARGET_ERRORS = {
    1: "exact primitive v8 and one function are required",
    2: "exactly one ordinary public scalar export is required",
    3: "function is outside the effect-free unsigned register scalar ABI",
    4: "one block is required",
    5: "bounded straight-line block with one scalar return is required",
    6: "operation is outside const and unsigned wrapping arithmetic",
}
RAW_ERRORS = frozenset(range(0xfffffffb, 0x100000000))


def scratch_sizes(size):
    arena, parser = arena_sizes(size, CORE_MAX_NODES, CORE_MAX_DEPTH)
    return max(128, parser), arena


class NativeArm64ScalarTarget(NativeHiaJsonImage):
    """One actual canonical Core input per independent target-policy entry."""

    def status(self, wire):
        if type(wire) is not bytes:
            raise TypeError("exact Core bytes are required for scalar target admission")
        if len(wire) > MAX_BYTES:
            return 0xfffffffe
        parser_size, arena_size = scratch_sizes(len(wire))
        source = ctypes.create_string_buffer(wire, max(1, len(wire)))
        parser = ctypes.create_string_buffer(parser_size)
        arena = ctypes.create_string_buffer(arena_size)
        result = self._entry(source, len(wire), parser, parser_size, arena, arena_size)
        if source.raw[:len(wire)] != wire:
            raise RuntimeError("native scalar target admission changed its source bytes")
        if result not in {0, *TARGET_ERRORS, *RAW_ERRORS}:
            raise RuntimeError("invalid native scalar target admission status")
        return result

    def admit(self, wire):
        result = self.status(wire)
        if result in TARGET_ERRORS:
            from .hia_arm64_scalar import _reject
            _reject(TARGET_ERRORS[result])
        if result == 0xfffffffe:
            raise OverflowError("HIA scalar target exceeds Core byte/node/depth limits")
        if result == 0xfffffffd:
            raise RuntimeError("native scalar target rejected its scratch profile")
        if result == 0xfffffffc:
            raise ValueError("HIA scalar target: duplicate decoded object key")
        if result == 0xffffffff:
            raise ValueError("HIA scalar target: invalid JSON syntax or Unicode")
        if result == 0xfffffffb:
            raise ValueError("HIA scalar target: malformed primitive representation")


def installed_arm64_scalar_target(manifest_path):
    return _installed_json_image(manifest_path, SOURCE, SCHEMA, NativeArm64ScalarTarget)


class Arm64ScalarTargetSelection:
    """Mapping and pin checks are custody, not a completed target-policy entry."""

    def __init__(self, manifest_path, expected_sha256):
        if (type(expected_sha256) is not str
                or re.fullmatch("[0-9a-f]{64}", expected_sha256) is None):
            raise ValueError("an exact scalar target manifest SHA256 is required")
        manifest = _read(_path(manifest_path), 16384)
        if sha256(manifest.raw).hexdigest() != expected_sha256:
            raise ValueError("native scalar target manifest identity mismatch")
        value = _decode(manifest.raw)
        if (type(value) is not dict or set(value) != {
                "schema", "source_sha256", "image_path", "image_sha256", "compiler_sha256"}
                or value["schema"] != SCHEMA
                or type(value["image_path"]) is not str or not value["image_path"]
                or any(type(value[name]) is not str
                       or re.fullmatch("[0-9a-f]{64}", value[name]) is None
                       for name in ("source_sha256", "image_sha256", "compiler_sha256"))):
            raise ValueError("invalid native scalar target manifest")
        source = _read(SOURCE, 1 << 20)
        image = _read(_path(value["image_path"], manifest.path.parent), MAX_IMAGE_BYTES)
        if sha256(source.raw).hexdigest() != value["source_sha256"]:
            raise ValueError("native scalar target source identity mismatch")
        if sha256(image.raw).hexdigest() != value["image_sha256"]:
            raise ValueError("native scalar target image identity mismatch")
        self._snapshots = ((manifest, 16384), (source, 1 << 20), (image, MAX_IMAGE_BYTES))
        self.identity = tuple(sorted({
            "schema": SCHEMA, "host": HOST,
            "manifest_path": str(manifest.path), "manifest_sha256": expected_sha256,
            "source_sha256": value["source_sha256"], "image_path": str(image.path),
            "image_sha256": value["image_sha256"], "compiler_sha256": value["compiler_sha256"],
        }.items()))
        self.target = installed_arm64_scalar_target(str(manifest.path))
        if (type(self.target) is not NativeArm64ScalarTarget
                or self.target.image_sha256 != value["image_sha256"]
                or self.target.admitted_source_sha256 != value["source_sha256"]):
            raise ValueError("native scalar target loaded identity mismatch")
        self.check()

    def check(self):
        for before, maximum in self._snapshots:
            if _read(before.path, maximum) != before:
                raise ValueError("native scalar target selected file changed")
