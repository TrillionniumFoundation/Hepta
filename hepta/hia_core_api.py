"""Standalone Core API with explicit direct or pinned selfhost compilation."""
from .hia_program import verify_program
verify_core = verify_program


def execute_core(program, function, arguments, **limits):
    from .hia_program_runtime import execute_program
    return execute_program(verify_core(program), function, arguments, **limits)


def build_core(program, output, *, backend="native", kind="object", linker=None,
               manifest=None, manifest_sha256=None, **options):
    """Build Core using the caller's selected backend, without any fallback.

    ``native`` retains the direct backend and defaults shared linkage to ``ld``.
    ``selfhost`` requires both an explicit compiler manifest and its SHA-256
    pin. That backend admits only its bounded primitive v8 x86-64 ELF object
    profile; it performs public verification within its own compilation budget.
    No external linker is accepted or invoked by the selfhost route.
    aarch64-direct explicitly selects the hosted primitive v1-v8 Linux
    AArch64 object emitter. It does not link, execute or claim self-hosting.
    macos-arm64-scalar-object-hosted and android-arm64-scalar-object-hosted
    retain their separate one-block primitive-v8 unsigned scalar domains.
    The explicit -scalar-xor-object-hosted-v2 selectors add only bit.xor to
    that bounded domain; original v1 selectors keep their original admission.
    """
    if backend == "selfhost":
        if manifest is None or manifest_sha256 is None:
            raise ValueError("selfhost requires manifest and manifest_sha256")
        if linker is not None:
            raise ValueError("selfhost does not accept an external linker")
        from .hia_program_selfhost import build_program_selfhost
        return build_program_selfhost(program, output, manifest=manifest,
                                      manifest_sha256=manifest_sha256,
                                      kind=kind, **options)
    if manifest is not None or manifest_sha256 is not None:
        raise ValueError("compiler manifest options require the selfhost backend")
    if backend == "aarch64-direct":
        if linker is not None:
            raise ValueError("aarch64-direct object emission does not accept a linker")
        from .hia_program_aarch64_direct import build_program_aarch64_direct
        return build_program_aarch64_direct(program, output, kind=kind, **options)
    if backend in {"macos-arm64-scalar-object-hosted", "android-arm64-scalar-object-hosted",
                   "macos-arm64-scalar-xor-object-hosted-v2",
                   "android-arm64-scalar-xor-object-hosted-v2"}:
        if kind != "object" or linker is not None:
            raise ValueError("hosted arm64 scalar routes accept object emission without a linker")
        if backend == "macos-arm64-scalar-object-hosted":
            from .hia_arm64_scalar import build_macos_arm64_scalar_object
            return build_macos_arm64_scalar_object(program, output, **options)
        if backend == "macos-arm64-scalar-xor-object-hosted-v2":
            from .hia_arm64_scalar import build_macos_arm64_scalar_xor_v2_object
            return build_macos_arm64_scalar_xor_v2_object(program, output, **options)
        if backend == "android-arm64-scalar-xor-object-hosted-v2":
            from .hia_android_arm64_scalar import build_android_arm64_scalar_xor_v2_object
            return build_android_arm64_scalar_xor_v2_object(program, output, **options)
        from .hia_android_arm64_scalar import build_android_arm64_scalar_object
        return build_android_arm64_scalar_object(program, output, **options)
    if backend != "native":
        raise ValueError("explicit native, selfhost, aarch64-direct, "
                         "macos-arm64-scalar-object-hosted, android-arm64-scalar-object-hosted, "
                         "macos-arm64-scalar-xor-object-hosted-v2 or "
                         "android-arm64-scalar-xor-object-hosted-v2 backend required")

    from .hia_program_native import build_program_machine
    return build_program_machine(verify_core(program), output, kind=kind,
                                 linker="ld" if linker is None else linker,
                                 **options)
