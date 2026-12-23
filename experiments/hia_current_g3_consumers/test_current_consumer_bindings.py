#!/usr/bin/env python3
"""Source and custody controls; no synthetic HIA compilation success.

Run with isolated Python and --compiler-root pointing to an unchanged compiler.
The actual receipt control launches one empty Python child under original 20/3.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import importlib.util
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--compiler-root", type=Path, required=True)
ARGS = parser.parse_args()
ROOT = ARGS.compiler_root.resolve(strict=True)
if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
    raise ValueError("isolated source tests without bytecode writes required")
sys.path.insert(0, str(ROOT))
from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
from tools.hia_selfhost_process_owner import run_owned

a = types.ModuleType("_hia_current_g3_test_admission")
a.__file__ = str(HERE / "current_consumer_admission.py")
sys.modules[a.__name__] = a
exec(compile(Path(a.__file__).read_bytes(), a.__file__, "exec"), a.__dict__)

def consumer_request():
    return {"schema": a.REQUEST_SCHEMA, "source_root": str(ROOT), "driver_root": str(HERE),
        "entry": "f0", "namespace": "complete_source", "parts": 4, "budgets": dict(a.BUDGETS),
        **{key: "1" * 64 for key in a.BINDING_FIELDS}}

def bridge_request():
    return {"schema": a.BRIDGE_REQUEST_SCHEMA, "source_root": str(ROOT), "driver_root": str(HERE),
        "budgets": dict(a.BUDGETS), "target_image_bytes": 512, "target_entry_offset": 256,
        **{key: "2" * 64 for key in a.BRIDGE_BINDING_FIELDS}}

class CurrentConsumerBindings(unittest.TestCase):
    def test_closed_request_and_each_missing_binding(self):
        value = consumer_request()
        a.validate_request(value, ROOT)
        for key in value:
            with self.subTest(key=key):
                modified = dict(value)
                del modified[key]
                with self.assertRaises(ValueError):
                    a.validate_request(modified, ROOT)
        with self.assertRaises(ValueError):
            a.validate_request({**value, "ambient_image": "3" * 64}, ROOT)

    def test_request_original_budget_partition_and_source_root(self):
        value = consumer_request()
        for key, replacement in (("parts", True), ("parts", 0), ("parts", 65),
                ("namespace", "parent/path"), ("entry", "f1"), ("source_root", str(HERE)),
                ("driver_root", str(ROOT)), ("budgets", {**a.BUDGETS, "CPU_seconds": 11})):
            with self.subTest(key=key, replacement=replacement):
                with self.assertRaises(ValueError):
                    a.validate_request({**value, key: replacement}, ROOT)

    def test_each_digest_rejects_substitution(self):
        value = consumer_request()
        for key in a.BINDING_FIELDS:
            for invalid in (None, True, "1" * 63, "A" * 64, "g" * 64):
                with self.subTest(key=key, invalid=invalid), self.assertRaises(ValueError):
                    a.validate_request({**value, key: invalid}, ROOT)

    def test_bridge_closed_request_and_preceding_lineage(self):
        value = bridge_request()
        a.validate_bridge_request(value, ROOT)
        for key in value:
            with self.subTest(key=key):
                modified = dict(value)
                del modified[key]
                with self.assertRaises(ValueError):
                    a.validate_bridge_request(modified, ROOT)
        with self.assertRaises(ValueError):
            a.validate_bridge_request({**value, "development_compiler": "515c"}, ROOT)

    def test_bridge_rejects_untyped_or_outside_target(self):
        value = bridge_request()
        for key, replacement in (("target_image_bytes", True), ("target_image_bytes", 255),
                ("target_image_bytes", a.LIMIT), ("target_entry_offset", 255),
                ("target_entry_offset", 500), ("target_entry_offset", True),
                ("budgets", {**a.BUDGETS, "wall_seconds": 21})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                a.validate_bridge_request({**value, key: replacement}, ROOT)

    def test_duplicate_json_and_nonfinite_number_rejected(self):
        for raw in (b'{"status": "HOLD", "status": "PASS"}', b'{"count": NaN}',
                    b'{"nested": {"x": 1, "x": 2}}', b'{"count": Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                a.document(raw)

    def test_complete_consumer_count_and_target_unexecuted(self):
        request = consumer_request()
        raw = observer.canonical(request)
        value = {"schema": a.CHILD_SCHEMA, "status": a.STATUS, "error": None,
            "request_sha256": a.digest(raw), **{key: request[key] for key in a.BINDING_FIELDS},
            "retained_inputs_unchanged": True, "target_image_loaded": False,
            "target_image_executed": False, "completed_native_calls": 10, "observations": [{}] * 10}
        a.validate_child(value, request, raw, observer)
        for key, replacement in (("completed_native_calls", 9), ("completed_native_calls", True),
                ("target_image_loaded", True), ("target_image_executed", True), ("status", "HOLD"),
                ("retained_inputs_unchanged", False), ("generations_report_sha256", "9" * 64)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                a.validate_child({**value, key: replacement}, request, raw, observer)

    def test_all_25_packer_cases_cannot_be_reduced_to_acceptance(self):
        request = bridge_request()
        value = {"schema": a.BRIDGE_CHILD_SCHEMA, "status": a.BRIDGE_STATUS, "error": None,
            "retained_inputs_unchanged": True, "target_image_loaded": False, "target_image_executed": False,
            "completed_native_calls": 2, "observations": [{}] * 2, "outcomes": [],
            **{key: request[key] for key in a.BRIDGE_BINDING_FIELDS}}
        with self.assertRaises(ValueError):
            a.reconcile_packer(Path("/unused"), value, request, b"", b"", {}, [], observer, selection, None)

    def test_custody_rejects_semantically_equal_json_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "report.json"
            path.write_bytes(b'{"a":1}\n')
            kept = a.EvidenceTree(folder, selection)
            path.write_bytes(b'{ "a": 1 }\n')
            self.assertEqual(a.document(path.read_bytes()), {"a": 1})
            with self.assertRaises(ValueError):
                kept.recheck()

    def test_custody_rejects_missing_or_extra_file(self):
        for mutation in ("missing", "extra"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                path = folder / "immutable.bin"
                path.write_bytes(b"complete")
                kept = a.EvidenceTree(folder, selection)
                if mutation == "missing":
                    path.unlink()
                else:
                    (folder / "unadmitted.bin").write_bytes(b"extra")
                with self.assertRaises(ValueError):
                    kept.recheck()

    def test_custody_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "actual.bin"
            path.write_bytes(b"complete")
            (folder / "alias.bin").symlink_to(path)
            with self.assertRaises(ValueError):
                a.EvidenceTree(folder, selection)

    def test_driver_inventory_rejects_extra_python_and_cache(self):
        original_here = a.HERE
        try:
            for name in ("ambient.py", "__pycache__"):
                with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                    a.HERE = Path(tmp)
                    for source_name in a.DRIVER_FILES:
                        (a.HERE / source_name).write_bytes((HERE / source_name).read_bytes())
                    before, _captures = a.driver_snapshot(selection, observer)
                    self.assertEqual(set(a.document(before)["files"]), set(a.DRIVER_FILES))
                    if name == "__pycache__":
                        (a.HERE / name).mkdir()
                    else:
                        (a.HERE / name).write_bytes(b"# shadow\n")
                    with self.assertRaises(ValueError):
                        a.driver_snapshot(selection, observer)
        finally:
            a.HERE = original_here

    def test_noncontext_cannot_supply_unadmitted_images(self):
        with self.assertRaises(ValueError):
            a.check_context(types.SimpleNamespace(images={"object": b"caller native"}, recheck=lambda: None))

    def test_actual_owner_receipt_cannot_be_overridden_by_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            actual = run_owned([sys.executable, "-I", "-B", "-c", "pass"], cwd=folder,
                env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
                stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw",
                receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
            self.assertTrue(observer.owner_completed(actual))
            captures = a.bind_owner(folder, actual, observer, selection)
            self.assertEqual(len(captures), 3)
            modified = copy.deepcopy(actual)
            modified["cleanup"]["complete"] = False
            with self.assertRaises(ValueError):
                a.bind_owner(folder, modified, observer, selection)
            with self.assertRaises(ValueError):
                a.bind_owner(folder, actual, observer, selection, command_tail=[
                    "invented", "--compiler-root", str(ROOT), "--child",
                    str(folder / "request.json"), "--request-sha256", "1" * 64])
            request_path = folder / "owner.json.request.json"
            request_path.write_bytes(request_path.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                a.bind_owner(folder, actual, observer, selection)


    @contextmanager
    def scope_fixture(self):
        """Physical custody unit fixture, not a synthetic 160-call qualification."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            baseline, generations, origin = (root / name for name in ("baseline", "generations", "origin"))
            for folder in (baseline, generations, origin):
                folder.mkdir()
                (folder / "report.json").write_bytes(b'{"status":"unit-control"}\n')
            raw_path = baseline / "retained.bin"
            raw_path.write_bytes(b"original retained bytes")
            context = object.__new__(a.CurrentG3)
            context.root, context.baseline, context.generations = ROOT, baseline, generations
            context.baseline_sha, context.generations_sha = "1" * 64, "2" * 64
            context.pins, context.driver_pins = b"source-unit-control", b"driver-unit-control"
            context.corpus, context.selected = b"corpus-unit-control", b"selection-unit-control"
            context.images = {"selected.bin": b"immutable unit-control image"}
            context._bound_state = ("unit-control",)
            context.observer = observer
            for name in ("transport", "selection", "pipeline", "chain", "behavior"):
                setattr(context, name, selection)
            frozen = selection.capture_file(raw_path, 1024)
            tree = a.EvidenceTree(baseline, selection)
            context.captures = (frozen, tree)
            whole_checks = []
            def full_check(value):
                self.assertIs(value, context)
                whole_checks.append(None)
                for item in value.captures:
                    item.recheck()
            with patch.object(a.CurrentG3, "recheck", full_check):
                yield context, origin, raw_path, tree, whole_checks

    def scoped_origin(self, context, origin, calls):
        def original(value, folder, expected_sha):
            self.assertIs(value, context)
            calls.append((folder, expected_sha))
            capture = selection.capture_file(folder / "report.json", 4096)
            if expected_sha != a.digest(capture.raw):
                raise ValueError("UNKNOWN or changed original origin")
            return b"original admitted immutable image", {"parameters": ["readbuf"], "nested": {"count": 1}}, \
                (context, capture, a.EvidenceTree(folder, selection))
        return original

    def test_scope_reuses_original_admission_but_copies_abi_and_handoff(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            calls = []
            with patch.object(a, "admit_consumer", self.scoped_origin(context, origin, calls)):
                with a.prepare_admission(context) as scope:
                    sha = a.digest((origin / "report.json").read_bytes())
                    first = a.admit_current_origin(context, origin, sha, scope)
                    first[1]["nested"]["count"] = 99
                    handoff = a.admission_handoff(context, scope)
                    handoff["selected.bin"] = b"caller replacement"
                    second = a.admit_current_origin(context, origin, sha, scope)
                    self.assertEqual(second[1]["nested"]["count"], 1)
                    self.assertEqual(a.admission_handoff(context, scope)["selected.bin"], context.images["selected.bin"])
                    self.assertIs(first[0], second[0])
                    self.assertEqual(len(calls), 1)
                    self.assertIs(a.admission_selection(context, scope).capture_file(raw_path, 1024), context.captures[0])
                self.assertEqual(len(whole), 2)

    def test_scope_cache_hit_rejects_changed_original_bytes(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            calls = []
            with patch.object(a, "admit_consumer", self.scoped_origin(context, origin, calls)):
                with self.assertRaises(ValueError):
                    with a.prepare_admission(context) as scope:
                        sha = a.digest((origin / "report.json").read_bytes())
                        a.admit_current_origin(context, origin, sha, scope)
                        (origin / "report.json").write_bytes(b'{"status":"changed"}\n')
                        a.admit_current_origin(context, origin, sha, scope)
            self.assertEqual(len(calls), 1)
            self.assertFalse(hasattr(context, "_preparation_admission"))

    def test_scope_equal_bytes_new_inode_rejected_before_reuse(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            with self.assertRaises(ValueError):
                with a.prepare_admission(context) as scope:
                    reader = a.admission_selection(context, scope)
                    reader.capture_file(raw_path, 1024)
                    replacement = raw_path.with_name("replacement.bin")
                    replacement.write_bytes(raw_path.read_bytes())
                    os.replace(replacement, raw_path)
                    reader.capture_file(raw_path, 1024)

    def test_scope_unknown_original_is_not_cached_or_promoted(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            calls = []
            with patch.object(a, "admit_consumer", self.scoped_origin(context, origin, calls)):
                with a.prepare_admission(context) as scope:
                    for _ in range(2):
                        with self.assertRaisesRegex(ValueError, "UNKNOWN"):
                            a.admit_current_origin(context, origin, "9" * 64, scope)
                    self.assertEqual(scope.origins, {})
                self.assertEqual(len(calls), 2)

    def test_scope_changed_origin_identity_cannot_be_rebound_by_new_hash(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            calls = []
            with patch.object(a, "admit_consumer", self.scoped_origin(context, origin, calls)):
                with self.assertRaises(ValueError):
                    with a.prepare_admission(context) as scope:
                        path = origin / "report.json"
                        a.admit_current_origin(context, origin, a.digest(path.read_bytes()), scope)
                        path.write_bytes(b'{"status":"new self-consistent origin"}\n')
                        a.admit_current_origin(context, origin, a.digest(path.read_bytes()), scope)
            self.assertEqual(len(calls), 2)

    def test_scope_does_not_transfer_authority_to_another_context_or_request(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            calls = []
            with patch.object(a, "admit_consumer", self.scoped_origin(context, origin, calls)):
                sha = a.digest((origin / "report.json").read_bytes())
                with a.prepare_admission(context) as scope:
                    a.admit_current_origin(context, origin, sha, scope)
                    foreign = object.__new__(a.CurrentG3)
                    foreign.__dict__.update(context.__dict__)
                    with self.assertRaises(ValueError):
                        a.admit_current_origin(foreign, origin, sha, scope)
                with a.prepare_admission(context) as other:
                    a.admit_current_origin(context, origin, sha, other)
                self.assertEqual(len(calls), 2)

    def test_scope_context_module_and_capture_replacements_refused(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            with a.prepare_admission(context) as scope:
                for name in ("observer", "transport", "selection", "pipeline", "chain", "behavior",
                             "root", "baseline", "generations", "pins", "captures", "_bound_state"):
                    with self.subTest(name=name):
                        old = getattr(context, name)
                        setattr(context, name, object())
                        with self.assertRaises(ValueError):
                            a.check_context(context, admission=scope)
                        setattr(context, name, old)
                images = context.images
                context.images = dict(images)
                with self.assertRaises(ValueError):
                    a.check_context(context, admission=scope)
                context.images = images

    def test_scope_mutable_tree_table_or_equal_row_replacement_refused(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            with a.prepare_admission(context) as scope:
                files = tree.files
                tree.files = dict(files)
                with self.assertRaises(ValueError):
                    a.check_context(context, admission=scope)
                tree.files = files
                name = next(iter(files));row = files[name]
                files[name] = tuple(list(row))
                with self.assertRaises(ValueError):
                    a.check_context(context, admission=scope)
                files[name] = row
                files["invented.bin"] = row
                with self.assertRaises(ValueError):
                    a.check_context(context, admission=scope)
                del files["invented.bin"]

    def test_scope_source_module_registration_and_implementation_refused(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            with a.prepare_admission(context) as scope:
                with patch.dict(sys.modules, {observer.__name__: types.ModuleType(observer.__name__)}):
                    with self.assertRaises(ValueError):
                        a.check_context(context, admission=scope)
                with patch.object(observer, "__name__", "different_source_module"):
                    with self.assertRaises(ValueError):
                        a.check_context(context, admission=scope)
                with patch.object(observer, "__file__", "/unadmitted/source.py"):
                    with self.assertRaises(ValueError):
                        a.check_context(context, admission=scope)
                with patch.object(selection, "capture_file", lambda *args: None):
                    with self.assertRaises(ValueError):
                        a.check_context(context, admission=scope)
                with patch.object(a, "admit_consumer", lambda *args: None):
                    with self.assertRaises(ValueError):
                        a.check_context(context, admission=scope)

    def test_scope_unknown_capture_refused_without_invoking_its_recheck(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            with a.prepare_admission(context) as scope:
                with self.assertRaisesRegex(ValueError, "UNKNOWN"):
                    scope.retain((types.SimpleNamespace(recheck=lambda: self.fail("untrusted recheck")),))

    def test_scope_current_byte_bound_and_exact_type_not_bypassed(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            with a.prepare_admission(context) as scope:
                reader = a.admission_selection(context, scope)
                for bound in (True, -1, 1):
                    with self.subTest(bound=bound), self.assertRaises(ValueError):
                        reader.capture_file(raw_path, bound)

    def test_scope_no_nested_unentered_closed_or_serialized_authority(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            token = a.prepare_admission(context)
            with self.assertRaises(ValueError):
                a.check_context(context, admission=token)
            with token:
                with self.assertRaises(ValueError):
                    with a.prepare_admission(context):
                        self.fail("nested scope admitted")
                with self.assertRaises(ValueError):
                    a.check_context(context, admission=types.SimpleNamespace(state="active", context=context))
            with self.assertRaises(ValueError):
                a.check_context(context, admission=token)
            with self.assertRaises(ValueError):
                with token:
                    self.fail("closed scope reused")

    def test_scope_owner_thread_cannot_change(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            with a.prepare_admission(context) as scope:
                results = []
                def foreign():
                    try:
                        a.check_context(context, admission=scope)
                    except ValueError:
                        results.append("refused")
                thread = threading.Thread(target=foreign)
                thread.start();thread.join(timeout=3)
                self.assertFalse(thread.is_alive())
                self.assertEqual(results, ["refused"])

    def test_scope_preserves_unscoped_full_rechecks(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            a.check_context(context);a.check_context(context)
            self.assertEqual(len(whole), 2)
            with a.prepare_admission(context) as scope:
                for _ in range(4):
                    a.check_context(context, admission=scope)
                self.assertEqual(len(whole), 3)
            self.assertEqual(len(whole), 4)
            a.check_context(context)
            self.assertEqual(len(whole), 5)

    def test_scope_exception_closes_and_still_rechecks_physical_inputs(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            with self.assertRaisesRegex(RuntimeError, "original failure"):
                with a.prepare_admission(context):
                    raise RuntimeError("original failure")
            self.assertEqual(len(whole), 2)
            self.assertFalse(hasattr(context, "_preparation_admission"))

    def test_package_close_failure_cannot_publish_prepared_result(self):
        with self.scope_fixture() as (context, origin, raw_path, tree, whole):
            spec = importlib.util.spec_from_file_location("_preparation_package_control",
                ROOT / "experiments/hia_current_mcp_package/package_admission.py")
            module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            def changed(*args):
                raw_path.write_bytes(b"changed before prepare returns")
                return {"must_not_escape": True}
            escaped = []
            with patch.object(module, "current", return_value=a), patch.object(module, "_prepare", changed):
                with self.assertRaises(ValueError):
                    escaped.append(module.prepare(context, origin, "1" * 64))
            self.assertEqual(escaped, [])
            self.assertFalse(hasattr(context, "_preparation_admission"))


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CurrentConsumerBindings))
    if result.skipped or result.expectedFailures or result.unexpectedSuccesses:
        raise SystemExit("all source controls must actually execute")
    raise SystemExit(0 if result.wasSuccessful() else 1)

