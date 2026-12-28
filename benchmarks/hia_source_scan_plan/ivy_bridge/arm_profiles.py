"""Probe the frozen scan's existing ARM64 production entrypoints without running code."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def main(root, source):
    version = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"]).decode().strip()
    if version != "f94386a753e5812a18f73afab68d749010ac271d":
        raise ValueError("unexpected checkout")
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object, MacOSArm64ScalarRejected
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object, AndroidArm64ScalarRejected
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct, HIAProgramAArch64DirectRejected

    raw = source.read_bytes()
    program = assemble_program(raw.decode(), source_name="scan.hepta")
    probes = {}
    for name, emit, rejection in (
        ("macos", emit_macos_arm64_scalar_object, MacOSArm64ScalarRejected),
        ("android", emit_android_arm64_scalar_object, AndroidArm64ScalarRejected),
        ("linux", emit_program_aarch64_direct, HIAProgramAArch64DirectRejected),
    ):
        result = probes[name] = {}
        for mode, exports in (("bare", ()), ("borrowed", (("count_lf", 1048576), ("count_starts", 1048576)))):
            try:
                emit(program, foreign_buffer_exports=exports)
            except rejection as error:
                result[mode] = str(error)
            else:
                raise ValueError(f"unexpectedly emitted an object for {name} {mode}")
    print(json.dumps(dict(commit=version, source_sha256=sha256(raw).hexdigest(), core_sha256=program.sha256,
                          refusals=probes, target_execution=False), indent=2, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
