"""Retain every presentation operation used by the nominal Core edit roles.

The private component preserves the full public owner's driver diagnostics,
edit-query syntax checks and canonical-input hash. Only unrelated inspection,
schema and verification reports are absent from its reachable function set.
The historical file name and native role header remain stable.
"""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_agent_inspection import reachable_source
from tools.generate_hia_core_inspect_json import document, source_program as report_source

ENTRY = """def present_nominal_build(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 128 or length(w) < 9280:
        return 4294967293
    mode = get(w, length(w) - 8)
    if mode == DRIVER_REPORT_MODE or mode == CORE_DRIVER_REPORT_MODE:
        return driver_report(s, o, w, get(w, length(w) - 16))
    if mode == EDIT_QUERY_SYNTAX_MODE:
        return edit_query_syntax(s, o, w)
    if mode == NOMINAL_HASH:
        return hash_canonical_input(s, o, w)
    return 4294967293
"""


def source_program():
    return reachable_source(report_source(nominal=True, entry=ENTRY),
                            entry="present_nominal_build")


def main():
    root = Path(__file__).resolve().parents[1]
    # Preserve the private presentation role header consumed by the native
    # linker. All retained function bodies come from the complete public owner;
    # the distinct source path and full admitted source hash remain explicit.
    (root / "examples/hia_bootstrap/core_nominal_build_hash.hepta").write_text(
        render_assembly(document(source_program(), "core_nominal_report_json")))


if __name__ == "__main__":
    main()
