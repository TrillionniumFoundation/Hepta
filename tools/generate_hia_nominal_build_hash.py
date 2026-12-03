"""Hash and diagnose nominal input for the private object build.

The private presentation keeps the hash and driver-refusal operations reached
by the shared nominal adapter, without embedding unrelated report modes.
"""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_agent_inspection import reachable_source
from tools.generate_hia_core_inspect_json import document, source_program as report_source

ENTRY = """def hash_nominal_input(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 128 or length(w) < 9280:
        return 4294967293
    mode = get(w, length(w) - 8)
    if mode == NOMINAL_HASH:
        return hash_canonical_input(s, o, w)
    if mode == DRIVER_REPORT_MODE or mode == CORE_DRIVER_REPORT_MODE:
        return driver_report(s, o, w, get(w, length(w) - 16))
    return 4294967293
"""


def source_program():
    # Driver diagnostics retain the ordinary CLI's exact pretty JSON bytes.
    # Reachability removes the unrelated report and edit-syntax entry paths.
    return reachable_source(report_source(nominal=True, entry=ENTRY),
                            entry="hash_nominal_input")


def main():
    root = Path(__file__).resolve().parents[1]
    # Preserve the private presentation role header consumed by the native
    # linker. Its distinct source path and admitted source hash stay explicit.
    (root / "examples/hia_bootstrap/core_nominal_build_hash.hepta").write_text(
        render_assembly(document(source_program(), "core_nominal_report_json")))


if __name__ == "__main__":
    main()
