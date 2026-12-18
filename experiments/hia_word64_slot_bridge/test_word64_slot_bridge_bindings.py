#!/usr/bin/env python3
"""Source/custody checks; this suite never manufactures native compile evidence."""
from __future__ import annotations
import argparse
import ast
import copy
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--compiler-root", type=Path, required=True)
ARGS = parser.parse_args()
ROOT = ARGS.compiler_root.resolve(strict=True)
if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
    raise ValueError("isolated source checks without bytecode writes required")
sys.path.insert(0, str(ROOT))
from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
from tools.hia_selfhost_process_owner import run_owned

spec = importlib.util.spec_from_file_location("_hia_word64_bridge_source_test_driver",
                                            HERE / "run_word64_source_slot_bridge.py")
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
b = driver.admission_module()
w, a = b.word64(), b.current()


def request():
    return {"schema": b.REQUEST_SCHEMA, "source_root": str(ROOT), "driver_root": str(HERE),
        "current_driver_root": str(a.HERE), "word64_driver_root": str(w.HERE),
        "budgets": dict(a.BUDGETS), "target_image_bytes": 512, "target_entry_offset": 256,
        **{key: "1" * 64 for key in b.binding_fields()}}


def functions(path):
    return {node.name: node for node in ast.parse(path.read_bytes()).body if isinstance(node, ast.FunctionDef)}


