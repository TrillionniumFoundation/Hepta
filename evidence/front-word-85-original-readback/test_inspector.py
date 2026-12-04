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


class CompleteColdControls(unittest.TestCase):
    def neutral(self):
        words = [0] * 32
        words[6:8] = [180, 3000000000]
        words[13] = 1
        owner = {'header_words': words, 'returncode': 0, 'timed_out': False,
                 'echild': True, 'remaining': 0, 'work_ns': 1000, 'cleanup_ns': 100}
        image = {'bytes': 641344, 'sha256': 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'}
        return {'source_count': 1910, 'planned_phases': 60, 'planned_nodes': 479882,
                'complete_expected_phase_journals': 60, 'complete_sealed_archives': 60,
                'absent_phases': [], 'decode_errors': [], 'archive_errors': [],
                'owners': {'construction': dict(owner), 'cold': dict(owner)},
                'compiler_generations': {name: dict(image) for name in ('B1', 'B2', 'B3')}}

    def test_complete_neutral_projection_does_not_grant_installation(self):
        result = module.verify_complete_cold(self.neutral())
        self.assertIs(result['installation_authority_granted'], False)
        self.assertIs(result['source_qualification_claimed'], False)

    def test_missing_phase_archive_or_source_refused(self):
        for key in ('source_count', 'planned_phases', 'planned_nodes',
                    'complete_expected_phase_journals', 'complete_sealed_archives'):
            value = self.neutral()
            value[key] -= 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                module.verify_complete_cold(value)

    def test_timeout_cleanup_or_unknown_owner_refused(self):
        for key, wrong in [('timed_out', True), ('echild', False), ('remaining', 1),
                           ('returncode', 124), ('returncode', False),
                           ('work_ns', 180000000001), ('cleanup_ns', 3000000001)]:
            value = self.neutral()
            value['owners']['cold'][key] = wrong
            with self.subTest(key=key), self.assertRaises(ValueError):
                module.verify_complete_cold(value)

    def test_wrong_original_owner_words_are_not_summarized_away(self):
        value = self.neutral()
        value['owners']['cold']['header_words'][6] = 181
        with self.assertRaises(ValueError):
            module.verify_complete_cold(value)

    def test_compiler_member_hash_or_generation_missing_refused(self):
        value = self.neutral()
        value['compiler_generations']['B3']['sha256'] = 'ab' * 32
        with self.assertRaises(ValueError):
            module.verify_complete_cold(value)
        value = self.neutral()
        del value['compiler_generations']['B1']
        with self.assertRaises(ValueError):
            module.verify_complete_cold(value)


if __name__ == "__main__":
    unittest.main()
