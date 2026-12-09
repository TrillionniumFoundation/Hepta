"""Generic checked-word authors must retain their own helper semantics."""
from __future__ import annotations

import ast
import copy
import ctypes
from hashlib import sha256
from pathlib import Path
import platform
import shutil
import tempfile
import unittest

from hepta.hia_program import execute_program, verify_program
from hepta.hia_program_native import build_program_machine
from tools import generate_hia_cli_discovery_json as generator


class GenericWordAuthorTests(unittest.TestCase):
    def assert_vm_and_native(self, source, argument, expected):
        core = generator.document(source, module="generic_word_author", word_memory=True)
        checked = verify_program(core)
        self.assertEqual(execute_program(checked, "f0", [argument])["result"], expected)
        if platform.system() != "Linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
            self.skipTest("direct native witness requires Linux x86-64")
        if not shutil.which("ld"):
            self.skipTest("direct native witness requires GNU ld")
        with tempfile.TemporaryDirectory(prefix="hia-generic-word-author-") as directory:
            library = Path(directory) / "generic.so"
            build_program_machine(checked, library, kind="shared", linker="ld")
            loaded = ctypes.CDLL(str(library))
            entry = loaded.f0
            entry.argtypes = [ctypes.c_uint64]
            entry.restype = ctypes.c_uint64
            self.assertEqual(entry(argument), expected)

    def test_word_author_without_discovery_helpers_compiles_and_executes(self):
        self.assert_vm_and_native("""
def answer(value:u64) -> u64:
    return value + 7
""", 35, 42)

    def test_unrelated_same_name_helper_keeps_its_own_body(self):
        self.assert_vm_and_native("""
def answer(value:u64) -> u64:
    return record(value)
def record(node:u64) -> u64:
    return node + 123
""", 7, 130)

    def test_partial_exact_inventory_selects_no_helpers_and_stays_strict_by_default(self):
        source, _ = generator.source_program()
        original = generator.current_linear_helpers(ast.parse(source).body)
        changed = copy.deepcopy(list(original.values()))
        # The final helper differs after the preceding five have matched.
        # Optional selection must discard the entire group, including record.
        put = next(node for node in changed if node.name == "put")
        put.body[-1].value = ast.Constant(19)
        with self.assertRaisesRegex(ValueError, "linear helper body changed: put"):
            generator.current_linear_helpers(changed)
        self.assertEqual(generator.current_linear_helpers(changed, strict=False), {})
        authored = """
def answer(value:u64) -> u64:
    return record(value)
""" + "\n".join(ast.unparse(node) for node in changed)
        self.assert_vm_and_native(authored, 2, 4104)


class StableDiscoveryAstTests(unittest.TestCase):
    def test_fixed_spelling_keeps_literal_none_and_variable_contexts(self):
        self.assertEqual(generator._bounded_ast_dump(ast.parse("x = None")),
            "Module(body=[Assign(targets=[Name(id='x', ctx=Store())], "
            "value=Constant(value=None))])")
        self.assertEqual(generator._bounded_ast_dump(ast.parse("x")),
            "Module(body=[Expr(value=Name(id='x', ctx=Load()))])")
        self.assertNotEqual(generator._bounded_ast_dump(ast.parse("x = 1")),
                            generator._bounded_ast_dump(ast.parse("x = 2")))

    def test_current_source_keeps_original_pin_and_complete_published_bytes(self):
        source, _ = generator.source_program()
        self.assertEqual(sha256(generator._bounded_ast_dump(ast.parse(source)).encode()).hexdigest(),
                         generator.CURRENT_BOUNDED_AST_SHA256)
        _, _, proof = generator.current_bounded_lowering(source)
        self.assertTrue(proof["complete_ast_inverse_identical"])
        raw, _ = generator.generation()
        self.assertEqual(raw, generator.TARGET.read_bytes())


if __name__ == "__main__":
    unittest.main()
