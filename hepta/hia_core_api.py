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
    pin. The selected backend admits bounded primitive Core v6-v9 and its
    native-lowered nominal inputs for supported x86-64 or AArch64 ELF objects.
    Its profile, verification and original compilation budget remain binding.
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
                                      kind=kind, **options)
    if backend != "native":
        raise ValueError("explicit native or selfhost backend required")
    if manifest is not None or manifest_sha256 is not None:
        raise ValueError("compiler manifest options require the selfhost backend")

    from .hia_program_native import build_program_machine
    return build_program_machine(verify_core(program), output, kind=kind,
                                 linker="ld" if linker is None else linker,
                                 **options)
