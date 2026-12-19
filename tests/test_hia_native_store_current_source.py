"""Source/refusal controls for the separate current-ABI Store build.

These bounded source checks never execute a substitute Store. The required
qualification remains the complete three original native transaction methods.
"""
from __future__ import annotations

from pathlib import Path
import re
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_native_store_current as builder
from tools import qualify_hia_native_store_current as qualification
from tools.hia_native_store_contract import (
    DIRECT_TESTS, PLAN_SHA256, original_plan, validate_original_sources,
)

ROOT = Path(__file__).resolve().parents[1]


class NativeStoreCurrentSourceTests(unittest.TestCase):
    def test_original_historical_bytes_and_current_inputs_are_registered(self):
        identity = validate_original_sources()
        self.assertEqual(len(identity["originals"]), 46)
        self.assertEqual(builder.PLAN_SHA256, PLAN_SHA256)
        self.assertEqual(builder.digest((ROOT / "examples/hia_bootstrap/agent_store/build-plan.json").read_bytes()), PLAN_SHA256)
        from tools.hia_selfhost_contract import SOURCE_FILES
        self.assertLessEqual(set(builder.SOURCE_FILES), set(SOURCE_FILES))

    def test_independent_bundle_header_matches_the_complete_original_hia_literals(self):
        from hepta.hia_agent_assembly import assemble_program
        document = assemble_program((ROOT / "examples/hia_bootstrap/agent_store/bundle_packer.hepta").read_bytes()).as_dict()
        function = next(f for f in document["functions"] if f["name"] == "f5")
        self.assertEqual(len(function["blocks"]), 1)
        values, seen, raw = {}, set(), bytearray(133)
        for operation in function["blocks"][0]["ops"]:
            if operation["op"] == "const":
                values[operation["out"][0]["name"]] = operation["attrs"]["value"]
            elif operation["op"] == "int.cast":
                self.assertEqual(operation["attrs"], {"mode": "wrap"})
                values[operation["out"][0]["name"]] = values[operation["args"][0]]
            else:
                self.assertEqual(operation["op"], "buffer.store")
                target, offset, value = operation["args"]
                self.assertEqual(target, "v0")
                offset, value = values[offset], values[value]
                self.assertNotIn(offset, seen)
                self.assertLess(offset, 133)
                self.assertLess(value, 256)
                raw[offset] = value
                seen.add(offset)
        self.assertEqual(seen, set(range(133)))
        self.assertEqual(bytes(raw), builder.BUNDLE_HEADER)

    def test_bundle_oracle_preserves_full_parts_padding_and_all_eight_branches(self):
        parts = [b"part0", b"second-unit", bytes(range(64))]
        raw = builder.expected_bundle(parts)
        self.assertEqual(raw[28], 3)
        at = 136
        for index in range(8):
            operand = 94 + 5 * index
            self.assertEqual(raw[operand - 1], 0xe9)
            target = operand + 4 + struct.unpack_from("<i", raw, operand)[0]
            if index >= len(parts):
                self.assertEqual(target, 87)
                continue
            self.assertEqual(target, at)
            self.assertEqual(raw[at:at + len(parts[index])], parts[index])
            end = at + len(parts[index])
            if index + 1 == len(parts):
                self.assertEqual(end, len(raw))
            else:
                at = (end + 7) // 8 * 8
                self.assertEqual(raw[end:at], bytes(at - end))
        for invalid in ([], [b""], [b"x"] * 9, [bytes(1 << 20)]):
            with self.subTest(lengths=list(map(len, invalid))):
                with self.assertRaises(ValueError):
                    builder.expected_bundle(invalid)

    def test_offset_rebinding_retains_all_unit_roles_and_private_workspace_columns(self):
        plan = original_plan()
        original = (ROOT / builder.ADAPTER).read_bytes()
        old_sizes = {name: row["image_bytes"] for name, row in plan["units"].items() if "id" in row}
        same, changes, old_producer, new_producer = builder.relocate_unit_table(plan, old_sizes, original)
        self.assertEqual(same, original)
        self.assertEqual(old_producer, new_producer)
        self.assertEqual(len(changes), 23)
        sizes = {name: size + 8 for name, size in old_sizes.items()}
        changed, changes, _, _ = builder.relocate_unit_table(plan, sizes, original)
        old_rows = re.findall(rb"^ \.quad (\d+),(\d+),([^\n]+)$", original, re.M)
        new_rows = re.findall(rb"^ \.quad (\d+),(\d+),([^\n]+)$", changed, re.M)
        self.assertEqual(len(old_rows), 25)
        self.assertEqual(len(new_rows), 25)
        self.assertEqual([(r, tail) for r, _, tail in old_rows], [(r, tail) for r, _, tail in new_rows])
        self.assertEqual([i for i, (_, at, _) in enumerate(old_rows) if at == b"0"],
                         [i for i, (_, at, _) in enumerate(new_rows) if at == b"0"])
        self.assertTrue(any(row["old"] != row["new"] for row in changes))
        with self.assertRaisesRegex(ValueError, "unit table"):
            builder.relocate_unit_table(plan, sizes, original.replace(b"unit_table:\n", b"other_table:\n", 1))

    def test_unqualified_compilers_are_refused_before_artifact_or_child_creation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, cold = root / "compiler.fixture", root / "cold.json"
            compiler.write_bytes(b"nonexecutable fixture")
            cold.write_text("{}")
            for name, operation in (("build", builder.build), ("qualify", qualification.qualify)):
                output = root / name
                with patch("subprocess.run", side_effect=AssertionError("unqualified input executed a child")):
                    with self.assertRaisesRegex(ValueError, "completed matching native cold"):
                        operation(output, compiler, cold)
                self.assertFalse(output.exists())

    def test_all_companions_are_mandatory_before_constructing_the_runtime_suite(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            files = [root / name for name in ("engine", "initializer", "batch", "cost")]
            for path in files[:-1]:
                path.write_bytes(b"nonexecutable selection fixture")
            modules = root / "module-root"
            modules.mkdir()
            for role in range(4):
                (modules / ("module-" + str(role) + ".bin")).write_bytes(b"fixture")
            with patch("subprocess.run", side_effect=AssertionError("selection executed a child")):
                with self.assertRaisesRegex(ValueError, "cost_sequence"):
                    qualification.runtime_suite(files[0], modules, *files[1:], root / "runtime",
                                                compiler_sha="0" * 64, cold_sha="1" * 64)
            self.assertFalse((root / "runtime").exists())

    def test_the_complete_three_original_methods_are_inherited_without_body_changes(self):
        from tests.test_hia_agent_store_runtime import NativeStoreArgv
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            files = [root / name for name in ("engine", "initializer", "batch", "cost")]
            for path in files:
                path.write_bytes(b"nonexecutable setup fixture")
            modules = root / "module-root"
            modules.mkdir()
            with patch.object(qualification, "artifacts", return_value={"source_fixture": True}), patch(
                    "subprocess.run", side_effect=AssertionError("source setup executed native code")):
                suite = qualification.runtime_suite(files[0], modules, *files[1:], root / "runtime",
                                                    compiler_sha="0" * 64, cold_sha="1" * 64)
            cases = list(suite)
            self.assertEqual(len(cases), 3)
            self.assertEqual({case._testMethodName for case in cases}, set(DIRECT_TESTS))
            for case in cases:
                self.assertIs(getattr(type(case), case._testMethodName),
                              getattr(NativeStoreArgv, case._testMethodName))
                self.assertIsNotNone(case.batch)
                self.assertIsNotNone(case.cost_sequence)
                self.assertIsNotNone(case.test_root)


if __name__ == "__main__":
    unittest.main()
