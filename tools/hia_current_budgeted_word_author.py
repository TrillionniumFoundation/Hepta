"""Shared source-authoring relation for the independent current-budget word profile.

Only Python source authoring is performed here. No owner image is loaded or run.
"""
from __future__ import annotations
import ast
from tools import generate_hia_selfhost as current
from hepta.hia_current_budgeted_word_contract import (
    PROFILE, INPUT_SCHEMA, MAGIC, LINK_MAGIC, ABI_MAGIC, ELF_FLAGS,
    NAMESPACE_PREFIX, PUBLIC_PREFIX, MAX_CALL_DEPTH, MAX_CALL_STACK_BYTES,
    CALL_BUDGET,
)


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError("retained source changed at the explicit budget-word boundary")
    return source.replace(before, after, 1)


def definition(source, name):
    marker = "def " + name + "("
    starts = [0] if source.startswith(marker) else []
    at = source.find("\n" + marker)
    while at >= 0:
        starts.append(at + 1)
        at = source.find("\n" + marker, at + 1)
    if len(starts) != 1:
        raise ValueError("retained definition is not unique: " + name)
    start = starts[0]
    end = source.find("\ndef ", start)
    return source[start:end if end >= 0 else len(source)].strip() + "\n"


def replace_definition(source, name, replacement):
    before = definition(source, name)
    return replace_once(source, before, replacement.strip() + "\n")


def current_budget_definitions():
    if (current.CALL_BUDGET != CALL_BUDGET
            or current.MAX_CALL_DEPTH != MAX_CALL_DEPTH
            or current.MAX_CALL_STACK_BYTES != MAX_CALL_STACK_BYTES):
        raise ValueError("current recursive budget changed")
    return {name: definition(current.SOURCE, name)
            for name in ("function_start", "frame", "copy_argument")}


def document(source, module, entry, builder_type=None):
    builder_type = current.Builder if builder_type is None else builder_type
    nodes = ast.parse(source).body
    if (not nodes or not all(isinstance(n, ast.FunctionDef) for n in nodes)
            or nodes[0].name != entry):
        raise ValueError("unexpected ordinary source author entry")
    names = {node.name: "f" + str(index) for index, node in enumerate(nodes)}
    if len(names) != len(nodes):
        raise ValueError("duplicate source author function")
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id)
                  for n in nodes}
    total = current.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = builder_type(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name],
            "params": [builder.param(p) for p in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks})
    result = current.compact_authoring_cfg({
        "schema": "hepta.hia.program.v8", "module": module, "functions": functions})
    blocks = [b for fn in result["functions"] for b in fn["blocks"]]
    if (len(functions) > 128 or len(blocks) > 1536
            or any(len(fn["blocks"]) > 256 for fn in result["functions"])
            or any(len(b["params"]) > 16 for b in blocks)
            or any(len({p["name"] for b in fn["blocks"]
                        for p in [*b["params"], *(o for op in b["ops"] for o in op["out"])]}) > 2048
                   for fn in result["functions"])
            or sum(len(b["ops"]) for b in blocks) > 8192
            or current.MAX_INSTRUCTIONS != 8192
            or current.MAX_CORE_NODES != 262144
            or current.MAX_RELOCATIONS != 12000):
        raise ValueError("normal author exceeds unchanged compiler limits")
    return result
