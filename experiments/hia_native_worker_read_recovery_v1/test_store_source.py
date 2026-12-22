"""Source controls for the explicit retained-B3 Store component profile."""
from __future__ import annotations

import ast
import copy
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_read_recovery_v1 import build_store as store

HERE = Path(__file__).resolve().parent
CORE_ROOT = Path(os.environ.get("HIA_READ_CORE_SOURCE_ROOT", HERE.parents[1]))


class RetainedStoreSourceControls(unittest.TestCase):
    def setUp(self):
        self.baseline, _ = admission.load_manifest()
        self.manifest = json.loads(admission.read_regular(HERE / "STORE_SOURCE_PINS.json"))

    def test_complete_current_input_inventory_matches_the_original_core(self):
        store.admit_inputs(self.manifest, self.baseline)
        self.assertEqual(len(self.manifest["current_files"]), 69)
        self.assertEqual(len(store.EXPECTED_INPUTS), len(set(store.EXPECTED_INPUTS)))
        self.assertEqual(self.manifest["core"]["commit"], admission.CORE_COMMIT)

    def test_missing_or_substituted_source_cannot_reuse_current_identity(self):
        name = store.EXPECTED_INPUTS[0]
        for change in ("missing", "sha", "mode", "extra"):
            with self.subTest(change=change):
                changed = copy.deepcopy(self.manifest)
                if change == "missing":
                    del changed["current_files"][name]
                elif change == "extra":
                    changed["current_files"]["unexpected"] = changed["current_files"][name]
                elif change == "sha":
                    changed["current_files"][name]["git_blob"] = "0" * 40
                else:
                    changed["current_files"][name]["mode"] = "100755"
                with self.assertRaises(admission.SourceRefused):
                    store.admit_inputs(changed, self.baseline)

    def test_original_units_modules_tests_and_companions_cannot_be_omitted(self):
        changes = (
            ("original_units", 25), ("original_modules", 3), ("original_modules", True),
            ("original_direct_tests", list(store.DIRECT_TESTS[:-1])),
            ("required_companions", ["initializer", "batch"]),
        )
        for name, value in changes:
            with self.subTest(field=name):
                changed = copy.deepcopy(self.manifest)
                changed[name] = value
                with self.assertRaises(admission.SourceRefused):
                    store.admit_inputs(changed, self.baseline)

    def test_development_receipt_cannot_claim_cold_or_public_authority(self):
        for field in (*store.FALSE_BOUNDARIES, "historical_compiler_binary_input"):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.manifest)
                changed[field] = True
                with self.assertRaises(admission.SourceRefused):
                    store.admit_inputs(changed, self.baseline)

    def test_exact_original_plan_and_three_original_runtime_methods_are_retained(self):
        raw = admission.capture(CORE_ROOT, store.PLAN, self.baseline["core_files"][store.PLAN])
        plan = store.admit_plan(raw)
        self.assertEqual((len(plan["units"]), len(plan["modules"])), (26, 4))
        changed_plan = copy.deepcopy(plan)
        changed_plan["modules"][0]["role"] = 9
        changed_role = json.dumps(changed_plan, sort_keys=True).encode()
        for changed in (raw[:-1], raw + b" ", changed_role):
            self.assertNotEqual(changed, raw)
            with self.assertRaises(admission.SourceRefused):
                store.admit_plan(changed)
        path = "tests/test_hia_agent_store_runtime.py"
        original = ast.parse(admission.capture(CORE_ROOT, path, self.baseline["core_files"][path]))
        classes = [node for node in original.body if isinstance(node, ast.ClassDef)
                   and node.name == "NativeStoreArgv"]
        self.assertEqual(len(classes), 1)
        names = {node.name for node in classes[0].body if isinstance(node, ast.FunctionDef)
                 and node.name.startswith("test_")}
        self.assertEqual(names, set(store.DIRECT_TESTS))

    def valid_receipt(self):
        source, image, compiler, runner = b"source", b"image", b"predecessor", "r" * 64
        receipt = {
            "artifact_sha256": store.digest(compiler), "image_sha256": store.digest(compiler),
            "format": "flat-x86-64", "runner_sha256": runner, "status": "returned",
            "abi_status": 0, "core_u32": len(image), "result_u64": len(image),
            "return_encoding": "zero-extended-u32", "source_unchanged": True,
            "forbidden_compiler_modules_loaded": [], "limits": copy.deepcopy(store.LIMITS),
            "input_bytes": len(source), "input_sha256": store.digest(source),
            "source_sha256": store.digest(source), "produced_bytes": len(image),
            "produced_sha256": store.digest(image), "wall_elapsed_ns": 1,
        }
        return receipt, source, image, compiler, runner

    def test_each_call_binds_its_actual_predecessor_source_and_complete_image(self):
        args = self.valid_receipt()
        store.validate_call(*args)
        for field, value in (
            ("artifact_sha256", "0" * 64), ("image_sha256", "0" * 64),
            ("source_sha256", "0" * 64), ("input_sha256", "0" * 64),
            ("runner_sha256", "0" * 64), ("produced_sha256", "0" * 64),
            ("input_bytes", 1), ("produced_bytes", 1), ("abi_status", False),
            ("result_u64", True), ("source_unchanged", 1), ("status", "timeout"),
            ("format", "hosted"), ("forbidden_compiler_modules_loaded", ["hepta.hia_program"]),
        ):
            with self.subTest(field=field):
                receipt = copy.deepcopy(args[0])
                receipt[field] = value
                with self.assertRaises(admission.SourceRefused):
                    store.validate_call(receipt, *args[1:])
        for index in (1, 2, 3):
            changed = list(args)
            changed[index] += b"changed"
            with self.assertRaises(admission.SourceRefused):
                store.validate_call(*changed)

    def test_original_native_cpu_workspace_output_and_boolean_limits_are_strict(self):
        args = self.valid_receipt()
        for field, value in (
            ("cpu_seconds", 20), ("output_capacity", 2 << 20), ("workspace_bytes", 2 << 20),
            ("stack_bytes", 16 << 20), ("address_bytes", 512 << 20), ("core_dumpable", 0),
        ):
            with self.subTest(field=field):
                receipt = copy.deepcopy(args[0])
                receipt["limits"][field] = value
                with self.assertRaises(admission.SourceRefused):
                    store.validate_call(receipt, *args[1:])

    def test_unknown_or_changed_predecessor_is_rejected_before_a_compiler_import(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler = root / "compiler"
            compiler.write_bytes(b"retained")
            stages = store.NativeStages(compiler, b"retained", "r" * 64)
            with self.assertRaises(admission.SourceRefused):
                stages.compile(root, "new", root / "foreign", b"source")
            compiler.write_bytes(b"changed")
            with self.assertRaises(admission.SourceRefused):
                stages.compile(root, "new", compiler, b"source")
            self.assertEqual(stages.attempts, [])
            self.assertEqual(stages.calls, [])

    def test_mapping_cleanup_attempts_every_original_mapping(self):
        stages = store.NativeStages(Path("/unused"), b"retained", "r" * 64)
        seen = []
        original = RuntimeError("injected close failure")
        def first():
            seen.append(1)
            raise original
        def second():
            seen.append(2)
        stages.mapped = [
            (SimpleNamespace(_mapping=SimpleNamespace(close=first)), b"one"),
            (SimpleNamespace(_mapping=SimpleNamespace(close=second)), b"two"),
        ]
        with self.assertRaises(admission.SourceRefused) as raised:
            stages.close()
        self.assertEqual(seen, [1, 2])
        self.assertIs(raised.exception.__cause__, original)


if __name__ == "__main__":
    unittest.main()