class Word64BridgeBindings(unittest.TestCase):
    def test_closed_request_requires_every_origin_and_driver(self):
        value = request()
        b.validate_request(value, ROOT)
        for key in value:
            bad = dict(value)
            del bad[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                b.validate_request(bad, ROOT)
        for key, replacement in (("schema", a.BRIDGE_REQUEST_SCHEMA), ("driver_root", str(a.HERE)),
                ("current_driver_root", str(ROOT)), ("word64_driver_root", str(ROOT)),
                ("source_root", str(HERE)), ("budgets", {**a.BUDGETS, "wall_seconds": 21}),
                ("budgets", {**a.BUDGETS, "CPU_seconds": 11}),
                ("budgets", {**a.BUDGETS, "cleanup_seconds": 4})):
            with self.subTest(key=key, replacement=replacement), self.assertRaises(ValueError):
                b.validate_request({**value, key: replacement}, ROOT)
        with self.assertRaises(ValueError):
            b.validate_request({**value, "caller_image": "/tmp/unadmitted.bin"}, ROOT)

    def test_each_digest_requires_explicit_lowercase_sha256(self):
        value = request()
        for key in b.binding_fields():
            for replacement in (None, True, "A" * 64, "0" * 63, "z" * 64):
                with self.subTest(key=key, replacement=replacement), self.assertRaises(ValueError):
                    b.validate_request({**value, key: replacement}, ROOT)

    def test_target_full_width_extent_preserves_original_maximum(self):
        value = request()
        for key, replacement in (("target_image_bytes", True), ("target_image_bytes", 255),
                ("target_image_bytes", a.LIMIT - 383), ("target_image_bytes", 1 << 64),
                ("target_entry_offset", True), ("target_entry_offset", 255),
                ("target_entry_offset", 500), ("target_entry_offset", 1 << 32)):
            with self.subTest(key=key, replacement=replacement), self.assertRaises(ValueError):
                b.validate_request({**value, key: replacement}, ROOT)
        b.validate_request({**value, "target_image_bytes": a.LIMIT - 384,
                            "target_entry_offset": a.LIMIT - 397}, ROOT)

    def test_noncontext_cannot_admit_caller_targets(self):
        with self.assertRaises(ValueError):
            b.prepare(object(), Path("/unused"), "1" * 64, Path("/unused"), "2" * 64)
        with self.assertRaises(ValueError):
            b.admit_bridge(object(), Path("/unused"), "3" * 64,
                Path("/unused"), "1" * 64, Path("/unused"), "2" * 64)

    def test_target_handoff_rejects_origin_substitution_before_owner_claim(self):
        # Deliberately incomplete protocol fixture: the observer must never
        # reach its owner. This is not a native compiler report or executable.
        value, target = request(), bytes(512)
        value["target_image_sha256"] = a.digest(target)
        abi = {"image_sha256": a.digest(target), "callable_offset": 256,
               "parameters": ["readbuf", "mutbuf", "mutbuf"], "returns": ["u32"],
               "effects": ["read", "write", "trap"]}
        keys = ("source_map_sha256", "driver_source_map_sha256", "word64_driver_source_map_sha256",
                "baseline_chain_report_sha256", "generations_report_sha256", "object_report_sha256",
                "object_source_metadata_sha256", "current_g3_selection_sha256")
        origin = {"schema": w.REPORT_SCHEMA, "status": w.STATUS,
            "source_root": str(ROOT), "driver_root": str(w.HERE),
            **{key: value[key] for key in keys},
            **{key: value["consumer_" + key] for key in
               ("source_sha256", "workspace_sha256", "partition_sha256", "selection_sha256")},
            "budgets_per_owned_process": dict(a.BUDGETS),
            "all_160_predecessor_calls_admitted": True, "complete_object_origin_products_admitted": True,
            "target_image_loaded": False, "target_image_executed": False,
            "classic_six_argument_entry_provided": False, "whole_product_native_complete": False,
            "ordinary_compiler_profile_changed": False, "linked_image_sha256": a.digest(target),
            "entry": abi, "child": {"result": {"entry": abi}}, "owner": {}}
        class RefuseOwnerObservation:
            def owner_completed(self, _value):
                raise AssertionError("a substituted handoff reached owner admission")
        alterations = [("schema", a.REPORT_SCHEMA), ("status", "HOLD"),
            ("driver_root", str(a.HERE)), ("source_root", str(HERE)),
            ("budgets_per_owned_process", {**a.BUDGETS, "CPU_seconds": 11}),
            ("all_160_predecessor_calls_admitted", False), ("complete_object_origin_products_admitted", False),
            ("target_image_loaded", True), ("target_image_executed", True),
            ("classic_six_argument_entry_provided", True), ("whole_product_native_complete", True),
            ("ordinary_compiler_profile_changed", True), ("linked_image_sha256", "2" * 64),
            *((key, "3" * 64) for key in (*keys, "source_sha256", "workspace_sha256",
                                         "partition_sha256", "selection_sha256"))]
        for key, replacement in alterations:
            bad = {**origin, key: replacement}
            raw = observer.canonical(bad)
            with self.subTest(key=key), self.assertRaises(ValueError):
                b.validate_target_origin({**value, "consumer_report_sha256": a.digest(raw)},
                                         raw, target, RefuseOwnerObservation())
        for key, replacement in (("callable_offset", 257), ("parameters", ["mutbuf"] * 3),
                ("returns", ["u64"]), ("effects", ["read", "trap"]), ("image_sha256", "4" * 64)):
            bad_abi = {**abi, key: replacement}
            raw = observer.canonical({**origin, "entry": bad_abi, "child": {"result": {"entry": bad_abi}}})
            with self.subTest(abi_key=key), self.assertRaises(ValueError):
                b.validate_target_origin({**value, "consumer_report_sha256": a.digest(raw)},
                                         raw, target, RefuseOwnerObservation())

    def test_closed_driver_inventory_and_custody(self):
        original = b.HERE
        try:
            for extra in ("ambient.py", "__pycache__/cached.pyc", "unexpected.txt"):
                with self.subTest(extra=extra), tempfile.TemporaryDirectory() as tmp, \
                        patch.object(b, "current", return_value=a):
                    b.HERE = Path(tmp)
                    for name in b.SOURCE_FILES:
                        (b.HERE / name).write_bytes((HERE / name).read_bytes())
                    raw, captures = b.snapshot(selection, observer)
                    self.assertEqual(set(a.document(raw)["files"]), set(b.SOURCE_FILES))
                    path = b.HERE / extra
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(b"extra")
                    with self.assertRaises(ValueError):
                        b.snapshot(selection, observer)
                    with self.assertRaises(ValueError):
                        captures[-1].recheck()
        finally:
            b.HERE = original

    def test_driver_missing_and_changed_bytes_are_rejected(self):
        original = b.HERE
        try:
            for mutation in ("missing", "changed", "symlink", "hardlink"):
                with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as tmp, \
                        patch.object(b, "current", return_value=a):
                    b.HERE = Path(tmp)
                    for name in b.SOURCE_FILES:
                        (b.HERE / name).write_bytes((HERE / name).read_bytes())
                    _raw, captures = b.snapshot(selection, observer)
                    path = b.HERE / "README.md"
                    if mutation == "changed":
                        path.write_bytes(path.read_bytes() + b"\n")
                    else:
                        path.unlink()
                        if mutation == "symlink":
                            path.symlink_to(HERE / "README.md")
                        elif mutation == "hardlink":
                            os.link(b.HERE / "word64_slot_bridge_admission.py", path)
                    with self.assertRaises(ValueError):
                        captures[-1].recheck()
                    if mutation != "changed":
                        with self.assertRaises(ValueError):
                            b.snapshot(selection, observer)
        finally:
            b.HERE = original

    def test_original_25_controls_and_all_child_bindings_required(self):
        # Protocol-only data: no machine image is loaded or claimed compiled.
        from experiments.hia_compiler_owners_modular import generate_slot_bridge as bridge
        from experiments.hia_compiler_owners_modular.run_source_slot_bridge import cases
        packet = struct.pack("<4Q", bridge.MAGIC, 1, 512, 256) + bytes(512)
        suite = cases(packet, bridge)
        self.assertEqual(len(suite), 25)
        self.assertEqual([name for name, _raw, _capacity, result in suite if result < 0xfffffffe],
                         ["selected_target", "exact_output_capacity"])
        value, raw = request(), observer.canonical(request())
        observed = {"schema": b.CHILD_SCHEMA, "status": b.STATUS, "request_sha256": a.digest(raw),
            **{key: value[key] for key in b.binding_fields()}, "error": None,
            "retained_inputs_unchanged": True, "target_image_loaded": False, "target_image_executed": False,
            "completed_native_calls": 25, "observations": [{}] * 25,
            "outcomes": [{"name": name, "result": result, "output_capacity": capacity}
                         for name, _raw, capacity, result in suite]}
        b.validate_child(observed, value, raw, suite)
        for key, replacement in (("completed_native_calls", 24), ("completed_native_calls", True),
                ("observations", [{}] * 24), ("outcomes", observed["outcomes"][:-1]),
                ("target_image_loaded", True), ("target_image_executed", True),
                ("retained_inputs_unchanged", False), ("schema", a.BRIDGE_CHILD_SCHEMA),
                ("status", "HOLD"), ("request_sha256", "2" * 64), ("error", {}),
                *((key, "3" * 64) for key in b.binding_fields())):
            with self.subTest(key=key), self.assertRaises(ValueError):
                b.validate_child({**observed, key: replacement}, value, raw, suite)
        with self.assertRaises(ValueError):
            b.reconcile_packer(Path("/unused"), {**observed, "completed_native_calls": 2}, value,
                raw, b"", b"", {}, suite, observer, selection, None)

    def test_native_case_loop_matches_original_without_relaxation(self):
        original = functions(a.HERE / "run_current_source_slot_bridge.py")["child"]
        actual = functions(HERE / "run_word64_source_slot_bridge.py")["child"]
        def loop(fn):
            return next(node for node in ast.walk(fn) if isinstance(node, ast.For)
                        and isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name)
                        and node.iter.func.id == "cases")
        self.assertEqual(ast.dump(loop(actual)), ast.dump(loop(original)))
        def limits(fn):
            return [ast.dump(node) for node in fn.body if isinstance(node, ast.Expr)
                    and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute)
                    and node.value.func.attr == "setrlimit"]
        self.assertEqual(limits(actual), limits(original))

    def test_physical_output_reconciliation_preserves_original_checks(self):
        original = functions(a.HERE / "current_consumer_admission.py")["reconcile_packer"]
        actual = functions(HERE / "word64_slot_bridge_admission.py")["reconcile_packer"]
        class Unqualify(ast.NodeTransformer):
            def visit_Attribute(self, node):
                node = self.generic_visit(node)
                if isinstance(node.value, ast.Name) and node.value.id == "a":
                    return ast.copy_location(ast.Name(id=node.attr, ctx=node.ctx), node)
                return node
        old_loop = next(node for node in original.body if isinstance(node, ast.For))
        new_loop = next(node for node in actual.body if isinstance(node, ast.For))
        self.assertEqual(ast.dump(Unqualify().visit(copy.deepcopy(new_loop))), ast.dump(old_loop))

    def test_actual_owner_receipt_and_process_command_are_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            actual = run_owned([sys.executable, "-I", "-B", "-c", "pass"], cwd=folder,
                env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
                stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw",
                receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
            self.assertTrue(observer.owner_completed(actual))
            a.bind_owner(folder, actual, observer, selection)
            with self.assertRaises(ValueError):
                a.bind_owner(folder, actual, observer, selection, command_tail=[
                    str(HERE / "run_word64_source_slot_bridge.py"), "--compiler-root", str(ROOT),
                    "--child", str(folder / "request.json"), "--request-sha256", "1" * 64])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
