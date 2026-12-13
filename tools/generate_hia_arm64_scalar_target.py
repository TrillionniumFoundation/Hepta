"""Author the six finite ARM target predicates over actual Core JSON bytes.

Whole Core admission remains a prerequisite. This owner does not emit packets
or change the old packet image's representation-only contract.
"""
from __future__ import annotations

import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_opcodes import SCALARS
from tools.generate_hia_arm64_scalar_packet import KEYS, packed, source_program as packet_source_program
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

RESERVED_EXPORTS = (
    "main", "start", "_start", "_init", "_fini", "__gmon_start__",
    "__cxa_finalize", "__dso_handle",
)
SCALAR_TYPES = tuple(sorted(SCALARS))

TARGET_SOURCE = r'''
def scalar_target_admission(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 128 or length(w) < 128:
        return 4294967293
    put(o, 48, 262144)
    put(o, 56, 64)
    status = widen(decode_json(s, w, o))
    if status >= 4294967292:
        return status
    return target_policy(w)

def target_policy(w:mutbuf) -> u64:
    if pk_kind(w, 0) != 6:
        return 4294967291
    schema = pk_field(w, 0, K_schema)
    functions = pk_field(w, 0, K_functions)
    if pk_text(w, schema, T_schema) != 1:
        return 1
    if pk_kind(w, functions) != 5 or pk_count(w, functions) != 1:
        return 1
    fn = pk_child(w, functions)
    if pk_kind(w, fn) != 6:
        return 4294967291
    name = pk_field(w, fn, K_name)
    parameters = pk_field(w, fn, K_params)
    returns = pk_field(w, fn, K_returns)
    effects = pk_field(w, fn, K_effects)
    if pk_kind(w, name) != 4 or pk_kind(w, parameters) != 5 or pk_kind(w, returns) != 5:
        return 4294967291
    if target_export(w, name, parameters, returns) != 1:
        return 2
    if pk_kind(w, effects) != 5:
        return 4294967291
    if pk_count(w, effects) != 0 or pk_count(w, parameters) > 6:
        return 3
    if pk_count(w, returns) != 1 or pk_width(w, pk_child(w, returns)) == 0:
        return 3
    item = pk_child(w, parameters)
    while item != 18446744073709551615:
        if pk_width(w, pk_field(w, item, K_type)) == 0:
            return 3
        item = pk_next(w, item)
    blocks = pk_field(w, fn, K_blocks)
    if pk_kind(w, blocks) != 5:
        return 4294967291
    if pk_count(w, blocks) != 1:
        return 4
    block = pk_child(w, blocks)
    if pk_kind(w, block) != 6:
        return 4294967291
    term = pk_field(w, block, K_term)
    ops = pk_field(w, block, K_ops)
    if pk_kind(w, term) != 6 or pk_kind(w, ops) != 5:
        return 4294967291
    if pk_equal_text(w, pk_field(w, block, K_id), pk_field(w, fn, K_entry)) != 1:
        return 5
    if pk_text(w, pk_field(w, term, K_op), T_ret) != 1 or pk_count(w, ops) > 64:
        return 5
    item = pk_child(w, ops)
    while item != 18446744073709551615:
        outputs = pk_field(w, item, K_out)
        if pk_opcode(w, pk_field(w, item, K_op)) == 0:
            return 6
        if pk_kind(w, outputs) != 5 or pk_count(w, outputs) != 1:
            return 6
        if pk_width(w, pk_field(w, pk_child(w, outputs), K_type)) == 0:
            return 6
        item = pk_next(w, item)
    return 0

def target_export(w:mutbuf, name:u64, parameters:u64, returns:u64) -> u64:
    if target_reserved(w, name) == 1:
        return 0
    start = get(w, 64 + name * 56 + 24)
    if pk_count(w, name) >= 2:
        if byte(w, start) == 95 and byte(w, start + 1) == 95:
            return 0
    exports = pk_field(w, 0, K_exports)
    if exports != 18446744073709551615:
        if pk_kind(w, exports) != 5 or pk_count(w, exports) != 1:
            return 0
        return pk_equal_text(w, name, pk_child(w, exports))
    # All Core SCALARS are required here; unsigned-only changes error order.
    item = pk_child(w, parameters)
    while item != 18446744073709551615:
        if target_scalar(w, pk_field(w, item, K_type)) != 1:
            return 0
        item = pk_next(w, item)
    item = pk_child(w, returns)
    while item != 18446744073709551615:
        if target_scalar(w, item) != 1:
            return 0
        item = pk_next(w, item)
    return 1
'''


def source_program():
    constants = {"K_" + name: 1 << i for i, name in enumerate(KEYS)}
    literals = {"T_schema": packed("hepta.hia.program.v8"), "T_ret": packed("ret")}
    body = TARGET_SOURCE
    for name, values in (("target_reserved", RESERVED_EXPORTS), ("target_scalar", SCALAR_TYPES)):
        lines = [f"def {name}(w:mutbuf, node:u64) -> u64:"]
        for value in values:
            arguments = ", ".join(map(str, packed(value)))
            lines += [f"    if pk_text(w, node, {arguments}) == 1:", "        return 1"]
        lines += ["    return 0"]
        body += "\n" + "\n".join(lines) + "\n"

    class Expand(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            arguments = []
            for arg in node.args:
                if isinstance(arg, ast.Name) and arg.id in literals:
                    arguments.extend(ast.Constant(value) for value in literals[arg.id])
                else:
                    arguments.append(arg)
            node.args = arguments
            return node

        def visit_Name(self, node):
            if node.id in constants:
                return ast.Constant(constants[node.id])
            return node

    tree = ast.fix_missing_locations(Expand().visit(ast.parse(body)))
    available = {node.name: node for node in ast.parse(packet_source_program()).body}
    needed = set()
    pending = list(tree.body)
    while pending:
        for call in ast.walk(pending.pop()):
            if (isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                    and call.func.id in available and call.func.id not in needed):
                needed.add(call.func.id)
                pending.append(available[call.func.id])
    tree.body.extend(node for name, node in available.items() if name in needed)
    return ast.unparse(tree) + "\n"


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name],
            "params": [builder.param(value) for value in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks})
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8",
        "module": "arm64_scalar_target", "functions": functions})


def main():
    target = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/arm64_scalar_target.hepta"
    target.write_text(render_assembly(document()))


if __name__ == "__main__":
    main()
