"""Exact physical-to-reviewed proof bridge controls for the original Delivery9."""
import ast
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from tools import hia_agent_proof_source_history as caller
from tools import hia_current_source_generation as current
from tools import hia_delivery_source9_history as subject

ROOT = Path(__file__).resolve().parents[1]


def methods(raw):
    lines = raw.splitlines(keepends=True)
    cls = next(node for node in ast.parse(raw).body
               if isinstance(node, ast.ClassDef) and node.name == "ProofContractTests")
    return {node.name: b"".join(lines[
        min([node.lineno] + [dec.lineno for dec in node.decorator_list]) - 1:node.end_lineno])
        for node in cls.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


class DeliverySource9ProofCallerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = (ROOT / subject.FIXTURE).read_bytes()
        cls.relation = subject.relation(cls.frozen)
        _, history = current.prepare(ROOT, project_reader=True)
        names = sorted(set(cls.relation["files"]) |
                       {subject.SELF, subject.FIXTURE, subject.ENGINE, subject.PROOF_HISTORY})
        cls.prior, _, cls.review = subject.prepare(history, names)
        current.verify_unchanged(history)
        cls.sources = dict(history.captures)
        cls.modes = {name: row[1] for name, row in history._initial.items()}
        cls.physical = cls.sources[subject.PROOF_CALLER]
        cls.reviewed, _ = caller.predecessor(cls.physical)
        if subject.pin(cls.physical) != caller.CURRENT:
            raise AssertionError("these new controls require the actual additive physical caller")

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-delivery9-proof-control-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "source"
        self.root.mkdir()
        for name, raw in self.sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(self.modes[name])
        self.names = sorted(self.sources)
        self.serial = 0

    def history(self):
        return current.prepare(self.root, project_reader=True)[1]

    def view(self):
        self.serial += 1
        return current.original_source_view(
            self.root, self.root.parent / ("view-" + str(self.serial)), self.names,
            project_delivery_source9=True)

    def physical_group(self):
        return {name: self.sources[name] for name in self.relation["files"]}

    def test_complete_physical_reviewed_and_original_bindings_keep_all_24_caller_methods(self):
        before, after = methods(self.reviewed), methods(self.physical)
        self.assertEqual(len([name for name in before if name.startswith("test_")]), 22)
        self.assertEqual(len([name for name in after if name.startswith("test_")]), 24)
        self.assertEqual(set(after) - set(before), set(caller.ADDED_METHODS))
        for name, raw in before.items():
            self.assertEqual(after[name], raw, name)
        with self.view() as (view, record, held):
            review = record["delivery_source9_history"]
            self.assertEqual(review["complete_source_count"], 153)
            self.assertEqual(review["changed_source_count"], 49)
            self.assertEqual(review["original_method_count"], 9)
            self.assertEqual(review["physical_to_reviewed_source_count"], 1)
            self.assertEqual(set(review["physical_to_reviewed_relations"]), {subject.PROOF_CALLER})
            self.assertEqual(held.captures[subject.PROOF_CALLER], self.physical)
            self.assertEqual((self.root / subject.PROOF_CALLER).read_bytes(), self.physical)
            self.assertEqual((view / subject.PROOF_CALLER).read_bytes(), self.reviewed)
            self.assertEqual(review["complete_physical_sources"][subject.PROOF_CALLER]["sha256"],
                             caller.CURRENT["sha256"])
            self.assertEqual(review["complete_reviewed_current_sources"][subject.PROOF_CALLER],
                             self.relation["files"][subject.PROOF_CALLER]["new"])
            self.assertEqual(review["complete_retained_sources"][subject.PROOF_CALLER],
                             self.relation["files"][subject.PROOF_CALLER]["old"])
            self.assertEqual(review["complete_current_sources"],
                             review["complete_reviewed_current_sources"])
            self.assertEqual(len(record["materialized_projection_paths"]), 50)
            self.assertFalse(review["physical_capture_rewritten"])
            self.assertFalse(review["current_product_execution_qualified"])
            for name in subject.CONTROL_PATHS:
                self.assertEqual((view / name).read_bytes(), self.sources[name])
            self.assertEqual((self.root / subject.FIXTURE).read_bytes(), self.frozen)
        self.assertTrue(record["terminal_reread_identical"])
        self.assertEqual(record["complete_physical_sources"], record["actual_after"])

    def test_fixed_restore_group_still_refuses_unprojected_current_and_accepts_exact_reviewed_group(self):
        physical = self.physical_group()
        modes = {name: self.modes[name] for name in physical}
        with self.assertRaises(ValueError):
            subject.restore_group(physical, modes, self.frozen)
        history = self.history()
        reviewed, bridges = subject._reviewed_sources(history, physical, self.relation)
        self.assertEqual(physical, self.physical_group())
        self.assertEqual(reviewed[subject.PROOF_CALLER], self.reviewed)
        self.assertEqual(set(bridges), {subject.PROOF_CALLER})
        restored, value = subject.restore_group(reviewed, modes, self.frozen)
        self.assertEqual(restored, self.prior)
        self.assertEqual(value, self.relation)
        self.assertEqual(sum("relation" in row for row in value["files"].values()), 49)

    def test_exact_prebridge_group_keeps_the_original_no_bridge_path(self):
        physical = self.physical_group()
        physical[subject.PROOF_CALLER] = self.reviewed
        history = self.history()
        reviewed, bridges = subject._reviewed_sources(history, physical, self.relation)
        self.assertEqual(reviewed, physical)
        self.assertEqual(bridges, {})
        modes = {name: self.modes[name] for name in physical}
        self.assertEqual(subject.restore_group(reviewed, modes, self.frozen)[0], self.prior)

    def test_added_test_or_prior_byte_mutations_truncation_and_extra_source_are_refused(self):
        variants = [self.physical[:-1], self.physical + b"\n",
                    self.physical + caller.ADDITION, bytearray(self.physical)]
        for offset in (0, caller.INSERT_OFFSET, caller.INSERT_OFFSET + 300,
                       len(self.physical) - 1):
            raw = bytearray(self.physical)
            raw[offset] ^= 1
            variants.append(bytes(raw))
        for index, raw in enumerate(variants):
            physical = self.physical_group()
            physical[subject.PROOF_CALLER] = raw
            with self.subTest(index=index), self.assertRaises(ValueError):
                subject._reviewed_sources(self.history(), physical, self.relation)
        for kind in ("missing", "extra"):
            physical = self.physical_group()
            if kind == "missing":
                del physical[subject.PROOF_CALLER]
            else:
                physical["foreign.py"] = b"x"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                subject._reviewed_sources(self.history(), physical, self.relation)

    def test_fixed_helper_full_bytes_and_mode_are_required_before_the_bridge(self):
        path = self.root / subject.PROOF_HISTORY
        for raw in (self.sources[subject.PROOF_HISTORY] + b"\n",
                    self.sources[subject.PROOF_HISTORY][:-1]):
            path.write_bytes(raw)
            try:
                with self.assertRaises(ValueError):
                    subject.prepare(self.history(), self.names)
            finally:
                path.write_bytes(self.sources[subject.PROOF_HISTORY])
        path.chmod(0o600)
        try:
            with self.assertRaises(ValueError):
                subject.prepare(self.history(), self.names)
        finally:
            path.chmod(0o644)
        path.unlink()
        with self.assertRaises((OSError, ValueError)):
            subject.prepare(self.history(), self.names)

    def test_every_other_complete_source_still_uses_the_original_fixed_relation(self):
        physical = self.physical_group()
        modes = {name: self.modes[name] for name in physical}
        reviewed, _ = subject._reviewed_sources(self.history(), physical, self.relation)
        for name in reviewed:
            if name == subject.PROOF_CALLER:
                continue
            altered = dict(reviewed)
            altered[name] += b"\n"
            with self.subTest(path=name), self.assertRaises(ValueError):
                subject.restore_group(altered, modes, self.frozen)
        for mode in (0o600, 0o755, True):
            altered = dict(modes, **{subject.PROOF_CALLER: mode})
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                subject.restore_group(reviewed, altered, self.frozen)

    def test_late_physical_caller_and_helper_replacement_are_both_rejected(self):
        for name in (subject.PROOF_CALLER, subject.PROOF_HISTORY):
            path = self.root / name
            try:
                with self.subTest(path=name), self.assertRaises(ValueError):
                    with self.view():
                        path.write_bytes(self.sources[name] + b"\n")
            finally:
                path.write_bytes(self.sources[name])

    def test_late_projection_or_chain_report_mutation_is_rejected(self):
        for kind in ("view", "review", "capture"):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with self.view() as (view, record, held):
                    if kind == "view":
                        (view / subject.PROOF_CALLER).write_bytes(self.physical)
                    elif kind == "review":
                        record["delivery_source9_history"]["physical_to_reviewed_source_count"] = 0
                    else:
                        held.captures[subject.PROOF_CALLER] = self.reviewed


if __name__ == "__main__":
    unittest.main()
