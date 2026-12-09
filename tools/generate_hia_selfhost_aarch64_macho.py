"""Author a separate native HIA compiler with Apple ARM64 Mach-O output.

The old Linux AArch64 author and all its artifacts stay unchanged. This author
changes the object writer and exported scalar ABI. The actual built HIA image
emits all instructions, symbols, headers and relocations at runtime.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as retained
from tools import generate_hia_selfhost_aarch64 as a64
from tools.hia_selfhost_aarch64_macho_codegen import PLATFORMS, source_program as macho_source

PROFILE = "hepta.hia.selfhost-aarch64-apple-macho-author.v2"
ORIGINAL_A64_EXPANDED_SHA256 = "c287cabff17fdaba30cd06937a8aaf7b2c9f5a21e2bde775ca884c7d2e4c8024"


def source_program(platform):
    original_text, original_proof = a64.source_program()
    if sha256(original_text.encode()).hexdigest() != ORIGINAL_A64_EXPANDED_SHA256:
        raise ValueError("the reviewed original A64 compiler changed")
    original = a64._functions(original_text)
    functions = dict(original)
    extra = macho_source(platform)
    for key in ("FBASE", "FSTRIDE", "FIXBASE", "CALL_BUDGET"):
        extra = extra.replace(key, str(getattr(retained, key)))
    replacement = a64._functions(extra)
    if set(replacement) != {"elf_begin", "export_wrapper", "owned_elf_relocations", "exports_finish"}:
        raise ValueError("unexpected Apple target implementation surface")
    functions.update(replacement)
    before = "                elf_finish(o, w)"
    if functions["compile"].count(before) != 1:
        raise ValueError("original implicit object finish call changed")
    functions["compile"] = functions["compile"].replace(before, "                exports_finish(s, o, w)")
    # An unsupported executable profile must keep the public INVALID result.
    # The retained A64 author calls fail (which returns zero) at these two sites.
    before = "            return fail(w, 69)"
    after = "            fail(w, 69)\n            return 4294967295"
    if functions["compile"].count(before) != 2:
        raise ValueError("original unsupported executable profile guards changed")
    functions["compile"] = functions["compile"].replace(before, after)
    modified = set(replacement) | {"compile"}
    calls = {name: {n.func.id for n in ast.walk(ast.parse(text))
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
             for name, text in functions.items()}
    reachable, pending = set(), ["compile", "guard_failure"]
    while pending:
        name = pending.pop()
        if name in reachable:
            continue
        reachable.add(name)
        pending.extend(sorted((calls[name] & functions.keys()) - reachable))
    removed = set(original) - reachable
    if removed != {"elf_finish", "owned_elf_finish", "elf_section"}:
        raise ValueError("unexpected reachable semantic function removed: " + repr(sorted(removed)))
    ordered = [name for name in functions if name in reachable]
    if ordered[0] != "compile" or not 1 <= len(ordered) <= 128:
        raise ValueError("Apple compiler exceeds the original function budget")
    for name in ordered:
        if name not in modified and functions[name] != original[name]:
            raise ValueError("a retained Core admission/machine function changed")
    text = "\n\n".join(functions[name] for name in ordered) + "\n"
    proof = {
        "schema": PROFILE,
        "predecessor_author_profile": "hepta.hia.selfhost-aarch64-apple-macho-author.v1",
        "explicit_platform_required": True,
        "unsupported_executable_profile_returns_invalid": True,
        "original_a64_expanded_sha256": ORIGINAL_A64_EXPANDED_SHA256,
        "author_source_sha256": sha256(text.encode()).hexdigest(),
        "original_a64_author": original_proof,
        "platform": platform,
        "platform_command": PLATFORMS[platform],
        "target": "arm64-apple-" + ("ios" if platform == "ios" else "darwin"),
        "format": "MachO64",
        "compiler_host_target": "selected and bound separately by its actual native construction",
        "function_count": len(ordered),
        "modified_functions": sorted(modified),
        "unchanged_functions": sorted(reachable - modified),
        "removed_unreachable_object_writer_functions": sorted(removed),
        "source_workspace_output_max_bytes": 1048576,
        "original_resource_limits_preserved": True,
        "original_core_semantics_and_internal_call_abi_preserved": True,
        "external_scalar_abi": "Apple ARM64 fixed-argument C ABI, compact naturally aligned stack slots",
        "variadic_exports_supported": False,
        "x18_used": False,
        "relocations": "ARM64_RELOC_BRANCH26, external, PC-relative, 32-bit instruction, zero addend",
        "macho_symbols": "underscore-prefixed external scalar exports or implicit borrowed f0; closed calloc/free imports",
        "native_execution_qualified": False,
        "installed_or_device_qualified": False,
        "function_ast_sha256": {name: sha256(ast.dump(ast.parse(functions[name]), include_attributes=False).encode()).hexdigest()
                                for name in ordered},
    }
    return text, proof


def document(platform, *, compact=True):
    text, proof = source_program(platform)
    nodes = ast.parse(text).body
    retained.strip_redundant_store_masks(nodes)
    retained.fold_authoring_literals(nodes)
    a64._fold_a64_literal_shifts(nodes, set(proof["modified_functions"]) | set(proof["original_a64_author"]["modified_functions"]))
    retained.fold_authoring_literals(nodes)
    names = retained._source_function_names(nodes)
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total_calls = retained.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = retained.Builder(node, names, signatures, total_calls)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(value) for value in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    result = {"schema": "hepta.hia.program.v9", "module": "selfhost_aarch64_" + platform, "functions": functions}
    result = retained.fold_single_use_authoring_casts(result)
    if compact:
        result = retained.compact_authoring_cfg(result)
    return result, names, proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", choices=tuple(PLATFORMS), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    result, names, proof = document(args.platform)
    raw = render_assembly(result).encode()
    with args.output.open("xb") as stream:
        stream.write(raw)
    proof.update(assembly_bytes=len(raw), assembly_sha256=sha256(raw).hexdigest(), functions=names,
                 operations=sum(len(block["ops"]) for fn in result["functions"] for block in fn["blocks"]),
                 blocks=sum(len(fn["blocks"]) for fn in result["functions"]))
    with args.report.open("x") as stream:
        json.dump(proof, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(json.dumps({key: proof[key] for key in ("schema", "platform", "assembly_bytes", "assembly_sha256", "function_count", "operations", "blocks")}, sort_keys=True))


if __name__ == "__main__":
    main()
