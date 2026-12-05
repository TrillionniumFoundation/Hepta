"""Keep four complete predecessor test modules with explicit fixture inverses.

Original files, fixed pins and every test method remain unchanged. Only the
selected physical authority/workflow read is projected through whole-byte
inverses. Each private module restores its full original AST before execution.
"""
import ast
import copy
from pathlib import Path
from tools import hia_front_word_c2_profile as current
from tools import hia_c2_source_history as history

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "common": ("tests/test_hia_native_source_manifest_scope.py", 9515,
               "2be322b33edbbe713c424b46b78a7b0d36ff7f6727a74e63cd70ca430afa3dc8"),
    "front_profile": ("tests/test_hia_front_inline_c2_profile.py", 8976,
                      "0d6941af50e75ea2f5f6008a546599c6c07751ea3ec4ec9d192a3d4e347dc198"),
    "front_capture": ("tests/test_hia_front_inline_c2_source_capture.py", 6979,
                      "65c4cad2c0db1eed0e304f4420be08868be6d9322b911e4a0ab31ae0ff512df5"),
    "front_workflow": ("tests/test_hia_front_inline_c2_derivation_workflow.py", 6206,
                       "3e24c432f5146e4069ebe5bdff724f418196b5603755321b8dd5c4655db2bd10"),
}


def scope(kind, *, workflow_inverse=None):
    current.require(kind in PINS, "registered retained module required")
    relative, size, digest = PINS[kind]
    path = ROOT / relative
    raw = path.read_bytes()
    current.require(current.pin(raw) == (size, digest), "complete retained test module changed")
    original = ast.parse(raw)
    selected = copy.deepcopy(original)
    dump = lambda node: ast.dump(node, include_attributes=False)
    replacements = []

    def replace_statement(before, after, count=1):
        expected = ast.parse(before).body[0]
        replacement = ast.parse(after).body[0]
        found = []
        for owner in ast.walk(selected):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    found.extend((values, i) for i, node in enumerate(values)
                                 if isinstance(node, ast.AST) and dump(node) == dump(expected))
        current.require(len(found) == count, "retained fixture statement inventory differs")
        for values, index in found:
            values[index] = copy.deepcopy(replacement)
        replacements.append((expected, replacement, count))

    if kind == "common":
        replace_statement("COMMON_RAW = (ROOT / AUTHORITY).read_bytes()",
                          "COMMON_RAW = _ancestor_authority((ROOT / AUTHORITY).read_bytes())")
    elif kind == "front_profile":
        replace_statement('cls.authority = (ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()',
                          'cls.authority = _frontend_authority((ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())')
        replace_statement('metadata = json.loads((ROOT / "docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes())',
                          'metadata = json.loads(_metadata_predecessor((ROOT / "docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes()))')
        replace_statement('self.assertEqual(self.bundle[end + 768:end + 768 + 60 * 384], self.parent[end:end + 60 * 384])',
                          'self.assertEqual(_recipe_predecessor(current.CURRENT_BUNDLE, self.bundle)[end + 768:end + 768 + 60 * 384], self.parent[end:end + 60 * 384])')
    elif kind == "front_capture":
        replace_statement("CURRENT_RAW = (ROOT / AUTHORITY).read_bytes()",
                          "CURRENT_RAW = _frontend_authority((ROOT / AUTHORITY).read_bytes())")
        replace_statement("from tests.hia_front_inline_c2_retained_scope import scope",
                          "scope = _retained_common_scope")
    else:
        current.require(callable(workflow_inverse), "complete normal workflow inverse required")
        replace_statement("raw = (ROOT / WORKFLOW).read_bytes()",
                          "raw = _workflow_inverse((ROOT / WORKFLOW).read_bytes())", 4)

    restored = copy.deepcopy(selected)
    for before, after, count in reversed(replacements):
        found = []
        for owner in ast.walk(restored):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    found.extend((values, i) for i, node in enumerate(values)
                                 if isinstance(node, ast.AST) and dump(node) == dump(after))
        current.require(len(found) == count, "selected fixture inverse statement inventory differs")
        for values, index in found:
            values[index] = copy.deepcopy(before)
    current.require(dump(restored) == dump(original), "whole retained test module AST inverse differs")
    namespace = {"__name__": "tests._front_word_retained_" + kind, "__file__": str(path),
                 "_ancestor_authority": current.complete_common_authority,
                 "_frontend_authority": current.inverse_authority,
                 "_metadata_predecessor": history.metadata_predecessor,
                 "_recipe_predecessor": history.recipe_predecessor,
                 "_retained_common_scope": lambda: scope("common"),
                 "_workflow_inverse": workflow_inverse}
    exec(compile(ast.fix_missing_locations(selected), str(path), "exec"), namespace)
    return namespace
