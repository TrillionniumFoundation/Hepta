"""Generate unadmitted HIA text using pinned, syntax-only authoring helpers.

This does not import the project, call the Core verifier, compile an image, run
the VM, or execute a native owner. All those steps remain separate and pending.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

from partition_owner_source import CONSTANTS, SOURCE

BASE_PINS = {
    "tools/generate_hia_selfhost.py":
        "0d8893ed02a036aaf44e12c40f6cb0170247a676f37a57d9eca3da39f8f229be",
    "hepta/hia_agent_assembly.py":
        "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7",
}


def pinned_source(root, relative):
    raw = (root / relative).read_bytes()
    if hashlib.sha256(raw).hexdigest() != BASE_PINS[relative]:
        raise ValueError("authoring input does not match the reviewed 2f8 source")
    return raw.decode("utf-8")


def selected_authoring_helpers(root):
    builder_source = pinned_source(root, "tools/generate_hia_selfhost.py")
    renderer_source = pinned_source(root, "hepta/hia_agent_assembly.py")
    builder_tree = ast.parse(builder_source)
    selected = []
    for node in builder_tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            if isinstance(node.targets[0], ast.Name) and node.targets[0].id == "TYPES":
                ast.literal_eval(node.value)
                selected.append(node)
        elif isinstance(node, (ast.ClassDef, ast.FunctionDef)):
            if node.name in {"Builder", "total_scalar_functions"}:
                selected.append(node)
    if len(selected) != 3:
        raise ValueError("closed Builder helper selection changed")
    namespace = {"ast": ast}
    exec(compile(ast.Module(body=selected, type_ignores=[]), "pinned_builder_helpers", "exec"), namespace)
    renderer_nodes = [n for n in ast.parse(renderer_source).body
                      if isinstance(n, ast.FunctionDef)
                      and n.name in {"_render_parameters", "_render_assembly_document"}]
    if len(renderer_nodes) != 2:
        raise ValueError("closed syntax renderer selection changed")
    renderer_namespace = {"json": json, "WIRE_HEADER": "hia-asm.v1"}
    exec(compile(ast.Module(body=renderer_nodes, type_ignores=[]), "pinned_syntax_renderer", "exec"),
         renderer_namespace)
    return namespace["Builder"], namespace["total_scalar_functions"], renderer_namespace["_render_assembly_document"]


def construction_document(Builder, total_scalar_functions):
    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in CONSTANTS:
                return ast.copy_location(ast.Constant(CONSTANTS[node.id]), node)
            return node

    tree = ast.fix_missing_locations(Constants().visit(ast.parse(SOURCE)))
    nodes = tree.body
    if not nodes or not all(isinstance(n, ast.FunctionDef) for n in nodes):
        raise ValueError("owner authoring source contains an unexpected top-level node")
    names = {n.name: "f" + str(i) for i, n in enumerate(nodes)}
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name],
                          "params": [builder.param(v) for v in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    return {"schema": "hepta.hia.program.v9", "module": "partition_owner_candidate_v1",
            "functions": functions}, names


def main():
    root = Path(__file__).resolve().parent
    Builder, total, render = selected_authoring_helpers(root / "inputs")
    document, names = construction_document(Builder, total)
    raw = render(document).encode("utf-8")
    rows = []
    for fn in document["functions"]:
        blocks = fn["blocks"]
        rows.append({"function": fn["name"], "blocks": len(blocks),
                     "ops": sum(len(b["ops"]) for b in blocks),
                     "maximum_block_parameters": max(len(b["params"]) for b in blocks),
                     "ssa_values": len({p["name"] for b in blocks for p in b["params"]}
                                       | {p["name"] for b in blocks for op in b["ops"] for p in op["out"]})})
    # This is an inventory of construction text, not semantic admission.
    report = {"schema": "hepta.audit.partition-owner-source-authoring.v1",
              "status": "SOURCE_CONSTRUCTED_NOT_ADMITTED", "native_calls": 0,
              "vm_calls": 0, "core_admission_performed": False,
              "source_bytes": len(raw), "source_sha256": hashlib.sha256(raw).hexdigest(),
              "authoring_source_sha256": hashlib.sha256((root / "partition_owner_source.py").read_bytes()).hexdigest(),
              "base_pins": BASE_PINS, "function_names": names,
              "functions": len(rows), "blocks": sum(r["blocks"] for r in rows),
              "ops": sum(r["ops"] for r in rows), "per_function": rows}
    (root / "partition_owner_candidate.hepta").write_bytes(raw)
    (root / "construction.core.json").write_text(json.dumps(document, separators=(",", ":"), sort_keys=True) + "\n")
    (root / "AUTHORING_RESULT.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
