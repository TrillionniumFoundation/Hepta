"""Boundary controls for the explicit Core/reference source view."""
from __future__ import annotations
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import types
import unittest
from unittest.mock import patch

from tools import hia_core_reference_source as subject
from tools import run_hia_unittest_gate as original_gate

ROOT = Path(__file__).resolve().parents[1]


class CoreReferenceSourceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-core-reference-controls-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.source = self.base / "physical"
        self.source.mkdir(mode=0o700)
        with subject.Tree(ROOT) as root:
            self.history = root.read(subject.HISTORY)[0]
            self.current = root.read(subject.PROOF)[0]
        with subject.Tree(self.source) as tree:
            tree.write(subject.HISTORY, self.history, 0o644)
            tree.write(subject.PROOF, self.current, 0o644)
            tree.write("independent/executable", b"all original bytes\0\xfe\n", 0o755)
            tree.write("independent/data.json", b'{"value":1}\n', 0o644)

    def physical(self):
        tree = subject.Tree(self.source)
        self.addCleanup(tree.close)
        return tree

    def state(self, tree):
        expected = {}
        for name in tree.names():
            raw, mode, _ = tree.read(name)
            expected[name] = {
                "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
                "mode": "100755" if mode == 0o755 else "100644",
            }
        return subject.inventory(tree, expected)

    def private(self):
        path = self.base / "reviewed"
        path.mkdir(mode=0o700)
        tree = subject.Tree(path)
        self.addCleanup(tree.close)
        return tree

    def test_exact_complete_inverse_preserves_current_24_and_two_new_methods(self):
        tree = self.physical()
        before = self.state(tree)
        reviewed, relation = subject.projection(tree)
        subject.require_pin(reviewed, subject.PRIOR_PIN, "prior")
        self.assertEqual(subject.physical_proof_ids(self.current).__len__(), 24)
        self.assertTrue(relation["complete_inverse_and_forward_replay_verified"])
        self.assertFalse(relation["physical_capture_rewritten"])
        self.assertFalse(relation["prior_projection_is_physical_source"])
        self.assertFalse(relation["whole_native_stack_qualified"])
        self.assertEqual(self.state(tree), before)
        self.assertEqual(tree.read(subject.PROOF)[0], self.current)

    def test_current_source_one_byte_change_and_unknown_extension_are_refused(self):
        path = self.source / subject.PROOF
        for raw in (self.current[:-1] + bytes([self.current[-1] ^ 1]), self.current + b"\n"):
            with self.subTest(size=len(raw)):
                path.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "complete source identity"):
                    subject.projection(self.physical())
        path.write_bytes(self.current)

    def test_preprojected_source_is_not_accepted_as_current(self):
        tree = self.physical()
        reviewed, _ = subject.projection(tree)
        (self.source / subject.PROOF).write_bytes(reviewed)
        with self.assertRaisesRegex(ValueError, "complete source identity"):
            subject.projection(tree)

    def test_history_full_pin_precedes_any_execution(self):
        path = self.source / subject.HISTORY
        path.write_bytes(self.history + b"\nraise RuntimeError('must never execute')\n")
        with self.assertRaisesRegex(ValueError, "complete source identity"):
            subject.projection(self.physical())

    def test_projection_refuses_changed_source_file_mode(self):
        os.chmod(self.source / subject.PROOF, 0o600)
        with self.assertRaisesRegex(ValueError, "proof caller mode"):
            subject.projection(self.physical())

    def test_complete_private_copy_preserves_all_other_bytes_modes_and_source_identity(self):
        source, private = self.physical(), self.private()
        before = self.state(source)
        reviewed, _ = subject.projection(source)
        subject.copy_reviewed(source, private, before, reviewed)
        complete = subject.view_inventory(private, before, reviewed)
        self.assertEqual(sorted(complete), source.names())
        self.assertEqual(self.state(source), before)
        for name in before:
            expected = reviewed if name == subject.PROOF else source.read(name)[0]
            self.assertEqual(private.read(name)[0], expected)
            self.assertEqual(private.read(name)[1], source.read(name)[1])
            self.assertNotEqual(private.read(name)[2]["st_ino"], source.read(name)[2]["st_ino"])
        self.assertEqual(private.read("independent/executable")[1], 0o755)

    def test_complete_private_set_refuses_omission_and_unregistered_addition(self):
        source, private = self.physical(), self.private()
        before = self.state(source)
        reviewed, _ = subject.projection(source)
        subject.copy_reviewed(source, private, before, reviewed)
        private.write("extra.txt", b"unregistered", 0o644)
        with self.assertRaisesRegex(ValueError, "namespace"):
            subject.view_inventory(private, before, reviewed)
        (private.root / "extra.txt").unlink()
        (private.root / "independent/data.json").unlink()
        with self.assertRaisesRegex(ValueError, "namespace"):
            subject.view_inventory(private, before, reviewed)

    def test_private_bytes_and_modes_are_reread_in_full(self):
        source, private = self.physical(), self.private()
        before = self.state(source)
        reviewed, _ = subject.projection(source)
        subject.copy_reviewed(source, private, before, reviewed)
        path = private.root / "independent/executable"
        original = path.read_bytes()
        path.write_bytes(original[:-2] + b"X\n")
        with self.assertRaisesRegex(ValueError, "bytes or mode"):
            subject.view_inventory(private, before, reviewed)
        path.write_bytes(original)
        path.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "bytes or mode"):
            subject.view_inventory(private, before, reviewed)

    def test_physical_change_between_capture_and_copy_is_refused(self):
        source, private = self.physical(), self.private()
        before = self.state(source)
        reviewed, _ = subject.projection(source)
        (self.source / "independent/executable").write_bytes(b"changed but still regular")
        with self.assertRaisesRegex(ValueError, "physical source changed"):
            subject.copy_reviewed(source, private, before, reviewed)

    def test_leaf_symlink_and_hardlink_are_refused_without_following(self):
        source = self.physical()
        real = self.source / "independent/data.json"
        target = self.base / "external"
        target.write_bytes(b"do not follow")
        expected = target.read_bytes()
        real.unlink()
        real.symlink_to(target)
        with self.assertRaises(OSError):
            source.read("independent/data.json")
        real.unlink()
        os.link(target, real)
        with self.assertRaisesRegex(ValueError, "ordinary file"):
            source.read("independent/data.json")
        self.assertEqual(target.read_bytes(), expected)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX FIFO required")
    def test_fifo_leaf_is_rejected_after_nonblocking_open(self):
        source = self.physical()
        path = self.source / "fifo"
        os.mkfifo(path, 0o600)
        with self.assertRaisesRegex(ValueError, "ordinary file"):
            source.read("fifo")

    def test_symlink_root_and_parent_are_refused(self):
        alias = self.base / "alias"
        alias.symlink_to(self.source, target_is_directory=True)
        with self.assertRaises(OSError):
            subject.Tree(alias)
        inside = self.source / "alias"
        inside.symlink_to(self.source / "independent", target_is_directory=True)
        with self.assertRaises(OSError):
            self.physical().read("alias/data.json")

    def test_real_parent_swap_cannot_redirect_held_read(self):
        source = self.physical()
        parent = self.source / "independent"
        moved = self.source / "independent-held"
        external = self.base / "external-directory"
        external.mkdir()
        (external / "data.json").write_bytes(b"untrusted replacement")
        original_read = os.read
        seen = []
        def change(fd, size):
            if not seen:
                parent.rename(moved)
                parent.symlink_to(external, target_is_directory=True)
            raw = original_read(fd, size)
            seen.append(raw)
            return raw
        try:
            with patch.object(subject.os, "read", side_effect=change):
                with self.assertRaisesRegex(ValueError, "parent changed"):
                    source.read("independent/data.json")
            self.assertEqual(seen[0], b'{"value":1}\n')
            self.assertEqual((external / "data.json").read_bytes(), b"untrusted replacement")
        finally:
            if parent.is_symlink():
                parent.unlink()
            if moved.exists():
                moved.rename(parent)

    def test_real_root_swap_is_refused_by_held_ancestor_fence(self):
        source = self.physical()
        old = self.base / "physical-held"
        self.source.rename(old)
        self.source.symlink_to(old, target_is_directory=True)
        try:
            with self.assertRaisesRegex(ValueError, "ancestor was replaced"):
                source.read("independent/data.json")
        finally:
            self.source.unlink()
            old.rename(self.source)

    def test_private_parent_alias_cannot_write_to_external_directory(self):
        private = self.private()
        external = self.base / "write-target"
        external.mkdir(mode=0o751)
        (private.root / "unsafe").symlink_to(external, target_is_directory=True)
        with self.assertRaises(OSError):
            private.write("unsafe/new-file", b"must not be published", 0o644)
        self.assertEqual(list(external.iterdir()), [])
        self.assertEqual(stat.S_IMODE(external.stat().st_mode), 0o751)

    def test_relative_name_traversal_and_duplicate_separators_are_refused(self):
        for value in ("../a", "/a", "a//b", "a/./b", "a/../b", "a\\b", ""):
            with self.subTest(name=value):
                with self.assertRaises(ValueError):
                    subject.parts(value)

    def test_complete_core_body_and_all_197_selectors_are_fixed(self):
        text = (ROOT / ".github/workflows/hia-core.yml").read_text()
        start = text.index("      - name: Core source and independent reference controls\n")
        end = text.index("\n      - name:", start + 1)
        step = text[start:end]
        first = step.index("          import unittest\n")
        last = step.rindex("\n          PY")
        body = "\n".join(line[10:] if line.startswith("          ") else line
                         for line in step[first:last + 1].split("\n")).encode()
        names = subject.check_core_body(body)
        self.assertEqual(len(names), 197)
        self.assertIn("tests.test_hia_delivery_source9_history", names)
        self.assertNotIn("tests.test_hia_agent_native_proof_contract", names)
        for changed in (body + b"\n", body.replace(b"expected > 0", b"expected >= 0")):
            with self.assertRaisesRegex(ValueError, "complete source identity"):
                subject.check_core_body(changed)

    def test_exact_original_command_is_required_and_no_scope_can_execute_arbitrary_argv(self):
        self.assertEqual(subject.validate_original_command("core", ["--", "python", "-B", "-"]),
                         ["python", "-B", "-"])
        inspect = ["--", "python", "-B", subject.GATE, *subject.INSPECT_SELECTORS]
        self.assertEqual(subject.validate_original_command("inspect", inspect), inspect[1:])
        self.assertIsNone(subject.validate_original_command("proof-focused", []))
        for scope, command in (("core", ["python", "-B", "-"]), ("core", ["--", "python", "-c", "pass"]),
                               ("inspect", inspect + ["tests.test_unregistered"]),
                               ("proof-focused", inspect)):
            with self.subTest(scope=scope, command=command):
                with self.assertRaises(ValueError):
                    subject.validate_original_command(scope, command)

    def test_source_selector_names_resolve_to_existing_original_classes_and_methods(self):
        import ast
        for selector in subject.FOCUSED_SELECTORS:
            components = selector.split(".")
            path = ROOT / ("/".join(components[:2]) + ".py")
            module = ast.parse(path.read_bytes(), filename=str(path))
            if len(components) > 2:
                classes = [node for node in module.body
                           if isinstance(node, ast.ClassDef) and node.name == components[2]]
                self.assertEqual(len(classes), 1, selector)
                if len(components) > 3:
                    self.assertEqual(sum(isinstance(node, ast.FunctionDef) and node.name == components[3]
                                         for node in classes[0].body), 1, selector)


