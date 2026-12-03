"""Read retained actual Mac receipts; these controls do not execute native code."""
from __future__ import annotations

import copy
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile
import unittest

from tools import qualify_hia_direct_aarch64_darwin as original_reader
from tools.qualify_hia_direct_ios_caller import complete_receipt, portable_receipt

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence/hia-ios-durable-request-20261203-2c4ada"
ARCHIVE_SHA256 = "2a49d9576193948fb662ff96f9648c9b41b415f1d1dd9b9a31ccca3510fdc546"
MANIFEST_SHA256 = "4fa75ba16c1a87cce90a99ddea92719c870c257eb476934360581d4facf507e9"
REPORT_SHA256 = "4baf699b21eeabca454eb15fd688ce9ff9350162f7460c93a5222cf1bc734e25"


class PortableAppleReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive = (EVIDENCE / "hia-ios-durable-request-evidence.tar.gz").read_bytes()
        if sha256(archive).hexdigest() != ARCHIVE_SHA256:
            raise ValueError("retained original archive changed")
        manifest_raw = (EVIDENCE / "original-prepared-manifest.json").read_bytes()
        if sha256(manifest_raw).hexdigest() != MANIFEST_SHA256:
            raise ValueError("retained original business manifest changed")
        manifest = json.loads(manifest_raw)
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
            members = tar.getmembers()
            if len(members) != 389 or any(not row.isfile() for row in members):
                raise ValueError("original evidence member inventory differs")
            contents = {row.name: tar.extractfile(row).read() for row in members}
        report_raw = contents["component/caller-ios-controls-v2/REPORT.json"]
        if sha256(report_raw).hexdigest() != REPORT_SHA256:
            raise ValueError("original execution report changed")
        report = json.loads(report_raw)
        if report["status"] != "PASS_MAC_CALLER_AND_UNSIGNED_IOS_COMPILE_COMPONENT" or len(report["mac_receipts"]) != 22:
            raise ValueError("original execution report inventory")
        cls.cases = []
        for row in report["mac_receipts"]:
            version = int(row["label"].split("-")[1][1:])
            if version not in (8, 9):
                raise ValueError("original business version")
            prefix = "component/caller-ios-controls-v2/"
            binary = contents[prefix + "mac-v" + str(version)]
            obj_name = "sha-v" + str(version) + "-macos.o"
            original = contents[prefix + obj_name]
            raw = contents[prefix + row["label"] + ".stdout"]
            metadata = next(x for x in manifest["objects"] if x["name"] == obj_name)
            if (sha256(binary).hexdigest() != row["final_sha256"] or
                    sha256(original).hexdigest() != row["original_object_sha256"] or
                    sha256(raw).hexdigest() != row["receipt_sha256"]):
                raise ValueError("original final/object/receipt byte binding differs")
            cls.cases.append((binary, original, metadata, json.loads(raw), row["request"]))

    def test_all_twenty_two_original_receipts_have_complete_before_after_bytes(self):
        for binary, original, metadata, observed, request in self.cases:
            with self.subTest(version=metadata["version"], size=request["size"]):
                checked = portable_receipt(original_reader, binary, original, metadata, observed, request)
                self.assertIs(checked["complete_before_after_bytes"], True)
                self.assertIs(checked["complete_loaded_bytes_equal_final_file"], True)
                self.assertIs(checked["remote_stat_independently_verified"], False)
                self.assertEqual(checked["remote_file_observation"]["inode"], observed["inode"])
                self.assertNotIn("same_actual_file_identity", checked)

    def test_corrupt_flags_bytes_identity_and_boolean_integers_are_refused(self):
        binary, original, metadata, observed, request = self.cases[0]
        changes = (("readback_before_entry", False), ("readback_after_entry", False),
                   ("file_identity_unchanged", False), ("payload_before_hex", "00"),
                   ("payload_after_hex", "00"), ("protection", 3), ("pid", True),
                   ("pid", 0), ("device", 0), ("inode", -1),
                   ("file_bytes", len(binary) - 1), ("file_bytes", True),
                   ("byte", True), ("size", False), ("size", request["size"] + 1))
        for field, value in changes:
            with self.subTest(field=field, value=value):
                changed = copy.deepcopy(observed); changed[field] = value
                with self.assertRaises(ValueError):
                    portable_receipt(original_reader, binary, original, metadata, changed, request)

    def test_original_request_integer_domain_is_preserved(self):
        binary, original, metadata, observed, request = self.cases[0]
        for field, value in (("byte", True), ("size", 0.0), ("byte", 256), ("size", 1025)):
            with self.subTest(field=field, value=value):
                changed = dict(request, **{field: value})
                with self.assertRaises(ValueError):
                    portable_receipt(original_reader, binary, original, metadata, observed, changed)

    def test_original_same_machine_gate_still_requires_supplied_stat(self):
        binary, original, metadata, observed, request = self.cases[0]
        with self.assertRaises((ValueError, AttributeError)):
            complete_receipt(original_reader, binary, original, metadata, observed, None, request)


if __name__ == "__main__":
    unittest.main()
