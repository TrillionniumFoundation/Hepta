"""Author bounded HIA projector/adapter components without changing selfhost."""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools import generate_hia_selfhost as original
from tools import hia_selfhost_borrowed_policy as policy
from tools.generate_hia_selfhost_compact import compact_private_results, structure

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "projector": "examples/hia_bootstrap/selfhost_borrowed_projector.hepta",
    "adapter": "examples/hia_bootstrap/selfhost_borrowed_adapter.hepta",
}


def document(role):
    source = {"projector": policy.projector_source, "adapter": policy.adapter_source}[role]()
    nodes = ast.parse(source).body
    available = {node.name: node for node in ast.parse(original.source_program()).body}
    available.update({node.name: node for node in nodes})
    pending = [nodes[0].name]
    selected = []
    while pending:
        name = pending.pop(0)
        if name in selected:
            continue
        selected.append(name)
        for child in ast.walk(available[name]):
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Name) and child.func.id in available:
                pending.append(child.func.id)
    nodes = [available[name] for name in selected]
    original.fold_authoring_literals(nodes)
    original.strip_redundant_store_masks(nodes)
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = original.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = original.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(p) for p in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks})
    value = {"schema": "hepta.hia.program.v9", "module": "selfhost_borrowed_" + role, "functions": functions}
    value, compact = compact_private_results(value)
    counts = structure(value)
    if (counts["functions"] > 128 or counts["blocks"] > 1536 or counts["instructions"] > 8192
            or any(len(fn["blocks"]) > 256 or any(len(block["params"]) > 16 for block in fn["blocks"])
                   for fn in value["functions"])):
        raise ValueError("borrowed component exceeds unchanged compiler limits")
    raw = render_assembly(value).encode()
    assemble_program(raw)
    if len(raw) > 1 << 20:
        raise ValueError("borrowed component source exceeds unchanged byte limit")
    return raw, {"bytes": len(raw), "sha256": sha256(raw).hexdigest(), "counts": counts,
                 "function_names": names, "compaction": compact}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = {}
    for role, relative in SOURCES.items():
        raw, value = document(role)
        target = ROOT / relative
        if args.check:
            if target.read_bytes() != raw:
                raise ValueError("borrowed HIA source differs from authoring: " + relative)
        else:
            if target.exists():
                raise ValueError("refusing to overwrite a prior candidate: " + relative)
            target.write_bytes(raw)
        report[role] = value
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
