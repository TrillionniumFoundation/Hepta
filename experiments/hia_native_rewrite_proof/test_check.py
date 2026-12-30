"""CLI-independent regression controls, with the real G3 ELF profile."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as replay


class RewriteTests(unittest.TestCase):
    before = (replay.HERE / "before.hepta").read_bytes()
    after = (replay.HERE / "after.hepta").read_bytes()

    def test_wrong_constant_has_replayed_counterexample_before_emission(self):
        with patch.object(replay, "invoke", side_effect=AssertionError):
            result = replay.compare(self.before, self.after.replace(b"51", b"52"), None)
        self.assertEqual(result["status"], "disproved")
        self.assertIsNotNone(result["equivalence"]["counterexample"])
        self.assertNotIn("after", result)

    def test_unknown_proof_stops_before_tool_selection(self):
        with patch.object(replay, "validate_v8_leaf_translation", return_value={"status": "unknown"}):
            self.assertEqual(replay.compare(self.before, self.after, None)["status"], "unknown")

    def test_export_module_and_version_are_bound(self):
        for bad in (self.after.replace(b"agent_choice", b"other"),
                    self.after.replace(b"shift", b"new_name"),
                    self.after.replace(b"exports(shift)\n", b""),
                    self.after.replace(b"program.v8", b"program.v9")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                replay.compare(self.before, bad, None)

    def test_unrelated_file_is_never_invoked(self):
        with patch.object(replay, "invoke", side_effect=AssertionError), \
             self.assertRaisesRegex(ValueError, "reviewed native stdio"):
            replay.compare(self.before, self.after, replay.HERE / "after.hepta")

    def test_object_disagreement_stops_before_linking(self):
        with patch.object(replay, "invoke", side_effect=[b"a", b"b"]), \
             self.assertRaisesRegex(ValueError, "different objects"):
            replay.check_bytes(self.before, replay.admit(self.before)[0], "shift", None, None)

    def test_real_g3_and_independent_final_image_proofs(self):
        result = replay.compare(self.before, self.after, Path(os.environ["G3_ELF"]))
        self.assertEqual(result["status"], "validated")
        self.assertFalse(result["target_executed"] or result["adopted"] or result["speed_measured"])
        for label, size in (("before", 172), ("after", 146)):
            row = result[label]
            self.assertEqual(row["text_bytes"], size)
            self.assertEqual(row["proof"]["subject"]["object_sha256"], row["object_sha256"])
            self.assertEqual(row["proof"]["subject"]["final_image_sha256"], row["final_sha256"])
            self.assertEqual(row["proof"]["subject"]["core_sha256"], row["core_sha256"])
            self.assertEqual(len(row["proof"]["obligations"]), 5)
        self.assertEqual(result["text_bytes_saved"], 26)


if __name__ == "__main__":
    unittest.main()
