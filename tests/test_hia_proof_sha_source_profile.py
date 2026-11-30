"""Current SHA profile admission keeps the complete source and fixed bounds."""
import copy
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import generate_hia_proof_sha256 as profile

ROOT = Path(__file__).resolve().parents[1]


class ProofShaSourceProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = profile.cold_author.nonalias_source()
        cls.physical = (ROOT / profile.CURRENT_SOURCE).read_bytes()

    def test_current_complete_author_roundtrips_and_fits_original_domain(self):
        raw, report = profile.derive(self.current, self.physical)
        self.assertEqual(report["source_pin"], profile.pin(self.physical))
        self.assertEqual(report["output_pin"], profile.pin(raw))
        self.assertTrue(report["complete_current_author_and_hia_replayed"])
        self.assertEqual(report["original_maximum_parameters"], 16)
        self.assertLessEqual(report["maximum_block_parameters"], 16)
        self.assertLessEqual(report["maximum_edge_arguments"], 16)
        self.assertFalse(report["historical_source_or_image_consumed"])
        self.assertFalse(report["whole_native_release"])
        self.assertEqual((ROOT / profile.CURRENT_SOURCE).read_bytes(), self.physical)

    def test_prior_compatible_source_cannot_stand_in_for_current_source(self):
        raw, _ = profile.derive(self.current, self.physical)
        self.assertNotEqual(raw, self.physical)
        with self.assertRaisesRegex(ValueError, "current source identity"):
            profile.derive(self.current, raw)

    def test_unknown_or_truncated_physical_source_is_refused(self):
        for raw in (self.physical[:-1], self.physical + b"\n",
                    bytes([self.physical[0] ^ 1]) + self.physical[1:]):
            with self.subTest(sha256=sha256(raw).hexdigest()):
                with self.assertRaisesRegex(ValueError, "current source identity"):
                    profile.derive(self.current, raw)

    def test_unknown_whole_current_author_is_refused(self):
        for text in (self.current + "\n", self.current[:-1],
                     self.current.replace("length(s) - i >= 128", "length(s) - i >= 129")):
            with self.subTest(sha256=sha256(text.encode()).hexdigest()):
                with self.assertRaisesRegex(ValueError, "current source identity"):
                    profile.derive(text, self.physical)

    def test_unknown_complete_block_helper_is_refused(self):
        original = profile.helper_source()
        changed = original.replace("at = at + 64", "at = at + 63")
        self.assertNotEqual(changed, original)
        with patch.object(profile, "helper_source", return_value=changed):
            with self.assertRaisesRegex(ValueError, "helper differs"):
                profile.derive(self.current, self.physical)

    def test_inexact_forward_replay_is_refused(self):
        original = profile.prove_complete_blocks_source
        def changed(source):
            restored, relation = original(source)
            return restored + "\n", relation
        with patch.object(profile, "prove_complete_blocks_source", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "entire current author"):
                profile.derive(self.current, self.physical)

    def test_physical_compatibility_source_equals_fresh_current_derivation(self):
        raw, _ = profile.produce()
        self.assertEqual((ROOT / profile.OUTPUT_SOURCE).read_bytes(), raw)
        self.assertEqual((ROOT / profile.CURRENT_SOURCE).read_bytes(), self.physical)


if __name__ == "__main__":
    unittest.main()
