"""Author explicit user-source routing by reusing the native assembly parser.

This module selects only a versioned hia-asm. header. The existing syntax owner
still translates assembly; each consumer's existing Core admission then checks
the complete result. No semantic optimizer or Core API adapter is introduced.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
SYNTAX = ROOT / "examples/hia_bootstrap/core_cli/assembly_syntax_diagnostics.hepta"
SOURCE = ROOT / "examples/hia_bootstrap/core_cli/source_input.hepta"
MODULE = "native_explicit_assembly_source_input"
OUTPUT_BYTES = 16 << 20
WORK_BYTES = 131072
CORE_BYTES = 8 << 20

# 0: unchanged Core input; 1: translated assembly, extent at workspace offset 0;
# 2: syntax refusal; 3: bounded-profile refusal; 4: invalid transport ABI.
# Refusals 2/3 carry a bounded JSON driver diagnostic with its extent at offset 0.
ENTRY = '''def source_input(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > 8388608 or length(o) < 16777216 or length(w) < 131072:
        return 4
    at = 0
    skipping = 1
    while at < length(s) and skipping == 1:
        ch = byte(s, at)
        if ch == 32 or ch == 9 or ch == 10 or ch == 13:
            at = at + 1
        else:
            skipping = 0
    if length(s) - at < 8:
        return 0
    if prefix(s, at) != 3345456959416527208:
        return 0
    extent = widen(syntax_f0(s, o, w))
    if extent == 4294967295:
        return refusal(o, w, 2)
    if extent == 4294967294:
        return refusal(o, w, 3)
    if extent == 4294967293 or extent == 0 or extent > length(o):
        return 4
    if extent > 8388608:
        return refusal(o, w, 3)
    put_extent(w, extent)
    return 1

def prefix(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (8 * i))
        i = i + 1
    return value

def put_extent(w:mutbuf, value:u64) -> u64:
    i = 0
    while i < 8:
        store(w, i, (value >> (8 * i)) & 255)
        i = i + 1
    return 0

def widen(value:u32) -> u64:
    return value

def syntax_f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    return 4

'''


def named_document(source: str, module: str) -> dict:
    """Use the ordinary authoring builder without renaming ABI helper names."""
    nodes = ast.parse(source).body
    names = {node.name: node.name for node in nodes}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args],
                              node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({
            "name": node.name, "params": [builder.param(value) for value in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks,
        })
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8", "module": module,
                                   "functions": functions})


def source_program() -> str:
    # Diagnostics belong to this HIA input owner, never the syscall carrier.
    import json
    lines = ["def refusal(o:mutbuf, w:mutbuf, code:u64) -> u32:"]
    for code, message, name in (
        (2, "invalid explicit assembly input", "E_HIA_ASSEMBLY"),
        (3, "explicit assembly exceeds its bounded profile", "E_HIA_ASSEMBLY_LIMIT"),
    ):
        wire = (json.dumps({
            "ok": False, "status": "error", "diagnostics": [{
                "code": name, "message": message, "phase": "assembly_syntax"}],
        }, separators=(",", ":")) + "\n").encode("ascii")
        lines.append("    if code == %d:" % code)
        lines.extend("        store(o, %d, %d)" % (index, byte)
                     for index, byte in enumerate(wire))
        lines.append("        put_extent(w, %d)" % len(wire))
        lines.append("        return %d" % code)
    lines.append("    return 4")
    return ENTRY + "\n".join(lines) + "\n"


def renamed_syntax(document: dict) -> list[dict]:
    functions = deepcopy(document["functions"])
    names = {function["name"]: "syntax_" + function["name"] for function in functions}
    for function in functions:
        function["name"] = names[function["name"]]
        for block in function["blocks"]:
            for operation in block["ops"]:
                if operation["op"] == "call":
                    operation["attrs"]["function"] = names[operation["attrs"]["function"]]
    return functions


def document() -> dict:
    result = named_document(source_program(), MODULE)
    result["functions"] = [function for function in result["functions"]
                           if function["name"] != "syntax_f0"]
    result["functions"].extend(renamed_syntax(assemble_program(SYNTAX.read_bytes()).as_dict()))
    return result


def main() -> None:
    # render_assembly performs complete Core verification before publication.
    SOURCE.write_text(render_assembly(document()))
    print(SOURCE.relative_to(ROOT))


if __name__ == "__main__":
    main()
