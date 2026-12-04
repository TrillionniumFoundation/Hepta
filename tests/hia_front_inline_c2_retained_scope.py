"""Read the complete original custody tests with only an exact fixture inverse.

Every original method and fixed pin remains byte-for-byte in its original file.
Only its module-level authority read is projected to the authenticated complete
1898 predecessor. The inverse restores the whole original module AST.
"""
import ast
import copy
from pathlib import Path
from tools import hia_front_inline_c2_profile as current

ROOT = Path(__file__).resolve().parents[1]
PATH = "tests/test_hia_native_source_manifest_scope.py"
PIN = (9515, "2be322b33edbbe713c424b46b78a7b0d36ff7f6727a74e63cd70ca430afa3dc8")


def scope():
    path = ROOT / PATH
    raw = path.read_bytes()
    current.require(current.pin(raw) == PIN, "complete retained source custody tests changed")
    original = ast.parse(raw)
    selected = copy.deepcopy(original)
    dump = lambda node: ast.dump(node, include_attributes=False)
    expected = ast.parse("COMMON_RAW = (ROOT / AUTHORITY).read_bytes()").body[0]
    targets = [node for node in selected.body if dump(node) == dump(expected)]
    current.require(len(targets) == 1, "retained complete authority fixture inventory")
    targets[0].value = ast.Call(func=ast.Name(id="_complete_parent_authority", ctx=ast.Load()),
                               args=[targets[0].value], keywords=[])
    restored = copy.deepcopy(selected)
    targets = [node for node in restored.body if isinstance(node, ast.Assign)
               and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
               and node.value.func.id == "_complete_parent_authority"]
    current.require(len(targets) == 1, "current fixture inverse inventory")
    targets[0].value = targets[0].value.args[0]
    current.require(dump(restored) == dump(original), "complete retained custody test AST inverse differs")
    namespace = {"__name__": "tests._front_inline_c2_retained_custody", "__file__": str(path),
                 "_complete_parent_authority": current.inverse_authority}
    exec(compile(ast.fix_missing_locations(selected), str(path), "exec"), namespace)
    return namespace
