"""Explicit hosted HIA primitive v8 scalar objects for arm64 iOS devices and simulators."""
from __future__ import annotations

from dataclasses import dataclass

from .hia_arm64_scalar import (
    MacOSArm64ScalarRejected, _AppleArm64ScalarObject, _emit_apple_scalar,
    _publish_apple_scalar, _require_hosted_selection, macos_arm64_scalar_object_profile,
)
from .hia_program import verify_program

TARGET = "arm64-apple-ios16.0"
PROFILE = "hepta.hia.program.ios-arm64-scalar-object-hosted.v1"
SIMULATOR_TARGET = "arm64-apple-ios16.0-simulator"
SIMULATOR_PROFILE = "hepta.hia.program.ios-simulator-arm64-scalar-object-hosted.v1"


class IOSArm64ScalarRejected(ValueError):
    """Request outside the finite iOS device profile."""


class IOSSimulatorArm64ScalarRejected(ValueError):
    """Request outside the finite iOS simulator profile."""


def _reject_simulator(message):
    raise IOSSimulatorArm64ScalarRejected("E_HIA_IOS_SIMULATOR_ARM64_SCALAR: " + message)


def _reject(message):
    raise IOSArm64ScalarRejected("E_HIA_IOS_ARM64_SCALAR: " + message)


def _shared(function, *args, reject=_reject, **kwargs):
    try:
        return function(*args, **kwargs)
    except MacOSArm64ScalarRejected as error:
        message = str(error).removeprefix("E_HIA_MACOS_ARM64_SCALAR: ")
        reject(message)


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


def require_ios_simulator_hosted_selection():
    _shared(_require_hosted_selection, reject=_reject_simulator)


def ios_simulator_arm64_scalar_object_profile():
    """Mach-O object generation for the arm64 simulator SDK only."""
    return {
        **ios_arm64_scalar_object_profile(), "target": SIMULATOR_TARGET,
        "profile": SIMULATOR_PROFILE, "simulator": True,
        "simulator_execution_qualified": False,
    }


@dataclass(frozen=True)
class IOSSimulatorArm64ScalarObject(_AppleArm64ScalarObject):
    profile: str = SIMULATOR_PROFILE
    target: str = SIMULATOR_TARGET


def emit_ios_simulator_arm64_scalar_object(program, *, target=SIMULATOR_TARGET, machine_plan=None,
                                          foreign_buffer_exports=()):
    """Emit a distinct PLATFORM_IOSSIMULATOR object from checked Core."""
    if type(target) is not str or target != SIMULATOR_TARGET:
        _reject_simulator("only the iOS 16 arm64 simulator target is supported")
    return _shared(_emit_apple_scalar, program, machine_plan, foreign_buffer_exports,
                   platform="ios-simulator", image_type=IOSSimulatorArm64ScalarObject,
                   reject=_reject_simulator)


def build_ios_simulator_arm64_scalar_object(document, output, *, target=SIMULATOR_TARGET):
    """Publish one arm64 simulator object to a new output path."""
    require_ios_simulator_hosted_selection()
    image = emit_ios_simulator_arm64_scalar_object(verify_program(document), target=target)
    return _shared(_publish_apple_scalar, image, output, platform="ios-simulator",
                   profile=ios_simulator_arm64_scalar_object_profile(), reject=_reject_simulator)
