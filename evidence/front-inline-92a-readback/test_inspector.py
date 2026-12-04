"""Neutral complete-byte parser controls; no native qualification is claimed."""
from pathlib import Path
import hashlib
import importlib.util
import struct
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("original_inspector", HERE / "inspect_original.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ArchiveControls(unittest.TestCase):
    def original(self, payload=b"neutral complete journal bytes"):
        name = b"evidence.hiaqj"
        plan = {"node_count": 17, "plan_sha256": "ab" * 32}
        raw = (struct.pack("<8s3Q", b"HIAQAR01", 1, 17, 128) + bytes.fromhex(plan["plan_sha256"])
               + struct.pack("<2Q", len(name), len(payload)) + hashlib.sha256(payload).digest()
               + name + bytes(128 - len(name)) + payload)
        ordinary = {"phase/evidence.hiaqj": module.pin(payload)}
        return raw, plan, ordinary

    def test_complete_member_and_surviving_file_equal(self):
        raw, plan, ordinary = self.original()
        result = module.archive_members(raw, plan, ordinary, "phase/")
        self.assertEqual(result["node_count"], 17)
        self.assertIs(result["members"]["evidence.hiaqj"]["ordinary_member_present"], True)

    def test_changed_payload_and_surviving_file_refused(self):
        raw, plan, ordinary = self.original()
        for bad in (raw[:-1] + bytes([raw[-1] ^ 1]), raw[:-1], raw + b"x"):
            with self.subTest(bytes=len(bad)), self.assertRaises(ValueError):
                module.archive_members(bad, plan, ordinary, "phase/")
        ordinary["phase/evidence.hiaqj"] = module.pin(b"different")
        with self.assertRaises(ValueError):
            module.archive_members(raw, plan, ordinary, "phase/")

    def test_wrong_plan_and_duplicate_name_refused(self):
        raw, plan, ordinary = self.original()
        with self.assertRaises(ValueError):
            module.archive_members(raw, dict(plan, node_count=18), ordinary, "phase/")
        repeated = raw[:8] + struct.pack("<Q", 2) + raw[16:] + raw[64:]
        with self.assertRaises(ValueError):
            module.archive_members(repeated, plan, ordinary, "phase/")

    def test_missing_ordinary_file_is_preserved_as_absence(self):
        raw, plan, _ = self.original()
        result = module.archive_members(raw, plan, {}, "phase/")
        self.assertIs(result["members"]["evidence.hiaqj"]["ordinary_member_present"], False)

    def test_duplicate_json_and_non_json_constant_refused(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}'):
            with self.assertRaises(ValueError):
                module.read_json(raw)


if __name__ == "__main__":
    unittest.main()
