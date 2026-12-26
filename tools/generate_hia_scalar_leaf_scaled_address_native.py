"""Author a separate native v3 leaf producer without changing v1 source bytes.

The existing object layout, register/encoding primitives and bounded export
rules are reused as author ASTs. Only the named v3 frame/admission/instruction
functions differ. No host code emits an application object in this generator.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from hepta import hia_scalar_leaf_scaled_address_protocol as wire
from tools.generate_hia_scalar_leaf_native import source_program as v1_source
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from tools.hia_scalar_leaf_scaled_address_policy import ENTRY_POLICY, RECORD_POLICY, EMISSION

SOURCE_PATH = ROOT / "examples/hia_bootstrap/scalar_leaf_scaled_address_native.hepta"
REPLACED_FUNCTIONS = frozenset({"scalar_leaf", "admit", "record", "instruction"})


def source_program():
    previous = ast.parse(v1_source()).body
    replacement = ast.parse("\n\n".join((ENTRY_POLICY, RECORD_POLICY, EMISSION))).body
    names = {node.name for node in previous}
    overrides = {node.name: node for node in replacement}
    if (set(overrides) & names != REPLACED_FUNCTIONS
            or set(overrides) - names != {"embedded"}):
        raise ValueError("native v3 author-function boundary changed")
    nodes = [overrides.get(node.name, node) for node in previous]
    nodes.extend(node for node in replacement if node.name not in names)
    constants = {name: getattr(wire, name) for name in (
        "MAGIC", "BAD", "ABI", "MAX_OPS", "MAX_NAME", "MAX_FRAME",
        "OUTPUT_BYTES", "WORKSPACE_BYTES", "FRAME_VERSION")}

    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            return (ast.copy_location(ast.Constant(constants[node.id]), node)
                    if node.id in constants else node)

    module = ast.Module(body=nodes, type_ignores=[])
    return ast.unparse(ast.fix_missing_locations(Expand().visit(module))) + "\n"


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: "f" + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total, functions = total_scalar_functions(nodes), []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name],
            "params": [builder.param(value) for value in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks})
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8",
        "module": "scalar_leaf_scaled_address_native", "functions": functions})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = render_assembly(document()).encode()
    if args.check:
        if SOURCE_PATH.read_bytes() != expected:
            raise SystemExit("committed native v3 leaf source is stale")
    else:
        SOURCE_PATH.write_bytes(expected)
    print(SOURCE_PATH.name, len(expected))


if __name__ == "__main__":
    main()
