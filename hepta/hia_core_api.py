"""Standalone Core API with explicit direct or pinned selfhost compilation."""
from .hia_program import verify_program
verify_core = verify_program

BUILD_BACKENDS = (
    "native", "selfhost", "aarch64-direct",
    "macos-arm64-scalar-object-hosted", "android-arm64-scalar-object-hosted",
)
BUILD_TARGETS = (
    "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu",
    "arm64-apple-macos13", "aarch64-linux-android",
)
BUILD_TARGET_HELP = (
    "ARM object targets require an explicit ARM backend and the hosted CLI without native helpers"
)
_BUILD_TARGET_BY_BACKEND = {
    "native": BUILD_TARGETS[0],
    "selfhost": BUILD_TARGETS[0],
    "aarch64-direct": BUILD_TARGETS[1],
    "macos-arm64-scalar-object-hosted": BUILD_TARGETS[2],
    "android-arm64-scalar-object-hosted": BUILD_TARGETS[3],
}


def execute_core(program, function, arguments, **limits):
    from .hia_program_runtime import execute_program
    return execute_program(verify_core(program), function, arguments, **limits)


def _validate_build_selection(*, backend="native", kind="object", linker=None,
                              manifest=None, manifest_sha256=None, **options):
    """Reject unsupported selection before Core admission or input/output effects.

    An omitted API target keeps that explicit backend's default. A supplied
    target never selects another backend. CLI callers supply their parsed
    target, including the CLI's unchanged x86-64 default.
    """
    if type(backend) is not str or backend not in _BUILD_TARGET_BY_BACKEND:
        raise ValueError("explicit native, selfhost, aarch64-direct, "
                         "macos-arm64-scalar-object-hosted or android-arm64-scalar-object-hosted backend required")
    target = options.get("target", _BUILD_TARGET_BY_BACKEND[backend])
    if backend == "selfhost":
        if manifest is None or manifest_sha256 is None:
            raise ValueError("selfhost requires manifest and manifest_sha256")
        if linker is not None:
            raise ValueError("selfhost does not accept an external linker")
        if (type(target) is not str or target != _BUILD_TARGET_BY_BACKEND[backend]
                or kind != "object" or options.get("machine_plan") is not None
                or options.get("foreign_buffer_exports", ())):
            from .hia_program_selfhost import SelfhostBuildRejected
            raise SelfhostBuildRejected("E_HIA_SELFHOST_PROFILE",
                                        "selfhost supports canonical scalar ELF objects only")
        return target
    if manifest is not None or manifest_sha256 is not None:
        raise ValueError("compiler manifest options require the selfhost backend")
    if type(target) is not str or target != _BUILD_TARGET_BY_BACKEND[backend]:
        raise ValueError("the selected backend requires target "
                         + _BUILD_TARGET_BY_BACKEND[backend])
    if backend == "aarch64-direct":
        if kind != "object" or linker is not None:
            raise ValueError("aarch64-direct accepts object emission without a linker")
        unsupported = set(options) - {"target", "foreign_buffer_exports"}
        if unsupported:
            raise ValueError("aarch64-direct does not accept build options: "
                             + ", ".join(sorted(unsupported)))
        from .hia_program_aarch64_direct import _reject_native_helper_selections
        _reject_native_helper_selections()
    elif backend in {"macos-arm64-scalar-object-hosted", "android-arm64-scalar-object-hosted"}:
        if kind != "object" or linker is not None:
            raise ValueError("hosted arm64 scalar routes accept object emission without a linker")
        unsupported = set(options) - {"target"}
        if unsupported:
            raise ValueError("hosted ARM scalar targets do not accept build options: "
                             + ", ".join(sorted(unsupported)))
        if backend == "macos-arm64-scalar-object-hosted":
            from .hia_arm64_scalar import _require_hosted_selection
            _require_hosted_selection()
        else:
            from .hia_android_arm64_scalar import _require_hosted_selection, _shared
            _shared(_require_hosted_selection)
    return target


def build_core(program, output, *, backend="native", kind="object", linker=None,
               manifest=None, manifest_sha256=None, **options):
    """Build using the explicitly selected backend, without target-based fallback.

    Native x86-64 retains its direct backend and defaults shared linkage to ld.
    Selfhost requires a pinned compiler and keeps its bounded x86-64 ELF object
    profile. The wider Linux AArch64 producer and both finite scalar platform
    producers remain separate, explicitly selected hosted object backends.
    """
    _validate_build_selection(backend=backend, kind=kind, linker=linker,
                              manifest=manifest, manifest_sha256=manifest_sha256,
                              **options)
    if backend == "selfhost":
        from .hia_program_selfhost import build_program_selfhost
        return build_program_selfhost(program, output, manifest=manifest,
                                      manifest_sha256=manifest_sha256,
                                      kind=kind, **options)
    if backend == "aarch64-direct":
        from .hia_program_aarch64_direct import build_program_aarch64_direct
        return build_program_aarch64_direct(program, output, kind=kind, **options)
    if backend == "macos-arm64-scalar-object-hosted":
        from .hia_arm64_scalar import build_macos_arm64_scalar_object
        return build_macos_arm64_scalar_object(program, output, **options)
    if backend == "android-arm64-scalar-object-hosted":
        from .hia_android_arm64_scalar import build_android_arm64_scalar_object
        return build_android_arm64_scalar_object(program, output, **options)
    from .hia_program_native import build_program_machine
    return build_program_machine(verify_core(program), output, kind=kind,
                                 linker="ld" if linker is None else linker,
                                 **options)
