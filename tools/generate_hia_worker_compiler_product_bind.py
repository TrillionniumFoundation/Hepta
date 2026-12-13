"""Compose native compiler-selection and exact emitted-object admission.

This private borrowed-view owner reuses the complete canonical selection and
the existing ELF inventory contract. No syscall or executable-selection
authority is created by either pure admission result.
"""
from __future__ import annotations

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_worker_compiler_selection as selection
from tools import generate_hia_clang_object_inventory as inventory
from tools import generate_hia_clang_capture_common as inventory_common
from tools.generate_hia_system_jobctl_request import document

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/hia_bootstrap/worker_compiler_product_bind.hepta"


def namespace(source, prefix, *, entry=None, constants=None):
    tree = ast.parse(source)
    names = {node.name for node in tree.body}
    if entry is not None:
        found = {node.name: node for node in tree.body}
        names = {entry}
        pending = [entry]
        while pending:
            for node in ast.walk(found[pending.pop()]):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    name = node.func.id
                    if name in found and name not in names:
                        names.add(name); pending.append(name)
        tree.body = [node for node in tree.body if node.name in names]

    class Rename(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            node.name = prefix + node.name
            return self.generic_visit(node)

        def visit_Name(self, node):
            if constants is not None and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node

        def visit_Call(self, node):
            if isinstance(node.func, ast.Name) and node.func.id in names:
                node.func.id = prefix + node.func.id
            return self.generic_visit(node)

    return ast.unparse(ast.fix_missing_locations(Rename().visit(tree))) + "\n"


def source_program():
    head = f'''def admit(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 8:
        return 4294967293
    if word_load(s, 0) == {int.from_bytes(selection.INPUT_MAGIC, "little")}:
        return selected_select(s, o, w)
    return object_inventory(s, o, w)
'''
    return (head + namespace(selection.source_program(), "selected_")
            + namespace(inventory.SOURCE + inventory.imports() + inventory_common.COMMON,
                        "object_", entry="inventory", constants=inventory.C))


def render():
    return render_assembly(document(source_program(), "worker_compiler_product_bind"))


if __name__ == "__main__":
    (ROOT / SOURCE).write_text(render(), encoding="utf-8")
