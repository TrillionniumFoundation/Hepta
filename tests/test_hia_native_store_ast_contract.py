"""Source-only controls for historical NativeStore AST representation.

No helper body, native image, Store engine or compiler is executed by these
tests. The unchanged historical digests remain the acceptance oracle.
"""
from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.hia_native_store_contract import (
    IDENTITY, PLAN, ROOT, _original_helper_ast_dump, digest, validate_original_sources,
)


class NativeStoreAstContractTests(unittest.TestCase):
    def snapshot(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-store-ast-contract-")
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        identity = json.loads((ROOT / IDENTITY).read_bytes())
        for name in {IDENTITY, *identity["originals"], *identity["reused_helper_bodies"]}:
            destination = root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, destination)
        self.assertEqual(validate_original_sources(root), identity)
        return root, identity

    def test_all_historical_pins_match_without_changing_the_parsed_function(self):
        identity = validate_original_sources()
        self.assertEqual(identity["helper_ast_runtime"], "CPython 3.14.10")
        self.assertEqual(len(identity["originals"]), 46)
        self.assertEqual(len(identity["reused_helper_bodies"]), 3)
        self.assertEqual(sum(len(row["functions"]) for row in
                             identity["reused_helper_bodies"].values()), 17)
        native_fixed_format = "show_empty" in inspect.signature(ast.dump).parameters
        for name, row in identity["reused_helper_bodies"].items():
            nodes = {node.name: node for node in ast.parse((ROOT / name).read_bytes()).body
                     if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
            for function, wanted in row["functions"].items():
                with self.subTest(source=name, function=function):
                    node = nodes[function]
                    before = ast.dump(node, include_attributes=True)
                    field_names = tuple(tuple(vars(child)) for child in ast.walk(node))
                    rendered = _original_helper_ast_dump(node)
                    self.assertEqual(digest(rendered.encode()), wanted)
                    self.assertEqual(ast.dump(node, include_attributes=True), before)
                    self.assertEqual(tuple(tuple(vars(child)) for child in ast.walk(node)), field_names)
                    if native_fixed_format:
                        self.assertEqual(rendered, ast.dump(node,
                            include_attributes=False, show_empty=False))

    def test_changed_body_is_rejected_for_every_original_helper(self):
        root, identity = self.snapshot()
        for name, row in identity["reused_helper_bodies"].items():
            path = root / name
            original = path.read_bytes()
            for function in row["functions"]:
                with self.subTest(source=name, function=function):
                    tree = ast.parse(original)
                    node = next(node for node in tree.body
                                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                                and node.name == function)
                    node.body = ast.parse("raise RuntimeError('changed helper')").body
                    try:
                        path.write_text(ast.unparse(tree) + "\n")
                        with self.assertRaisesRegex(ValueError, "helper body changed: .*:" + function):
                            validate_original_sources(root)
                    finally:
                        path.write_bytes(original)

    def test_signature_decorators_and_function_presence_remain_bound(self):
        root, _ = self.snapshot()
        path = root / "tools/build_hia_agent_store_cost_sequence.py"
        original = path.read_text()
        header = "def build_executables(output, compiler, cold_report, units, adapters, drivers):"
        self.assertEqual(original.count(header), 1)
        changed_headers = (
            header.replace("drivers):", "drivers=()):"),
            "@staticmethod\n" + header,
            header[:-1] + " -> int:",
            header.replace("build_executables(", "build_executables[T]("),
            header.replace("def ", "async def ", 1),
            header.replace("build_executables(", "renamed_build_executables("),
        )
        for changed in changed_headers:
            with self.subTest(header=changed):
                try:
                    path.write_text(original.replace(header, changed, 1))
                    # Python 3.11 refuses type-parameter syntax at parsing.
                    # Later parsers must retain its nonempty semantic field.
                    with self.assertRaises((ValueError, SyntaxError)):
                        validate_original_sources(root)
                finally:
                    path.write_text(original)

    def test_none_false_zero_and_nonempty_lists_are_not_normalized_away(self):
        root, _ = self.snapshot()
        cost = "tools/build_hia_agent_store_cost_sequence.py"
        binding = "tools/hia_native_adapter_binding.py"
        changes = (
            (cost, "'runtime_python_or_libc': False", "'runtime_python_or_libc': 0"),
            (cost, "'runtime_python_or_libc': False", "'runtime_python_or_libc': None"),
            (binding, "instructions=None", "instructions=False"),
            (binding, "instructions=None", "instructions=0"),
            (binding, "'name': 'adapter_binding', 'params': []",
             "'name': 'adapter_binding', 'params': [None]"),
        )
        for name, previous, replacement in changes:
            with self.subTest(source=name, replacement=replacement):
                path = root / name
                original = path.read_text()
                self.assertEqual(original.count(previous), 1)
                try:
                    path.write_text(original.replace(previous, replacement, 1))
                    with self.assertRaisesRegex(ValueError, "helper body changed"):
                        validate_original_sources(root)
                finally:
                    path.write_text(original)

    def test_original_raw_bytes_remain_required_even_for_whitespace_changes(self):
        root, _ = self.snapshot()
        path = root / PLAN
        original = path.read_bytes()
        self.assertTrue(original.endswith(b"\n"))
        changed = original[:-1] + b" "
        self.assertEqual(len(changed), len(original))
        self.assertEqual(json.loads(changed), json.loads(original))
        path.write_bytes(changed)
        with self.assertRaisesRegex(ValueError, "original v95 Store input bytes changed"):
            validate_original_sources(root)

    def test_changed_pin_and_unknown_serialization_profile_remain_rejected(self):
        root, identity = self.snapshot()
        path = root / IDENTITY
        name = "tools/build_hia_agent_store_cost_sequence.py"
        wanted = identity["reused_helper_bodies"][name]["functions"]["build_executables"]
        changed = json.loads(json.dumps(identity))
        changed["reused_helper_bodies"][name]["functions"]["build_executables"] = (
            ("0" if wanted[0] != "0" else "1") + wanted[1:])
        path.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "helper body changed: .*:build_executables"):
            validate_original_sources(root)
        changed = json.loads(json.dumps(identity))
        changed["helper_ast_runtime"] = "unknown AST representation"
        path.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "AST serialization profile differs"):
            validate_original_sources(root)


if __name__ == "__main__":
    unittest.main()
