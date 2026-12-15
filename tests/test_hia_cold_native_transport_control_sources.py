"""Source-domain regression controls; these do not execute or qualify CT36."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from tools import read_hia_cold_native_transport_controls as reader


class ColdNativeTransportControlSourceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.native = "examples/native-policy.hepta"
        self.hosted = {"tools/hia_selfhost_contract.py", "tools/original-observer.py",
                       "hepta/original.py"}
        self.python = {"hepta/original.py", "hepta/nested/current.py"}
        self.expected = (self.hosted | self.python | {self.native}
                         | {"docs/HIA_SELFHOST_CORE_SUPPORT.json"}
                         | set(reader.SOURCE_INPUTS) | set(reader.NEW_INPUTS))
        for name in self.expected:
            self.write(name, (name + "\n").encode())
        self.declaration = (
            'CONTRACT_PATH = "docs/HIA_SELFHOST_CORE_SUPPORT.json"\n'
            'HOSTED = ("tools/hia_selfhost_contract.py", "hepta/original.py")\n'
            'SOURCE_FILES = (*HOSTED, "tools/original-observer.py")\n')
        self.write("tools/hia_selfhost_contract.py", self.declaration.encode())
        self.contract = {"source_identity": {"files": {
            self.native: hashlib.sha256((self.root / self.native).read_bytes()).hexdigest()}}}
        self.write("docs/HIA_SELFHOST_CORE_SUPPORT.json",
                   json.dumps(self.contract).encode())
        self.report = self.report_for(self.expected)

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def report_for(self, names):
        before = {name: reader.pin((self.root / name).read_bytes()) for name in names}
        return {"source_before": before, "source_after": dict(before), "source_stable": True}

    def test_complete_native_hosted_and_current_python_domains(self):
        capture = reader.Captures()
        names, contract = reader.read_sources(capture, self.report, root=self.root)
        self.assertEqual(names, self.expected)
        self.assertEqual(contract, self.contract)
        self.assertIn(self.native, names)
        self.assertIn("tools/original-observer.py", names)
        self.assertIn("hepta/nested/current.py", names)
        capture.unchanged()

    def test_missing_native_contract_member_is_rejected(self):
        report = self.report_for(self.expected - {self.native})
        with self.assertRaisesRegex(ValueError, "complete current source"):
            reader.read_sources(reader.Captures(), report, root=self.root)

    def test_extra_self_signed_input_is_rejected(self):
        self.write("unreviewed-extra.txt", b"extra")
        report = self.report_for(self.expected | {"unreviewed-extra.txt"})
        with self.assertRaisesRegex(ValueError, "complete current source"):
            reader.read_sources(reader.Captures(), report, root=self.root)

    def test_matching_report_pin_cannot_replace_native_contract_identity(self):
        self.write(self.native, b"changed native source")
        report = self.report_for(self.expected)
        with self.assertRaisesRegex(ValueError, "official current source identity"):
            reader.read_sources(reader.Captures(), report, root=self.root)

    def test_before_after_source_map_mismatch_is_rejected(self):
        self.report["source_after"] = dict(self.report["source_after"])
        self.report["source_after"].pop("tools/original-observer.py")
        with self.assertRaisesRegex(ValueError, "complete current source"):
            reader.read_sources(reader.Captures(), self.report, root=self.root)

    def test_complete_captured_hosted_bytes_are_rechecked(self):
        capture = reader.Captures()
        reader.read_sources(capture, self.report, root=self.root)
        self.write("tools/original-observer.py", b"changed original observer")
        with self.assertRaisesRegex(ValueError, "terminal raw changed"):
            capture.unchanged()

    def test_terminal_python_inventory_addition_is_detected(self):
        capture = reader.Captures()
        names, contract = reader.read_sources(capture, self.report, root=self.root)
        self.write("hepta/new-unrecorded.py", b"new source")
        self.assertNotEqual(reader.source_inventory(capture, contract, root=self.root), names)

    def test_literal_inventory_does_not_execute_source(self):
        marker = self.root / "must-not-exist"
        changed = self.declaration.replace(
            'SOURCE_FILES = (*HOSTED, "tools/original-observer.py")',
            'SOURCE_FILES = (__import__("pathlib").Path(' + repr(str(marker))
            + ').write_text("executed"),)')
        self.write("tools/hia_selfhost_contract.py", changed.encode())
        with self.assertRaisesRegex(ValueError, "literal source path"):
            reader.source_inventory(reader.Captures(), self.contract, root=self.root)
        self.assertFalse(marker.exists())

    def test_ambiguous_cyclic_and_escaping_declarations_are_rejected(self):
        for replacement, message in (
                ('SOURCE_FILES = (*SOURCE_FILES,)', "cyclic"),
                ('SOURCE_FILES = ("../escape",)', "canonical child"),
                ('SOURCE_FILES = (*MISSING,)', "one literal"),
                ('SOURCE_FILES = (*HOSTED,)\nSOURCE_FILES = (*HOSTED,)', "one literal"),
                ('SOURCE_FILES = ("hepta/original.py",)', "bind itself")):
            with self.subTest(replacement=replacement):
                changed = self.declaration.replace(
                    'SOURCE_FILES = (*HOSTED, "tools/original-observer.py")', replacement)
                self.write("tools/hia_selfhost_contract.py", changed.encode())
                with self.assertRaisesRegex(ValueError, message):
                    reader.source_inventory(reader.Captures(), self.contract, root=self.root)


class ColdNativeObserverSourceSuccessorTests(unittest.TestCase):
    """Complete source relations only; no native image or CT36 is executed."""
    @classmethod
    def setUpClass(cls):
        from tools import hia_cold_native_transport_evidence as evidence
        cls.evidence = evidence
        cls.repo = Path(__file__).resolve().parents[1]
        cls.gates = json.loads((cls.repo / "tests/fixtures/cold_native_transport_original_gates_v3.json").read_bytes())

    def current_sources(self):
        evidence = self.evidence
        result = {}
        for name in evidence.OBSERVER_FRAME_SOURCE_NAMES:
            raw = (self.repo / name).read_bytes()
            if name == evidence.OBSERVER_CUSTODY_SOURCE_NAME:
                row = next(row for row in self.gates["original_observers"] if row["path"] == name)
                tail = row["selection_tail"].encode()
                self.assertTrue(raw.endswith(tail))
                raw = raw[:-len(tail)]
            result[name] = raw
        return result

    def test_current_complete_source_profile_retains_original44_and_actual_pins(self):
        evidence = self.evidence
        capture = evidence.Captures()
        plan, methods, record = evidence.observer_source_profile(self.repo, capture)
        self.assertEqual(plan, self.gates)
        self.assertEqual(len(plan["original_method_ids"]), 44)
        self.assertEqual(len(methods), 47)
        self.assertEqual([name for name in methods if name in plan["original_method_ids"]],
                         plan["original_method_ids"])
        self.assertEqual(record["additional_method_ids"], evidence.OBSERVER_ADDITIONAL_IDS)
        self.assertFalse(record["past_results_are_current_qualification"])
        for name, raw in self.current_sources().items():
            self.assertEqual(record["source_relations"][name]["current"], evidence.data_pin(raw))
            self.assertTrue(record["source_relations"][name]["whole_inverse_and_forward_verified"])
        self.assertTrue(record["original_execute_functions_unchanged"])
        self.assertTrue(record["selection_tails_unchanged"])
        capture.unchanged()

    def test_native_inverse_retains_complete_execute_custody_and_wire_source(self):
        evidence = self.evidence
        name = evidence.OBSERVER_CUSTODY_SOURCE_NAME
        current = self.current_sources()[name]
        prior = evidence._frame_observer_predecessor(name, current)
        self.assertEqual(evidence.data_pin(prior), evidence.OBSERVER_CUSTODY_SUCCESSOR["current"])
        self.assertEqual(evidence._frame_observer_predecessor(name, prior), prior)
        row = next(row for row in self.gates["original_observers"] if row["path"] == name)
        execute = row["execute_source"].encode()
        self.assertEqual(current.count(execute), 1)
        self.assertEqual(prior.count(execute), 1)
        self.assertEqual(evidence.data_pin(execute), row["execute"])
        self.assertEqual(evidence.CLEANUP_SECONDS, 3)
        original = evidence.restore_observer_source(name, current, row["before"])
        self.assertEqual(evidence.data_pin(original), row["before"])
        # Six declared edits retain every byte outside their complete segments.
        self.assertEqual(len(evidence.OBSERVER_FRAME_SUCCESSORS[name]["splices"]), 6)

    def test_all_fourteen_existing_test_bodies_remain_exact_and_seven_are_additional(self):
        import ast
        evidence = self.evidence
        name = "tests/test_hia_selfhost_native_observer.py"
        raw = self.current_sources()[name]
        prior = evidence._frame_observer_predecessor(name, raw)
        self.assertEqual(evidence.data_pin(prior), evidence.OBSERVER_SUCCESSORS[name]["current"])
        def methods(source):
            text = source.decode()
            parsed = ast.parse(text)
            return {(group.name, method.name): ast.get_source_segment(text, method)
                    for group in parsed.body if isinstance(group, ast.ClassDef)
                    for method in group.body if isinstance(method, ast.FunctionDef)
                    and method.name.startswith("test_")}
        before, after = methods(prior), methods(raw)
        self.assertEqual(len(before), 14)
        self.assertEqual({name: after[name] for name in before}, before)
        added = set(after) - set(before)
        self.assertEqual(len(added), 7)
        self.assertEqual({group for group, method in added}, {"NativeObserverFrameSourceTests"})
        original = evidence.restore_observer_source(name, raw, self.gates["original_tests"][name])
        self.assertEqual(evidence.data_pin(original), self.gates["original_tests"][name])

    def test_changed_complete_current_files_are_refused(self):
        evidence = self.evidence
        for name, raw in self.current_sources().items():
            variants = [raw + b"\n", raw[:-1]]
            for at in (0, len(raw) // 2, len(raw) - 1):
                variants.append(raw[:at] + bytes((raw[at] ^ 1,)) + raw[at + 1:])
            for index, changed in enumerate(variants):
                with self.subTest(path=name, variant=index), self.assertRaisesRegex(
                        ValueError, "current whole-source authority"):
                    evidence._frame_observer_predecessor(name, changed)
            for changed in (bytearray(raw), raw.decode(), None):
                with self.subTest(path=name, kind=type(changed).__name__), self.assertRaisesRegex(
                        ValueError, "exact immutable bytes"):
                    evidence._frame_observer_predecessor(name, changed)

    def test_relation_metadata_and_splices_cannot_be_rebound(self):
        from copy import deepcopy
        from unittest.mock import patch
        evidence = self.evidence
        name, raw = next(iter(self.current_sources().items()))
        mutations = []
        changed = deepcopy(evidence.OBSERVER_FRAME_SUCCESSORS)
        changed[name]["current"]["sha256"] = "0" * 64
        mutations.append(changed)
        changed = deepcopy(evidence.OBSERVER_FRAME_SUCCESSORS)
        changed[name]["predecessor"]["bytes"] += 1
        mutations.append(changed)
        changed = deepcopy(evidence.OBSERVER_FRAME_SUCCESSORS)
        changed[name]["splices"][0]["new_offset"] += 1
        mutations.append(changed)
        changed = deepcopy(evidence.OBSERVER_FRAME_SUCCESSORS)
        changed.pop(name)
        mutations.append(changed)
        for index, changed in enumerate(mutations):
            with self.subTest(variant=index), patch.object(
                    evidence, "OBSERVER_FRAME_SUCCESSORS", changed), self.assertRaisesRegex(
                        ValueError, "fixed whole-source relation"):
                evidence._frame_observer_predecessor(name, raw)

    def test_wrong_original_authority_still_refuses_after_complete_inverse(self):
        evidence = self.evidence
        for name, raw in self.current_sources().items():
            expected = (next(row["before"] for row in self.gates["original_observers"]
                             if row["path"] == name)
                        if name == evidence.OBSERVER_CUSTODY_SOURCE_NAME
                        else self.gates["original_tests"][name])
            wrong = dict(expected, sha256="0" * 64)
            with self.subTest(path=name), self.assertRaisesRegex(
                    ValueError, "whole-source authority"):
                evidence.restore_observer_source(name, raw, wrong)



if __name__ == "__main__":
    unittest.main()
