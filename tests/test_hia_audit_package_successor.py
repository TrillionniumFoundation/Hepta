"""Current source packaging retains exact old endpoints and physical capture."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tests import hia_current_caller_input_profile as caller
from tools import hia_audit_package_successor as audit
from tools import hia_borrowed_u64_ndu as retained

ROOT = Path(__file__).resolve().parents[1]


class AuditPackageSuccessorTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_bytes()

    def test_complete_manifest_roundtrip_preserves_the_original_fixed_endpoint(self):
        selected = audit.profile(self.read)
        current = self.read(audit.MANIFEST)
        previous = audit.manifest_predecessor(current, self.read)
        self.assertEqual(audit.pin(previous), {
            "bytes": 210345,
            "sha256": "b85bc40fda3d86441c3dccf417be5d4e2ecb9c4743d49ac91cb8969e74762873",
        })
        self.assertEqual(audit.project(previous, selected["manifest_relation"], reverse=False), current)
        self.assertNotEqual(current, previous)
        self.assertEqual(len(selected["source_renames"]), 3)
        self.assertEqual(len(selected["additional_sdist_support"]), 9)

    def test_current_profile_keeps_physical_bytes_and_declares_each_exact_addition(self):
        capture = caller.Capture(ROOT)
        current = capture.read(audit.MANIFEST)
        value = caller.profile(capture, current_package=True)
        self.assertEqual(value["current_manifest"], audit.pin(current))
        self.assertEqual(capture.rows[audit.MANIFEST][0], current)
        review = value["audit_package_input_successor"]
        self.assertTrue(review["complete_inverse_and_forward_replay_verified"])
        self.assertFalse(review["physical_capture_rewritten"])
        self.assertFalse(review["native_execution_claimed"])
        self.assertFalse(review["whole_native_delivery_qualified"])
        from tools.hia_selfhost_contract import SOURCE_FILES
        selected = audit.profile(capture.read)
        for name in selected["additional_sdist_support"]:
            self.assertEqual(value["additional_sdist_support"].count(name), 1)
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertEqual(current.decode().splitlines().count("include " + name), 1)
            capture.read(name)
        for row in selected["source_renames"]:
            self.assertNotIn(row["before"], value["additional_sdist_support"])
            self.assertEqual(value["additional_sdist_support"].count(row["after"]), 1)
            self.assertEqual(audit.pin(capture.read(row["after"])), row["unchanged_bytes"])
        capture.verify()

    def test_old_reader_gets_only_the_complete_manifest_predecessor(self):
        original = caller.profile()
        snapshot = deepcopy(original)
        actual = self.read(audit.MANIFEST)
        previous = audit.manifest_predecessor(actual, self.read)
        observed = []

        def old_reader(value, read):
            self.assertEqual(read(audit.MANIFEST), previous)
            self.assertEqual(read(retained.PROFILE), self.read(retained.PROFILE))
            self.assertEqual(read(retained.SELF), self.read(retained.SELF))
            observed.append(True)
            return retained.extend_caller_profile(value, read)

        value = audit.extend_caller_profile(original, self.read, old_reader)
        self.assertEqual(observed, [True])
        self.assertEqual(original, snapshot)
        self.assertEqual(self.read(audit.MANIFEST), actual)
        self.assertEqual(value["current_manifest"], audit.pin(actual))

    def test_unknown_partial_and_mutable_manifests_remain_rejected(self):
        raw = self.read(audit.MANIFEST)
        for changed in (raw + b"\n", raw[:-1], bytearray(raw),
                        raw.replace(b"HIA_DIRECT_AARCH64_REFERENCE", b"HIA_DIRECT_AARCH64_REFERENCE_X", 1)):
            with self.subTest(kind=type(changed).__name__, length=len(changed)), self.assertRaises(ValueError):
                audit.manifest_predecessor(changed, self.read)

    def test_tampered_relation_cannot_replay_a_complete_endpoint(self):
        raw = self.read(audit.MANIFEST)
        row = deepcopy(audit.profile(self.read)["manifest_relation"])
        row["edits"][0]["new_hex"] += "00"
        with self.assertRaises(ValueError):
            audit.project(raw, row, reverse=True)
        row = deepcopy(audit.profile(self.read)["manifest_relation"])
        row["edits"][0]["new_offset"] = -1
        with self.assertRaises(ValueError):
            audit.project(raw, row, reverse=True)

    def test_retained_ndu_assertions_have_an_exact_full_source_relation(self):
        selected = audit.profile(self.read)
        row = selected["retained_ndu_test_relation"]
        current = self.read(row["path"])
        original = audit.project(current, row, reverse=True)
        self.assertEqual(audit.project(original, row, reverse=False), current)
        self.assertEqual(audit.pin(original), {
            "bytes": 13458,
            "sha256": "0635b54dc866a13dda799a3e25ad2b5685dd9cad047a997bb69c4375f4f3fcab",
        })
        for line in original.splitlines():
            if b"self.assert" in line:
                self.assertIn(line, current.splitlines())

    def test_changed_profile_helper_native_contract_or_template_is_not_admitted(self):
        selected = audit.profile(self.read)
        paths = [audit.PROFILE, audit.SELF, audit.CONTRACT,
                 *[row["after"] for row in selected["source_renames"]]]
        previous = caller.profile()
        for changed_name in paths:
            def changed_read(name):
                raw = self.read(name)
                return raw + b"\n" if name == changed_name else raw
            with self.subTest(path=changed_name), self.assertRaises(ValueError):
                audit.extend_caller_profile(previous, changed_read, retained.extend_caller_profile)


if __name__ == "__main__":
    unittest.main()
