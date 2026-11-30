"""Current proof qualification cannot silently acquire historical authority."""
import copy
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_proof_current_qualification as qualification

ROOT = Path(__file__).resolve().parents[1]
DECLARATION = "docs/HIA_BACKGROUND_NATIVE_PROOF_QUALIFICATION.json"


class ProofCurrentQualificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads((ROOT / DECLARATION).read_bytes())
        cls.archive = (ROOT / cls.record["current_qualification_evidence"]["path"]).read_bytes()
        cls.members = qualification.archive_members(cls.archive)

    def changed(self):
        return copy.deepcopy(self.record), dict(self.members)

    def put(self, record, members, descriptor, value):
        raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
        members[descriptor["member"]] = raw
        descriptor.update(qualification.pin(raw))

    def test_all_current_domains_bind_complete_actual_evidence_and_preserve_history(self):
        qualification.admit(ROOT, self.record)
        self.assertEqual(len(self.record["current_groups"]), 20)
        self.assertEqual(sum(row["passed"] for row in self.record["original_groups"]), 19)
        self.assertFalse(self.record["original_groups"][7]["passed"])
        self.assertFalse(self.record["historical_group7_replayed"])
        self.assertFalse(self.record["all_historical_inputs_recovered"])
        self.assertFalse(self.record["whole_native_release"])

    def test_missing_duplicate_and_reordered_current_groups_are_refused(self):
        for action in (lambda rows: rows.pop(),
                       lambda rows: rows.__setitem__(7, copy.deepcopy(rows[6])),
                       lambda rows: rows.reverse()):
            record, members = self.changed()
            action(record["current_groups"])
            with self.assertRaisesRegex(ValueError, "inventory"):
                qualification.verify_current_record(record, members)

    def test_current_group_cannot_be_promoted_to_historical_replay(self):
        for key in ("historical_group7_replayed", "all_historical_inputs_recovered",
                    "original_assertions_domains_timeouts_unchanged"):
            record, members = self.changed()
            record[key] = True
            with self.assertRaises(ValueError):
                qualification.verify_current_record(record, members)
        record, members = self.changed()
        record["original_groups"][7]["passed"] = True
        record["original_groups"][7]["current_products_bound"] = True
        with self.assertRaisesRegex(ValueError, "historical group 7"):
            qualification.verify_current_record(record, members)

    def test_unknown_original_script_or_native_product_is_refused(self):
        record, members = self.changed()
        record["current_groups"][3]["original_script"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "original control identity"):
            qualification.verify_current_record(record, members)
        record, members = self.changed()
        record["products"]["hia-native-call-proof"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "another native product"):
            qualification.verify_current_record(record, members)

    def test_complete_inverse_rejects_an_increased_native_budget(self):
        record, members = self.changed()
        row = record["current_groups"][7]
        name = row["current_script"]["member"]
        original = members[name]
        changed = original.replace(b"timeout=135", b"timeout=136")
        self.assertNotEqual(changed, original)
        members[name] = changed
        row["current_script"].update(qualification.pin(changed))
        with self.assertRaisesRegex(ValueError, "whole original script inverse"):
            qualification.verify_current_record(record, members)

    def test_current_concentrated_unknown_or_truncated_input_is_refused(self):
        for change in (lambda raw: raw[:-1], lambda raw: bytes([raw[0] ^ 1]) + raw[1:]):
            record, members = self.changed()
            members["inputs/concentrated-current.json"] = change(members["inputs/concentrated-current.json"])
            with self.assertRaisesRegex(ValueError, "current input bytes"):
                qualification.verify_current_record(record, members)

    def test_current_native_error_must_remain_the_complete_original_error(self):
        record, members = self.changed()
        row = record["current_groups"][7]
        actual = json.loads(members[row["report"]["member"]])
        actual["result"]["error"]["message"] += " changed"
        self.put(record, members, row["report"], actual)
        execution = json.loads(members[row["execution"]["member"]])
        execution["report"].update({k: row["report"][k] for k in ("bytes", "sha256")})
        self.put(record, members, row["execution"], execution)
        with self.assertRaisesRegex(ValueError, "complete error"):
            qualification.verify_current_record(record, members)

    def test_all_current_faults_must_hit_real_native_targets_with_original_clock(self):
        for change in (lambda fault: fault.__setitem__("timeout_ms", 2001),
                       lambda fault: fault["faults"][-1]["native"].__setitem__("fired", False),
                       lambda fault: fault["faults"].pop(),
                       lambda fault: fault.__setitem__("historical_fault_writer_or_report_recovered", True)):
            record, members = self.changed()
            name = "fixtures/bounded-current-faults.json"
            value = json.loads(members[name]); change(value)
            members[name] = json.dumps(value).encode()
            with self.assertRaises(ValueError):
                qualification.verify_current_record(record, members)

    def test_general_fixture_never_claims_original_raw_recovery(self):
        record, members = self.changed()
        row = record["current_groups"][12]
        execution = json.loads(members[row["execution"]["member"]])
        execution["current_semantic_fixture_scope"]["historical_raw_json_bytes_recovered"] = True
        self.put(record, members, row["execution"], execution)
        with self.assertRaisesRegex(ValueError, "historical raw inputs"):
            qualification.verify_current_record(record, members)

    def test_native_construction_requires_actual_complete_double_compilations(self):
        record, members = self.changed()
        name = "construction/native-products.json"
        construction = json.loads(members[name])
        construction["modules"][0]["two_compile_identical"] = False
        raw = json.dumps(construction).encode()
        members[name] = raw
        record["native_construction"].update(qualification.pin(raw))
        with self.assertRaisesRegex(ValueError, "double compilation"):
            qualification.verify_current_record(record, members)

    def test_duplicate_link_and_escaping_archive_members_are_refused(self):
        for name, kind in (("manifest.json", "duplicate"), ("link", "link"), ("../escape", "regular")):
            stream = io.BytesIO()
            with tarfile.open(fileobj=stream, mode="w:gz") as archive:
                item = tarfile.TarInfo("manifest.json"); item.size = 2
                archive.addfile(item, io.BytesIO(b"{}"))
                extra = tarfile.TarInfo(name)
                if kind == "link":
                    extra.type = tarfile.SYMTYPE; extra.linkname = "manifest.json"
                    archive.addfile(extra)
                else:
                    extra.size = 2; archive.addfile(extra, io.BytesIO(b"{}"))
            with self.assertRaises(ValueError):
                qualification.archive_members(stream.getvalue())

    def test_last_callback_change_of_real_archive_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="hia-proof-current-evidence-") as directory:
            root = Path(directory)
            descriptors = [self.record["current_qualification_evidence"], *self.record["retained_qa_assets"]]
            for item in descriptors:
                target = root / item["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / item["path"]).read_bytes())
            target = root / self.record["current_qualification_evidence"]["path"]
            actual = qualification.verify_current_record
            def drift(record, members):
                actual(record, members)
                target.write_bytes(target.read_bytes() + b"\n")
            with patch.object(qualification, "verify_current_record", side_effect=drift):
                with self.assertRaisesRegex(ValueError, "terminal read"):
                    qualification.admit(root, self.record)

    def test_legacy_v1_still_refuses_missing_original_group7_qualification(self):
        from tools import generate_hia_proof_native_release as author
        record = copy.deepcopy(self.record)
        record["schema"] = "hepta.hia.current-proof-native-release.v1"
        record["original_assertions_domains_timeouts_unchanged"] = True
        with tempfile.TemporaryDirectory(prefix="hia-proof-legacy-refusal-") as directory:
            root = Path(directory)
            target = root / author.RECEIPT
            target.parent.mkdir(parents=True)
            target.write_text(json.dumps(record))
            with patch.object(author, "ROOT", root):
                with self.assertRaises(AssertionError):
                    author.declaration()


if __name__ == "__main__":
    unittest.main()
