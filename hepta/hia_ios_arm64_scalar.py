"""Explicit hosted HIA primitive v8 scalar objects for physical arm64 iOS devices."""
from __future__ import annotations

from dataclasses import dataclass

from .hia_arm64_scalar import (
    MacOSArm64ScalarRejected, _AppleArm64ScalarObject, _emit_apple_scalar,
    _publish_apple_scalar, _require_hosted_selection, macos_arm64_scalar_object_profile,
)
from .hia_program import verify_program

TARGET = "arm64-apple-ios16.0"
PROFILE = "hepta.hia.program.ios-arm64-scalar-object-hosted.v1"


class IOSArm64ScalarRejected(ValueError):
    """Request outside the finite iOS device profile."""


def _reject(message):
    raise IOSArm64ScalarRejected("E_HIA_IOS_ARM64_SCALAR: " + message)


def _shared(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except MacOSArm64ScalarRejected as error:
        message = str(error).removeprefix("E_HIA_MACOS_ARM64_SCALAR: ")
        raise IOSArm64ScalarRejected("E_HIA_IOS_ARM64_SCALAR: " + message) from error


def require_ios_hosted_selection():
    _shared(_require_hosted_selection)


def ios_arm64_scalar_object_profile():
    """Same bounded unsigned leaf ABI and lowering. iOS has separate object metadata."""
    return {
        **macos_arm64_scalar_object_profile(), "target": TARGET, "profile": PROFILE,
        "simulator": False, "app_delivery_qualified": False,
    }


@dataclass(frozen=True)
class IOSArm64ScalarObject(_AppleArm64ScalarObject):
    profile: str = PROFILE
    target: str = TARGET


def emit_ios_arm64_scalar_object(program, *, target=TARGET, machine_plan=None,
                                foreign_buffer_exports=()):
    """Reverify Core and write an iOS MH_OBJECT directly from A64 instructions."""
    if type(target) is not str or target != TARGET:
        _reject("only the iOS 16 arm64 device target is supported")
    return _shared(_emit_apple_scalar, program, machine_plan, foreign_buffer_exports,
                   platform="ios", image_type=IOSArm64ScalarObject)


def build_ios_arm64_scalar_object(document, output, *, target=TARGET):
    """Publish one ordinary, immutable, new-path-only iOS device object."""
    require_ios_hosted_selection()
    image = emit_ios_arm64_scalar_object(verify_program(document), target=target)
    return _shared(_publish_apple_scalar, image, output, platform="ios",
                   profile=ios_arm64_scalar_object_profile())
