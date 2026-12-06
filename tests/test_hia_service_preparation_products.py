"""Run every original product-custody control at both exact authority domains.

Both fixtures contain synthetic files and grant no execution qualification.
The original 1910 fixture and assertions remain independently executed.
"""
from pathlib import Path
import json
import os
import subprocess
import unittest
from unittest.mock import patch
from tools import capture_hia_native_service_preparation_products as observer
from tests.hia_service_source_retained_scope import scope

_old = scope("products")
_new = scope("products", service_products=True)
PreparationProductCaptureTests = _old["PreparationProductCaptureTests"]
PreparationProductWorkflowTests = _old["PreparationProductWorkflowTests"]
ServicePreparationProductCaptureTests = _new["PreparationProductCaptureTests"]


class ServiceDevelopmentRecordTests(unittest.TestCase):
    # Reuse the original real Git/directory fixture helpers, without inheriting
    # or duplicating its fourteen independently executed control methods.
    setUpClass = classmethod(ServicePreparationProductCaptureTests.setUpClass.__func__)
    tearDownClass = classmethod(ServicePreparationProductCaptureTests.tearDownClass.__func__)
    setUp = ServicePreparationProductCaptureTests.setUp
    write_inputs = ServicePreparationProductCaptureTests.write_inputs
    save_before = ServicePreparationProductCaptureTests.save_before
    save_preparation = ServicePreparationProductCaptureTests.save_preparation
    actual_pins = ServicePreparationProductCaptureTests.actual_pins
    ready = ServicePreparationProductCaptureTests.ready
    save_after = ServicePreparationProductCaptureTests.save_after
    capture = ServicePreparationProductCaptureTests.capture

    def commit_record_before(self, raw):
        (self.source / observer.DEVELOPMENT_RECORD).write_bytes(raw)
        subprocess.run(["/usr/bin/git", "add", observer.DEVELOPMENT_RECORD], cwd=self.source, check=True)
        subprocess.run(["/usr/bin/git", "-c", "user.name=HIA fixture",
                        "-c", "user.email=hia-fixture@example.invalid", "commit", "-q", "-m", "record fixture"],
                       cwd=self.source, check=True)
        self.head = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"], cwd=self.source).decode().strip()
        self.tree = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD^{tree}"], cwd=self.source).decode().strip()
        for key in ("source_before", "source_after"):
            self.input_report[key].update(head=self.head, tree=self.tree)
        self.prep_report["base_commit"] = self.head
        self.write_inputs()
        self.save_preparation()

    def test_complete_five_field_inverse_refuses_unrelated_or_partial_records(self):
        raw = (self.source / observer.DEVELOPMENT_RECORD).read_bytes()
        old = observer.record_predecessor(raw)
        self.assertEqual(observer.current.pin(old), observer.PREVIOUS["record"])
        self.assertEqual(observer.record_current(old), raw)
        before, after = json.loads(old), json.loads(raw)
        self.assertEqual(set(k for k in before if before[k] != after[k]),
                         {"table_bytes", "table_sha256", "source_sha256", "sources"})
        self.assertEqual(set(k for k in before["sources"] if before["sources"][k] != after["sources"][k]),
                         {"runtime_files", "native_source_authority"})
        changed = dict(after, table_path=observer.POLICY)
        for bad in (raw + b"\n", raw[:-1], bytearray(raw), observer.prior._encoded(changed), old):
            with self.subTest(case=type(bad).__name__), self.assertRaises(ValueError):
                observer.record_predecessor(bad)

    def test_complete_actual_record_has_independent_custody_and_original_pin_domain(self):
        self.ready()
        result = self.capture()
        record, = result["development_records"]
        self.assertTrue(record["matches_native_bytes"])
        self.assertFalse(record["native_authority_member"] or record["producer_rerun"] or record["changed"])
        self.assertEqual(set(record["native_relation"]), {observer.TABLE, observer.POLICY})
        observed = json.loads((self.output / "observed-source-pins.json").read_bytes())
        self.assertEqual(len(observed), 1913)
        self.assertNotIn(observer.DEVELOPMENT_RECORD, observed)

    def test_actual_changed_record_replays_from_complete_git_before(self):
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
        self.assertEqual((self.output / record["member"]).read_bytes(), raw)

    def test_unreviewed_git_record_before_is_refused_even_with_current_after(self):
        raw = (self.source / observer.DEVELOPMENT_RECORD).read_bytes()
        self.commit_record_before(raw + b"\n")
        (self.source / observer.DEVELOPMENT_RECORD).write_bytes(raw)
        self.ready()
        with self.assertRaisesRegex(ValueError, "unreviewed complete Worker development record"):
            self.capture()
        self.assertFalse(self.output.exists())

    def test_complete_record_must_match_actual_native_policy_and_table(self):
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

    def test_development_record_symlink_and_hardlink_are_refused(self):
        self.ready()
        path = self.source / observer.DEVELOPMENT_RECORD
        raw = path.read_bytes()
        outside = self.root / "record-outside"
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

    def test_record_replacement_after_first_descriptor_read_is_refused(self):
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

    def test_mode_only_record_change_is_preserved(self):
        self.ready()
        (self.source / observer.DEVELOPMENT_RECORD).chmod(0o755)
        result = self.capture()
        record = next(row for row in result["files"] if row["path"] == observer.DEVELOPMENT_RECORD)
        self.assertFalse(record["changed"])
        self.assertTrue(record["mode_changed"])
        self.assertEqual(record["git_mode"], "100755")


if __name__ == "__main__":
    unittest.main()
