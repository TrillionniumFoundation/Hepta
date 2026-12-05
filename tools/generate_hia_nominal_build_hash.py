"""Retain canonical hashing and semantic refusal reports for object builds.

The embedded nominal constructor calls the hash operation after successful
lowering and the existing driver report operation after semantic rejection.
Both use the public owner's original helpers and diagnostic tables.
"""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_agent_inspection import reachable_source
from tools.generate_hia_core_inspect_json import document, source_program as report_source

ENTRY = """def hash_nominal_input(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 128 or length(w) < 9280:
        return 4294967293
    mode = get(w, length(w) - 8)
    if mode == DRIVER_REPORT_MODE:
        return driver_report(s, o, w, get(w, length(w) - 16))
    if mode != NOMINAL_HASH:
        return 4294967293
    return hash_canonical_input(s, o, w)
"""


def source_program():
    return reachable_source(report_source(nominal=True, entry=ENTRY),
                            entry="hash_nominal_input")


def main():
    root = Path(__file__).resolve().parents[1]
    # Preserve the private presentation role header consumed by the native
    # linker. Only the two actual call modes are reachable in this projection;
    # its distinct source path and full admitted source hash remain explicit.
    (root / "examples/hia_bootstrap/core_nominal_build_hash.hepta").write_text(
        render_assembly(document(source_program(), "core_nominal_report_json")))


if __name__ == "__main__":
    main()
