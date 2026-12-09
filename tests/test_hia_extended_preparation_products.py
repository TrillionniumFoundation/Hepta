"""Strict host-only controls for the explicit 1918 preparation-product observer.

All fourteen original synthetic product-custody methods are selected with a
whole-AST inverse. The three endpoint fixtures are complete actual generated
bytes. These controls execute Git and descriptor readers, never an HIA producer.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
from types import ModuleType
import unittest
from unittest.mock import patch

from tools import capture_hia_native_extended_preparation_products as observer

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = "tests/test_hia_native_preparation_products.py"
ORIGINAL_PIN = (22037, "6de8498ace5906abf27fe6d32c6cd79ab08b60a3300f827bb2d39aadae4526a3")


def _fixture_native(name, default):
    selected = {observer.TABLE: ("table", observer.table_current),
                observer.POLICY: ("policy", observer.policy_current)}
    if name not in selected:
        return default
    role, verify = selected[name]
    raw = (ROOT / name).read_bytes()
    observer.current.require(observer.current.pin(raw) == observer.CURRENT[role]
                             and verify(raw) == raw, "complete extended native fixture differs")
    return raw


def _fixture_record(base, alias):
    alias.chmod(0o644)
    raw = (ROOT / observer.DEVELOPMENT_RECORD).read_bytes()
    observer.current.require(observer.record_current(raw) == raw,
                             "complete extended record fixture differs")
    target = base / observer.DEVELOPMENT_RECORD
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    target.chmod(0o644)


def _retained_capture_class():
    raw = (ROOT / ORIGINAL).read_bytes()
    observer.current.require(observer.current.pin(raw) == ORIGINAL_PIN,
                             "complete original product-control module differs")
    original = ast.parse(raw)
    selected = copy.deepcopy(original)
    dump = lambda node: ast.dump(node, include_attributes=False)
    replacements = (
        ("from tools import capture_hia_native_preparation_products as observer",
         "observer = _extended_observer"),
        ('raw = authority if name == observer.AUTHORITY else b"original synthetic source\\n"',
         'raw = _fixture_native(name, authority if name == observer.AUTHORITY else b"original synthetic source\\n")'),
        ("alias.chmod(0o644)", "_fixture_record(cls.base, alias)"),
    )
    for first, second in replacements:
        before, after = ast.parse(first).body[0], ast.parse(second).body[0]
        found = []
        for owner in ast.walk(selected):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    found.extend((values, index) for index, node in enumerate(values)
                                 if isinstance(node, ast.AST) and dump(node) == dump(before))
        observer.current.require(len(found) == 1, "extended fixture statement inventory differs")
        values, index = found[0]
        values[index] = copy.deepcopy(after)
    restored = copy.deepcopy(selected)
    for first, second in reversed(replacements):
        before, after = ast.parse(first).body[0], ast.parse(second).body[0]
        found = []
        for owner in ast.walk(restored):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    found.extend((values, index) for index, node in enumerate(values)
                                 if isinstance(node, ast.AST) and dump(node) == dump(after))
        observer.current.require(len(found) == 1, "extended fixture inverse inventory differs")
        values, index = found[0]
        values[index] = copy.deepcopy(before)
    observer.current.require(dump(restored) == dump(original),
                             "complete original product-control AST inverse differs")
    selected = observer.current.replace_constants(selected, (
        (1910, 1918, 2), (1912, 1920, 1),
        ("inline-read-guarded-word-c2-v1", observer.current.PROFILE, 1),
    ))
    module = ModuleType("tools._extended_product_control_observer")
    observer.selected_scope(vars(module))
    namespace = {
        "__name__": "tests._extended_retained_product_controls_1918",
        "__file__": str(ROOT / ORIGINAL), "__package__": "tests",
        "_extended_observer": module,
        "_fixture_native": _fixture_native, "_fixture_record": _fixture_record,
    }
    exec(compile(ast.fix_missing_locations(selected), str(ROOT / ORIGINAL), "exec"), namespace)
    cls = namespace["PreparationProductCaptureTests"]
    methods = [name for name in vars(cls) if name.startswith("test_")]
    observer.current.require(len(methods) == 14, "all fourteen original product controls required")
    return cls


ExtendedPreparationProductCaptureTests = _retained_capture_class()


class ExtendedDevelopmentRecordTests(unittest.TestCase):
    # Reuse the real temporary Git and descriptor fixture, not a source resolver.
    setUpClass = classmethod(ExtendedPreparationProductCaptureTests.setUpClass.__func__)
    tearDownClass = classmethod(ExtendedPreparationProductCaptureTests.tearDownClass.__func__)
    setUp = ExtendedPreparationProductCaptureTests.setUp
    write_inputs = ExtendedPreparationProductCaptureTests.write_inputs
    save_before = ExtendedPreparationProductCaptureTests.save_before
    save_preparation = ExtendedPreparationProductCaptureTests.save_preparation
    actual_pins = ExtendedPreparationProductCaptureTests.actual_pins
    ready = ExtendedPreparationProductCaptureTests.ready
    save_after = ExtendedPreparationProductCaptureTests.save_after
    capture = ExtendedPreparationProductCaptureTests.capture

    def commit_record_before(self, raw):
        (self.source / observer.DEVELOPMENT_RECORD).write_bytes(raw)
        subprocess.run(["/usr/bin/git", "add", observer.DEVELOPMENT_RECORD],
                       cwd=self.source, check=True)
        subprocess.run(["/usr/bin/git", "-c", "user.name=HIA fixture",
                        "-c", "user.email=hia-fixture@example.invalid",
                        "commit", "-q", "-m", "extended record fixture"],
                       cwd=self.source, check=True)
        self.head = subprocess.check_output(
            ["/usr/bin/git", "rev-parse", "HEAD"], cwd=self.source).decode().strip()
        self.tree = subprocess.check_output(
            ["/usr/bin/git", "rev-parse", "HEAD^{tree}"], cwd=self.source).decode().strip()
        for key in ("source_before", "source_after"):
            self.input_report[key].update(head=self.head, tree=self.tree)
        self.prep_report["base_commit"] = self.head
        self.write_inputs()
        self.save_preparation()

    def test_complete_record_inverse_is_exact_old_domain_plus_seven(self):
        raw = (self.source / observer.DEVELOPMENT_RECORD).read_bytes()
        old = observer.record_predecessor(raw)
        self.assertEqual(observer.current.pin(old), observer.PREVIOUS["record"])
        self.assertEqual(observer.record_current(old), raw)
        self.assertEqual(observer.retained.record_current(old), old)
        before, after = json.loads(old), json.loads(raw)
        self.assertEqual({k for k in before if before[k] != after[k]},
                         {"table_bytes", "table_sha256", "source_sha256", "sources"})
        self.assertEqual({k for k in before["sources"] if before["sources"][k] != after["sources"][k]},
                         {"runtime_files", "native_source_authority"})
        for name in ("runtime_files", "native_source_authority"):
            a, b = before["sources"][name], after["sources"][name]
            if name == "native_source_authority":
                a, b = a["paths"], b["paths"]
            self.assertEqual(b, sorted([*a, *observer.current.ADDITIONS]))
            self.assertEqual(len(b) - len(a), 7)

    def test_each_missing_current_member_is_rejected(self):
        value = json.loads((self.source / observer.DEVELOPMENT_RECORD).read_bytes())
        for name in observer.current.ADDITIONS:
            for domain in ("runtime_files", "native_source_authority"):
                changed = copy.deepcopy(value)
                paths = changed["sources"][domain]
                if domain == "native_source_authority":
                    paths = paths["paths"]
                paths.remove(name)
                with self.subTest(path=name, domain=domain), self.assertRaises(ValueError):
                    observer.record_predecessor(observer.prior._encoded(changed))

    def test_extra_duplicate_wrong_order_and_wrong_identity_are_rejected(self):
        value = json.loads((self.source / observer.DEVELOPMENT_RECORD).read_bytes())
        cases = []
        changed = copy.deepcopy(value)
        changed["sources"]["runtime_files"].append("tools/unreviewed-native.S")
        cases.append(changed)
        changed = copy.deepcopy(value)
        changed["sources"]["native_source_authority"]["paths"].append(
            observer.current.ADDITIONS[0])
        cases.append(changed)
        changed = copy.deepcopy(value)
        changed["sources"]["native_source_authority"]["paths"].reverse()
        cases.append(changed)
        changed = copy.deepcopy(value)
        changed["sources"]["native_source_authority"]["schema"] += ".unknown"
        cases.append(changed)
        changed = copy.deepcopy(value)
        changed["table_path"] = observer.POLICY
        cases.append(changed)
        for number, changed in enumerate(cases):
            with self.subTest(case=number), self.assertRaises(ValueError):
                observer.record_predecessor(observer.prior._encoded(changed))

    def test_complete_table_and_policy_inverse_preserves_every_byte(self):
        for role, path, verify, transition in (
            ("table", observer.TABLE, observer.table_current, observer._table_transition),
            ("policy", observer.POLICY, observer.policy_current, observer._policy_transition),
        ):
            raw = (self.source / path).read_bytes()
            old = transition(raw, observer.CURRENT, observer.PREVIOUS)
            with self.subTest(role=role):
                self.assertEqual(observer.current.pin(old), observer.PREVIOUS[role])
                self.assertEqual(transition(old, observer.PREVIOUS, observer.CURRENT), raw)
                self.assertEqual(verify(old), raw)
                self.assertEqual(verify(raw), raw)
            for bad in (raw[:-1], raw + b"\n", raw[:17] + bytes([raw[17] ^ 1]) + raw[18:], bytearray(raw)):
                with self.subTest(role=role, bad_type=type(bad).__name__), self.assertRaises(ValueError):
                    verify(bad)

    def test_old_1911_observer_remains_independent_and_refuses_current_record(self):
        before = {name: value for name, value in vars(observer.retained).items()
                  if name in ("PREVIOUS", "CURRENT", "DEVELOPMENT_RECORD", "TABLE", "POLICY")}
        old = observer.retained.selected_scope()
        new = observer.selected_scope()
        self.assertEqual(old["PROFILE"], "inline-read-guarded-word-c2-service-1911")
        self.assertEqual(new["PROFILE"], observer.current.AUTHORITY_PROFILE)
        self.assertEqual(old["AUTHORITY_PIN"], dict(zip(("bytes", "sha256"), observer.current.PRIOR_AUTHORITY_PIN)))
        self.assertEqual(new["AUTHORITY_PIN"], dict(zip(("bytes", "sha256"), observer.current.AUTHORITY_PIN)))
        self.assertEqual(before, {name: getattr(observer.retained, name) for name in before})
        raw = (self.source / observer.DEVELOPMENT_RECORD).read_bytes()
        with self.assertRaises(ValueError):
            observer.retained.record_current(raw)

    def test_complete_capture_has_1920_pins_and_false_execution_authority(self):
        self.ready()
        result = self.capture()
        record, = result["development_records"]
        self.assertTrue(record["matches_native_bytes"])
        self.assertFalse(record["native_authority_member"] or record["producer_rerun"] or record["changed"])
        self.assertEqual(set(record["native_relation"]), {observer.TABLE, observer.POLICY})
        observed = json.loads((self.output / "observed-source-pins.json").read_bytes())
        self.assertEqual(len(observed), 1920)
        self.assertNotIn(observer.DEVELOPMENT_RECORD, observed)
        for flag in ("whole_cold_qualified", "whole_native_delivery_qualified",
                     "production_authority_granted", "producer_rerun"):
            self.assertIs(result[flag], False)
        self.assertEqual(set(result["extended_worker_endpoint_relations"]),
                         {observer.TABLE, observer.POLICY})
        for relation in result["extended_worker_endpoint_relations"].values():
            self.assertIs(relation["complete_endpoint_relation_verified"], True)
            self.assertIs(relation["native_or_cold_qualification"], False)

    def test_changed_record_replays_from_actual_complete_git_before(self):
        raw = (self.source / observer.DEVELOPMENT_RECORD).read_bytes()
        old = observer.record_predecessor(raw)
        self.commit_record_before(old)
        (self.source / observer.DEVELOPMENT_RECORD).write_bytes(raw)
        self.ready()
        result = self.capture()
        record = next(row for row in result["files"] if row["path"] == observer.DEVELOPMENT_RECORD)
        self.assertEqual(record["kind"], "development_record")
        self.assertTrue(record["changed"] and record["matches_native_bytes"])
        self.assertEqual(record["before"], observer.prior.pin(old))
        self.assertEqual(record["git_before"]["git_blob"],
                         hashlib.sha1(b"blob " + str(len(old)).encode() + b"\0" + old).hexdigest())
        self.assertEqual((self.output / record["member"]).read_bytes(), raw)

    def test_unreviewed_git_before_is_rejected_with_current_observed_record(self):
        raw = (self.source / observer.DEVELOPMENT_RECORD).read_bytes()
        self.commit_record_before(raw + b"\n")
        (self.source / observer.DEVELOPMENT_RECORD).write_bytes(raw)
        self.ready()
        with self.assertRaises(ValueError):
            self.capture()
        self.assertFalse(self.output.exists())

    def test_complete_record_must_match_actual_table_and_policy(self):
        self.ready()
        for name in (observer.POLICY, observer.TABLE):
            path = self.source / name
            raw = path.read_bytes()
            path.write_bytes(raw + b"unreviewed native mutation")
            self.save_after()
            with self.subTest(path=name), self.assertRaisesRegex(ValueError, "actual native table or policy"):
                self.capture()
            path.write_bytes(raw)
        self.assertFalse(self.output.exists())

    def test_record_symlink_and_hardlink_are_rejected(self):
        self.ready()
        path = self.source / observer.DEVELOPMENT_RECORD
        raw = path.read_bytes()
        outside = self.root / "extended-record-outside"
        outside.write_bytes(raw)
        path.unlink()
        path.symlink_to(outside)
        with self.assertRaises(ValueError):
            self.capture()
        path.unlink()
        os.link(outside, path)
        with self.assertRaises(ValueError):
            self.capture()
        self.assertFalse(self.output.exists())

    def test_record_terminal_byte_drift_is_rejected(self):
        self.ready()
        original = observer.prior.SourceTree.read
        changed = False
        def replace(reader, name, maximum=observer.prior.MAXIMUM_SOURCE_BYTES):
            nonlocal changed
            value = original(reader, name, maximum)
            if reader.source == self.source and name == observer.DEVELOPMENT_RECORD and not changed:
                changed = True
                (self.source / name).write_bytes(value[0] + b"\n")
            return value
        with patch.object(observer.prior.SourceTree, "read", replace):
            with self.assertRaisesRegex(ValueError, "Worker development record changed during"):
                self.capture()
        self.assertTrue(changed)
        self.assertFalse(self.output.exists())

    def test_record_terminal_mode_drift_is_rejected(self):
        self.ready()
        original = observer.prior.SourceTree.read
        changed = False
        def replace(reader, name, maximum=observer.prior.MAXIMUM_SOURCE_BYTES):
            nonlocal changed
            value = original(reader, name, maximum)
            if reader.source == self.source and name == observer.DEVELOPMENT_RECORD and not changed:
                changed = True
                (self.source / name).chmod(0o755)
            return value
        with patch.object(observer.prior.SourceTree, "read", replace):
            with self.assertRaisesRegex(ValueError, "Worker development record changed during"):
                self.capture()
        self.assertTrue(changed)
        self.assertFalse(self.output.exists())

    def test_native_table_terminal_byte_drift_is_rejected(self):
        self.ready()
        original = observer.prior.SourceTree.read
        count = 0
        def replace(reader, name, maximum=observer.prior.MAXIMUM_SOURCE_BYTES):
            nonlocal count
            value = original(reader, name, maximum)
            if reader.source == self.source and name == observer.TABLE:
                count += 1
                if count == 3:
                    (self.source / name).write_bytes(value[0] + b"\n")
            return value
        with patch.object(observer.prior.SourceTree, "read", replace):
            with self.assertRaises(ValueError):
                self.capture()
        self.assertGreaterEqual(count, 3)
        self.assertFalse(self.output.exists())

    def test_native_policy_inode_replacement_is_rejected(self):
        self.ready()
        original = observer.prior.SourceTree.read
        count = 0
        def replace(reader, name, maximum=observer.prior.MAXIMUM_SOURCE_BYTES):
            nonlocal count
            value = original(reader, name, maximum)
            if reader.source == self.source and name == observer.POLICY:
                count += 1
                if count == 3:
                    path = self.source / name
                    replacement = path.with_name(path.name + ".replacement")
                    replacement.write_bytes(value[0])
                    replacement.chmod(0o644)
                    replacement.replace(path)
            return value
        with patch.object(observer.prior.SourceTree, "read", replace):
            with self.assertRaises(ValueError):
                self.capture()
        self.assertGreaterEqual(count, 3)
        self.assertFalse(self.output.exists())

    def test_initial_mode_only_change_remains_an_observed_change(self):
        self.ready()
        (self.source / observer.DEVELOPMENT_RECORD).chmod(0o755)
        result = self.capture()
        record = next(row for row in result["files"] if row["path"] == observer.DEVELOPMENT_RECORD)
        self.assertFalse(record["changed"])
        self.assertTrue(record["mode_changed"])
        self.assertEqual(record["git_mode"], "100755")

    def test_partial_unknown_product_is_diagnostic_without_endpoint_authority(self):
        self.ready()
        path = self.source / observer.TABLE
        path.write_bytes(path.read_bytes() + b"partial author output")
        self.save_after()
        self.prep_report["passed"] = False
        self.save_preparation()
        result = self.capture()
        self.assertEqual(result["status"], "partial")
        self.assertFalse(result["complete_preparation_snapshot"])
        self.assertFalse(result["extended_worker_endpoint_relations"][observer.TABLE]
                         ["complete_endpoint_relation_verified"])
        for flag in ("whole_cold_qualified", "whole_native_delivery_qualified",
                     "production_authority_granted", "producer_rerun"):
            self.assertIs(result[flag], False)

    def test_retained_reader_and_profile_full_body_drift_is_rejected(self):
        for module in (observer.retained, observer.current):
            original = Path(module.__file__).read_bytes()
            fake = self.root / ("changed-" + Path(module.__file__).name)
            fake.write_bytes(original + b"\n")
            with self.subTest(module=module.__name__), patch.object(module, "__file__", str(fake)):
                with self.assertRaises(ValueError):
                    observer.selected_scope()


if __name__ == "__main__":
    unittest.main()
