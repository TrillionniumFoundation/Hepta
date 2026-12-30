"""Standalone, hosted Core v8 to iOS 16 device ARM64 MH_OBJECT.

A successful build publishes an object. Independent supplied-object validation,
SDK linking, signing, installation and device execution are separate steps.
"""
from dataclasses import dataclass

from .hia_arm64_object_format import bind_standalone_arm64_scalar_object
from .hia_arm64_scalar import (
    MacOSArm64ScalarRejected, _AppleArm64ScalarObject, _checked_scalar,
    _lower_checked_scalar_a64, _publish_apple_scalar, _require_hosted_selection,
    _source_snapshot, macos_arm64_scalar_object_profile,
)
from .hia_machine_aarch64_macho import CPU_TYPE_ARM64, write_macho_object
from .hia_program import verify_program

TARGET = "arm64-apple-ios16.0"
PROFILE = "hepta.hia.program.ios-arm64-scalar-object-hosted.v1"


class IOSArm64ScalarRejected(ValueError):
    """The request is outside the iOS device scalar object profile."""


def _reject(message):
    raise IOSArm64ScalarRejected("E_HIA_IOS_ARM64_SCALAR: " + message)


def _shared(function, *args):
    try:
        return function(*args)
    except MacOSArm64ScalarRejected as error:
        _reject(str(error).removeprefix("E_HIA_MACOS_ARM64_SCALAR: "))


def _check_target(target):
    if type(target) is not str or target != TARGET:
        _reject("only the iOS 16 arm64 device target is supported")


def ios_arm64_scalar_object_profile():
    """Same finite integer domain as the macOS route, distinct platform and ABI."""
    return {
        **macos_arm64_scalar_object_profile(),
        "profile": PROFILE, "target": TARGET, "machine": CPU_TYPE_ARM64,
        "platform": "ios", "minimum_os": "16.0", "simulator": False,
        "relocations": 0, "arm64e": False, "app_delivery_qualified": False,
    }


@dataclass(frozen=True)
class IOSArm64ScalarObject(_AppleArm64ScalarObject):
    profile: str = PROFILE
    target: str = TARGET


def emit_ios_arm64_scalar_object(program, *, target=TARGET, machine_plan=None,
                                 foreign_buffer_exports=()):
    """Recheck the explicit primitive Core and emit directly for the selected device."""
    _check_target(target)
    if machine_plan is not None or foreign_buffer_exports != ():
        _reject("machine plans and foreign-buffer public exports are unsupported")
    before = _shared(_source_snapshot)
    checked, function, block = _shared(_checked_scalar, program)
    text, frame = _shared(_lower_checked_scalar_a64, function, block)
    symbol = function["name"]
    obj = write_macho_object(text, [
        {"name": symbol, "offset": 0, "size": len(text), "global": True}
    ], [], platform="ios")
    # The independent reader also checks platform, minimum OS, full symbol
    # extent, exact padding, zero imports and zero relocations.
    bound = bind_standalone_arm64_scalar_object(obj, symbol, target)
    if bound.text != text:
        _reject("Mach-O section differs from the lowered function")
    if _shared(_source_snapshot) != before:
        _reject("hosted source snapshot changed during emission")
    return IOSArm64ScalarObject(obj, text, checked.sha256, checked.input_sha256,
                                before, (symbol,), frame)


def build_ios_arm64_scalar_object(document, output, *, target=TARGET):
    """Build at a new output path. No linking, signing or execution occurs."""
    _check_target(target)
    _shared(_require_hosted_selection)
    image = emit_ios_arm64_scalar_object(verify_program(document), target=target)
    return {
        "schema": "hepta.hia.ios-arm64-scalar-object-build.v1",
        "ok": True, "status": "hosted_direct_ios_arm64_scalar_object_published",
        **ios_arm64_scalar_object_profile(),
        **_shared(_publish_apple_scalar, image, output, ".hia-ios-scalar-"),
    }
