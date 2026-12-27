"""Experimental hosted iOS 16 ARM64 scalar object generation.

The caller receives object bytes only. No SDK, simulator, linker, signature,
installation, device execution or proof service participates in this API.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from .hia_arm64_object_format import Arm64ObjectUnsupported, _macho
from .hia_arm64_scalar import (
    MAX_OBJECT_BYTES, MacOSArm64ScalarRejected, _checked_scalar,
    _lower_checked_scalar_a64, _source_snapshot,
)
from .hia_machine_aarch64_macho import write_macho_object

TARGET = "arm64-apple-ios16"
PROFILE = "hepta.hia.program.ios-arm64-scalar-object-hosted.v1"


class IOSArm64ScalarRejected(ValueError):
    """Input or emitted bytes were outside the finite iOS device profile."""


@dataclass(frozen=True)
class IOSArm64ScalarObject:
    object_bytes: bytes
    text_bytes: bytes
    core_sha256: str
    input_sha256: str
    source_snapshot_sha256: str
    exports: tuple[str, ...]
    frame_bytes: int
    profile: str = PROFILE
    target: str = TARGET

    @property
    def sha256(self):
        return sha256(self.object_bytes).hexdigest()


def emit_ios_arm64_scalar_object(program, *, target=TARGET):
    """Recheck an explicit primitive v8 VerifiedProgram and return MH_OBJECT."""
    if type(target) is not str or target != TARGET:
        raise IOSArm64ScalarRejected("only the ARM64 iOS 16 device target is supported")
    try:
        before = _source_snapshot()
        checked, function, block = _checked_scalar(program)
        text, frame = _lower_checked_scalar_a64(function, block)
        symbol = function["name"]
        obj = write_macho_object(text, [
            {"name": symbol, "offset": 0, "size": len(text), "global": True}
        ], [], platform="ios")
        if type(obj) is not bytes or not 0 < len(obj) <= MAX_OBJECT_BYTES:
            raise IOSArm64ScalarRejected("bounded immutable iOS object bytes required")
        # Re-read the exact device build command, complete section, symbol and
        # zero relocation inventory independently of the writer's constants.
        supplied, _ = _macho(obj, symbol, ios_device=True)
        if supplied != text:
            raise IOSArm64ScalarRejected("iOS object text differs from the A64 lowering")
        if _source_snapshot() != before:
            raise IOSArm64ScalarRejected("hosted source snapshot changed during emission")
    except (MacOSArm64ScalarRejected, Arm64ObjectUnsupported) as error:
        raise IOSArm64ScalarRejected(str(error).removeprefix("E_HIA_MACOS_ARM64_SCALAR: ")) from error
    return IOSArm64ScalarObject(obj, text, checked.sha256, checked.input_sha256,
                               before, (symbol,), frame)
