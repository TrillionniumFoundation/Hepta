"""Standalone Core API with explicit direct or pinned selfhost compilation."""
from .hia_program import verify_program
verify_core = verify_program

BUILD_TARGETS = (
    "x86_64-unknown-linux-gnu",
    "arm64-apple-macos13",
    "aarch64-linux-android",
)
BUILD_TARGET_HELP = "ARM object targets require the hosted CLI without native helpers"


def execute_core(program, function, arguments, **limits):
    from .hia_program_runtime import execute_program
    return execute_program(verify_core(program), function, arguments, **limits)


def build_core(program, output, *, backend="native", kind="object", linker=None,
               target=BUILD_TARGETS[0], manifest=None, manifest_sha256=None, **options):
    """Build Core using the caller's selected backend, without any fallback.

    ``native`` selects an exact target; x86 retains the direct backend and
    defaults shared linkage to ``ld``. The two finite hosted ARM targets accept
    only object output, without linker/options or selected native helpers.
    ``selfhost`` requires both an explicit compiler manifest and its SHA-256
    pin. That backend admits only its bounded primitive v8 x86-64 ELF object
    profile; it performs public verification within its own compilation budget.
    No external linker is accepted or invoked by the selfhost route.
    """
    if backend == "selfhost":
        if manifest is None or manifest_sha256 is None:
            raise ValueError("selfhost requires manifest and manifest_sha256")
        if linker is not None:
            raise ValueError("selfhost does not accept an external linker")
        from .hia_program_selfhost import build_program_selfhost
        return build_program_selfhost(program, output, manifest=manifest,
                                      manifest_sha256=manifest_sha256,
                                      kind=kind, target=target, **options)
    if backend != "native":
        raise ValueError("explicit native or selfhost backend required")
    if manifest is not None or manifest_sha256 is not None:
        raise ValueError("compiler manifest options require the selfhost backend")

    if type(target) is not str or target not in BUILD_TARGETS:
        raise ValueError("an explicit supported native build target is required")
    if target != BUILD_TARGETS[0]:
        if kind != "object":
            raise ValueError("hosted ARM scalar targets require object output")
        if linker is not None:
            raise ValueError("hosted ARM scalar targets do not accept an external linker")
        if options:
            raise ValueError("hosted ARM scalar targets do not accept build options: "
                             + ", ".join(sorted(options)))
        if target == "arm64-apple-macos13":
            from .hia_arm64_scalar import build_macos_arm64_scalar_object
            return build_macos_arm64_scalar_object(program, output, target=target)
        from .hia_android_arm64_scalar import build_android_arm64_scalar_object
        return build_android_arm64_scalar_object(program, output, target=target)

    from .hia_program_native import build_program_machine
    return build_program_machine(verify_core(program), output, kind=kind,
                                 linker="ld" if linker is None else linker,
                                 target=target, **options)
