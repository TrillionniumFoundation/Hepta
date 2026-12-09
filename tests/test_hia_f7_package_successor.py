"""F7 source-only controls never impersonate an actual native contract run."""
from copy import deepcopy
import ast
import json
from pathlib import Path
import unittest

from tests import hia_current_caller_input_profile as caller
from tools import hia_audit_package_successor as audit
from tools import hia_f7_package_successor as f7
from tools.generate_hia_f7_package_successor import relation

ROOT = Path(__file__).resolve().parents[1]


class F7PackageSuccessorTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_bytes()

    def test_complete_named_source_inverses_and_forward_replays_are_exact(self):
        selected = f7.source_profile(self.read)
        self.assertEqual(set(selected["source_relations"]), set(f7.PREVIOUS_SOURCES))
        self.assertEqual(len(selected["source_relations"]), 10)
        for name, row in selected["source_relations"].items():
            with self.subTest(path=name):
                raw = self.read(name)
                previous = f7.roundtrip(raw, row)
                self.assertEqual(f7.pin(previous), f7.PREVIOUS_SOURCES[name])
                self.assertEqual(audit.project(previous, row, reverse=False), raw)

    def test_original_v1_helper_profile_and_domain_are_retained_without_repinning(self):
        selected = f7.source_profile(self.read)
        for name, expected in f7.IMMUTABLE_V1.items():
            self.assertEqual(f7.pin(self.read(name)), expected)
        retained_read = f7.retained_v1_reader(self.read, selected=selected)
        old = audit.profile(retained_read)
        self.assertEqual(len(old["additional_sdist_support"]), 12)
        self.assertEqual(old["unchanged_native_contract"], f7.PREVIOUS_CONTRACT)
        self.assertEqual(f7.pin(retained_read(f7.CONTRACT)), f7.PREVIOUS_CONTRACT)
        prior = audit.manifest_predecessor(retained_read(f7.MANIFEST), retained_read)
        self.assertEqual(f7.pin(prior), old["manifest_relation"]["before"])

    def test_all_original_assertion_ast_nodes_survive_the_two_test_reader_changes(self):
        selected = f7.source_profile(self.read)
        def assertions(raw):
            return [ast.dump(node, include_attributes=False) for node in ast.walk(ast.parse(raw))
                    if isinstance(node, ast.Assert) or isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute) and node.func.attr.startswith("assert")]
        for name in ("tests/test_hia_audit_package_successor.py", "tests/test_hia_borrowed_u64_ndu.py"):
            with self.subTest(path=name):
                current = self.read(name)
                old = f7.roundtrip(current, selected["source_relations"][name])
                self.assertEqual(assertions(old), assertions(current))

    def test_exact_manifest_and_source_inventory_include_every_added_file_once(self):
        selected = f7.source_profile(self.read)
        from tools.hia_selfhost_contract import SOURCE_FILES
        raw = self.read(f7.MANIFEST)
        previous = f7.roundtrip(raw, selected["source_relations"][f7.MANIFEST])
        self.assertEqual(raw, previous + b"".join(
            ("include " + name + "\n").encode() for name in f7.ADDITIONAL_SUPPORT))
        self.assertEqual(len(f7.ADDITIONAL_SUPPORT), 12)
        for name in f7.ADDITIONAL_SUPPORT:
            self.assertEqual(raw.decode().splitlines().count("include " + name), 1)
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertTrue((ROOT / name).is_file(), name)

    def test_historical_view_does_not_rewrite_any_physical_capture(self):
        capture = caller.Capture(ROOT)
        selected = f7.source_profile(capture.read)
        retained_read = f7.retained_v1_reader(capture.read, selected=selected)
        snapshot = dict(capture.rows)
        self.assertNotEqual(retained_read(f7.MANIFEST), capture.rows[f7.MANIFEST][0])
        self.assertEqual(capture.rows, snapshot)
        self.assertEqual(capture.rows[f7.MANIFEST][0], self.read(f7.MANIFEST))
        self.assertEqual(capture.rows[f7.CONTRACT][0], self.read(f7.CONTRACT))
        capture.verify()

    def test_current_package_entry_requires_actual_native_contract_evidence(self):
        capture = caller.Capture(ROOT)
        selected = f7.source_profile(capture.read)
        if selected["status"] == "pending_native_contract":
            with self.assertRaisesRegex(ValueError, "pending actual native-produced"):
                f7.profile(capture.read)
            with self.assertRaisesRegex(ValueError, "pending actual native-produced"):
                caller.profile(capture, current_package=True)
            self.assertIsNone(selected["contract_relation"])
        else:
            self.assertEqual(f7.profile(capture.read), selected)
            value = caller.profile(capture, current_package=True)
            self.assertEqual(value["current_manifest"], f7.pin(self.read(f7.MANIFEST)))
            self.assertFalse(value["f7_package_input_successor"]["physical_capture_rewritten"])
        capture.verify()

    def test_unknown_source_helper_profile_authority_or_evidence_is_refused(self):
        selected = f7.source_profile(self.read)
        paths = {f7.SELF, f7.PROFILE, f7.EVIDENCE, f7.AUTHORITY,
                 *f7.IMMUTABLE_V1, *f7.PREVIOUS_SOURCES, *selected["added_source_pins"]}
        for changed in sorted(paths):
            def read(name):
                raw = self.read(name)
                return raw + b"\n" if name == changed else raw
            with self.subTest(path=changed), self.assertRaises(ValueError):
                f7.source_profile(read)

    def test_old_contract_or_another_native_source_change_cannot_claim_f7_successor(self):
        selected = f7.source_profile(self.read)
        previous = f7.retained_v1_reader(self.read, selected=selected)(f7.CONTRACT)
        with self.assertRaises(ValueError):
            f7.validate_contract_successor(previous, previous)
        changed = json.loads(previous)
        changed["source_identity"]["files"][f7.GRAPH] = f7.CURRENT_GRAPH["sha256"]
        changed["source_identity"]["files"]["examples/hia_bootstrap/safe_core.hepta"] = "0" * 64
        with self.assertRaises(ValueError):
            f7.validate_contract_successor(previous, f7.canonical(changed))
        with self.assertRaises(ValueError):
            f7.validate_production({"schema": "hepta.hia.f7-native-contract-production.v1",
                                    "status": "pending_native_contract",
                                    "whole_native_delivery_qualified": False}, previous)

    def test_full_byte_splice_author_handles_insertions_deletions_and_mutation(self):
        for before, after in ((b"a\nb\n", b"a\nnew\nb\n"), (b"one\0two", b"one\0"),
                              (b"", b"full bytes"), (b"abc", b"abXYc")):
            with self.subTest(before=before, after=after):
                row = relation("named-source", before, after)
                self.assertEqual(f7.roundtrip(after, row), before)
                wrong = deepcopy(row)
                wrong["after"]["sha256"] = "0" * 64
                with self.assertRaises(ValueError):
                    f7.roundtrip(after, wrong)


if __name__ == "__main__":
    unittest.main()