class CoreReferenceExecutionObservationTests(unittest.TestCase):
    def invoke_original(self, suite, *, expected=None, force_zero=False):
        subject.require_pin((ROOT / subject.GATE).read_bytes(), subject.GATE_PIN, subject.GATE)
        stream = io.StringIO()
        def invoke():
            passed = original_gate.run_suite(suite, stream=stream)
            raise SystemExit(0 if force_zero or passed else 1)
        result = subject.audited_execute(
            invoke, (original_gate.run_suite.__code__,), expected_ids=expected)
        result["captured_stderr"] = stream.getvalue()
        return result

    def test_original_gate_executes_every_method_in_order_and_restores_runner(self):
        class Pair(unittest.TestCase):
            def test_a(self):
                self.assertEqual(3 + 4, 7)
            def test_b(self):
                self.assertTrue(True)
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Pair)
        ids = subject.suite_ids(suite)
        before = unittest.TextTestRunner.run
        result = self.invoke_original(suite, expected=ids)
        self.assertTrue(result["passed"], result)
        self.assertEqual(result["observations"][0]["actual_test_ids"], ids)
        self.assertEqual(result["observations"][0]["planned_test_ids"], ids)
        self.assertIs(unittest.TextTestRunner.run, before)
        self.assertIn("Ran 2 tests", result["captured_stderr"])

    def test_skip_is_retained_as_anomaly_even_if_original_success_flag_is_true(self):
        class Case(unittest.TestCase):
            @unittest.skip("real diagnostic skip")
            def test_skipped(self):
                raise AssertionError("must not run")
        result = self.invoke_original(unittest.defaultTestLoader.loadTestsFromTestCase(Case), force_zero=True)
        self.assertFalse(result["passed"])
        row = result["observations"][0]
        self.assertEqual(row["skipped"], 1)
        self.assertTrue(row["original_was_successful"])
        self.assertFalse(row["complete_anomaly_free"])

    def test_class_setup_failure_keeps_missing_methods_and_complete_error(self):
        class Case(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                raise ValueError("original fixture refusal")
            def test_a(self):
                pass
            def test_b(self):
                pass
        result = self.invoke_original(unittest.defaultTestLoader.loadTestsFromTestCase(Case), force_zero=True)
        self.assertFalse(result["passed"])
        row = result["observations"][0]
        self.assertEqual(len(row["planned_test_ids"]), 2)
        self.assertEqual(row["actual_test_ids"], [])
        self.assertEqual(row["errors"], 1)
        self.assertIn("original fixture refusal", result["captured_stderr"])

    def test_changed_planned_method_inventory_is_refused_before_test_execution(self):
        calls = []
        class Case(unittest.TestCase):
            def test_a(self):
                calls.append("called")
        result = self.invoke_original(unittest.defaultTestLoader.loadTestsFromTestCase(Case),
                                      expected=["unregistered.case"])
        self.assertFalse(result["passed"])
        self.assertEqual(calls, [])
        self.assertEqual(result["error"]["type"], "ValueError")

    def test_nested_original_test_runners_are_not_mistaken_for_the_selected_suite(self):
        class Inner(unittest.TestCase):
            def test_inner(self):
                self.assertEqual("kept", "kept")
        class Outer(unittest.TestCase):
            def test_outer(self):
                result = unittest.TextTestRunner(stream=io.StringIO()).run(
                    unittest.defaultTestLoader.loadTestsFromTestCase(Inner))
                self.assertTrue(result.wasSuccessful())
        result = self.invoke_original(unittest.defaultTestLoader.loadTestsFromTestCase(Outer))
        self.assertTrue(result["passed"], result)
        self.assertEqual(len(result["observations"]), 1)
        self.assertEqual(len(result["observations"][0]["actual_test_ids"]), 1)

    def test_failed_assertion_and_expected_failure_are_never_reference_passes(self):
        class Failed(unittest.TestCase):
            def test_a(self):
                self.assertEqual(1, 2)
        class Expected(unittest.TestCase):
            @unittest.expectedFailure
            def test_a(self):
                self.assertEqual(1, 2)
        for case, key in ((Failed, "failures"), (Expected, "expected_failures")):
            with self.subTest(case=case.__name__):
                result = self.invoke_original(unittest.defaultTestLoader.loadTestsFromTestCase(case),
                                              force_zero=True)
                self.assertFalse(result["passed"])
                self.assertEqual(result["observations"][0][key], 1)


class CoreBootstrapReferenceSourceTests(unittest.TestCase):
    def setUp(self):
        CoreReferenceSourceTests.setUp(self)
        with subject.Tree(ROOT) as root, subject.Tree(self.source) as target:
            for name in (subject.ENGINE, *subject.BOOTSTRAP_PROOF_SOURCE_RELATIONS):
                raw, mode, _ = root.read(name)
                target.write(name, raw, mode)

    def physical(self):
        return CoreReferenceSourceTests.physical(self)

    def state(self, tree):
        return CoreReferenceSourceTests.state(self, tree)

    def private(self):
        return CoreReferenceSourceTests.private(self)

    def test_complete_pair_inverse_keeps_exact_reviewed_endpoints_not_deeper_393(self):
        tree = self.physical()
        before = self.state(tree)
        values, review = subject.bootstrap_projection(tree)
        self.assertEqual(set(values), set(subject.BOOTSTRAP_PROOF_SOURCE_RELATIONS))
        for name, raw in values.items():
            row = subject.BOOTSTRAP_PROOF_SOURCE_RELATIONS[name]
            subject.require_pin(raw, (row["old_bytes"], row["old_sha256"]), name)
        self.assertEqual(len(values["tools/qualify_hia_service_bootstrap_callers.py"]), 27399)
        self.assertFalse(review["deeper_original393_qualifier_projection_applied"])
        self.assertFalse(review["physical_capture_rewritten"])
        self.assertFalse(review["prior_projection_is_physical_source"])
        self.assertEqual(self.state(tree), before)

    def test_changed_complete_inverse_engine_is_refused_before_execution(self):
        path = self.source / subject.ENGINE
        path.write_bytes(path.read_bytes() + b"\nraise RuntimeError('never execute')\n")
        with self.assertRaisesRegex(ValueError, "complete source identity"):
            subject.bootstrap_projection(self.physical())

    def test_either_changed_current_endpoint_refuses_the_whole_pair(self):
        tree = self.physical()
        for name in subject.BOOTSTRAP_PROOF_SOURCE_RELATIONS:
            path = self.source / name
            raw = path.read_bytes()
            try:
                path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
                with self.assertRaisesRegex(ValueError, "complete source identity"):
                    subject.bootstrap_projection(tree)
            finally:
                path.write_bytes(raw)

    def test_missing_or_already_projected_peer_cannot_claim_current_pair(self):
        tree = self.physical()
        values, _ = subject.bootstrap_projection(tree)
        name = "tools/read_hia_service_bootstrap.py"
        path = self.source / name
        current = path.read_bytes()
        path.unlink()
        try:
            with self.assertRaises(FileNotFoundError):
                subject.bootstrap_projection(tree)
        finally:
            path.write_bytes(current)
            path.chmod(0o644)
        path.write_bytes(values[name])
        with self.assertRaisesRegex(ValueError, "complete source identity"):
            subject.bootstrap_projection(tree)

    def test_fixed_pair_metadata_cannot_be_resigned_or_mutated(self):
        from copy import deepcopy
        changed = deepcopy(subject.BOOTSTRAP_PROOF_SOURCE_RELATIONS)
        first = next(iter(changed.values()))
        first["hunks"][0]["new_offset"] += 1
        with patch.object(subject, "BOOTSTRAP_PROOF_SOURCE_RELATIONS", changed):
            with self.assertRaisesRegex(ValueError, "fixed source relations"):
                subject.bootstrap_projection(self.physical())

    def test_pair_cannot_omit_add_or_modify_an_extra_projected_file(self):
        values, _ = subject.bootstrap_projection(self.physical())
        one = dict(values)
        one.pop(next(iter(one)))
        extra = {**values, "unregistered.py": b"unregistered"}
        changed = dict(values)
        name = next(iter(changed))
        changed[name] += b"\n"
        for candidate in (one, extra, changed):
            with self.subTest(paths=sorted(candidate)):
                with self.assertRaises(ValueError):
                    subject.supplemental_values(candidate)

    def test_complete_private_copy_has_exact_three_projections_and_unchanged_rest(self):
        source, private = self.physical(), self.private()
        before = self.state(source)
        proof, _ = subject.projection(source)
        values, _ = subject.bootstrap_projection(source)
        subject.copy_reviewed(source, private, before, proof, supplemental=values)
        subject.view_inventory(private, before, proof, supplemental=values)
        for name in before:
            raw = private.read(name)[0]
            expected = proof if name == subject.PROOF else values.get(name, source.read(name)[0])
            self.assertEqual(raw, expected)
        self.assertEqual(self.state(source), before)
        with self.assertRaisesRegex(ValueError, "bytes or mode"):
            subject.view_inventory(private, before, proof)

    def test_current_proof_counterexamples_and_producer_reader_stay_physical(self):
        tree = self.physical()
        before = self.state(tree)
        subject.projection(tree)
        _, review = subject.bootstrap_projection(tree)
        ids = subject.physical_proof_ids(tree.read(subject.PROOF)[0])
        self.assertEqual(len(ids), 24)
        self.assertTrue(any(value.endswith("test_cached_checker_selection_cannot_be_substituted") for value in ids))
        self.assertTrue(any(value.endswith("test_cached_checker_requires_its_original_native_selection") for value in ids))
        for record in review["files"]:
            self.assertEqual(subject.pin(tree.read(record["path"])[0]), record["physical_current"])
            self.assertNotEqual(record["physical_current"], record["complete_reviewed_predecessor"])
        self.assertEqual(self.state(tree), before)


if __name__ == "__main__":
    unittest.main()
