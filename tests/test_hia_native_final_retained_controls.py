"""Current physical custody and complete historical control selection."""
import ast
import json
from pathlib import Path
import unittest

from tools import qualify_hia_native_final_retained_controls as selected

ROOT = Path(__file__).resolve().parents[1]


class FinalRetainedControlSelectionTests(unittest.TestCase):
    def test_complete_original_source_and_control_domains_are_unchanged(self):
        read = lambda name: (ROOT / name).read_bytes()
        self.assertEqual(len(selected.original_ids("workflow", read)), 5)
        self.assertEqual(len(selected.original_ids("bridge-source", read)), 8 + 5 + 12)
        from tools import qualify_hia_background_bridge_generation_controls as bridge
        from tools import hia_generation_source_derivation as generation
        self.assertEqual(len(bridge.original_ids(read)), 39)
        self.assertEqual(len(generation.original_control_ids(read)), 29)
        self.assertEqual(len(selected.original.nested_control_ids(read)), 32)
        self.assertEqual(selected.EXPECTED_COUNTS["source-predecessor"], 162)

    def test_named_history_preserves_actual_current_capture_and_retired_provenance(self):
        capture = selected.original.PhysicalInputs(ROOT)
        before = capture.read(selected.current.current.AUTHORITY)
        buffers, archive, verify = selected.historical_buffers("bridge-source", capture)
        self.assertEqual(len(buffers), 18)
        self.assertEqual(len(archive), 58)
        self.assertEqual(len(json.loads(before)["paths"]), 1878)
        self.assertEqual(len(json.loads(buffers[selected.current.current.AUTHORITY])["paths"]), 1912)
        self.assertEqual(capture.read(selected.current.current.AUTHORITY), before)
        self.assertFalse(set(archive).intersection(capture.rows))
        self.assertTrue(all(not (ROOT / name).exists() for name in archive))
        self.assertEqual(capture.rows[selected.current.current.AUTHORITY][:2],
                         (len(before), selected.original.sha256(before).hexdigest()))
        verify()
        capture.verify()

    def test_original_qualifier_bodies_keep_every_240_second_child_deadline(self):
        from tools import hia_background_bridge_generation_derivation as bridge
        for name in bridge.ORIGINAL_SOURCES:
            bridge.source_predecessor(name, (ROOT / name).read_bytes())
        for name in ("tools/hia_generation_source_derivation.py",
                     "tools/qualify_hia_current_source_derivation.py",
                     "tools/qualify_hia_background_bridge_generation_controls.py"):
            tree = ast.parse((ROOT / name).read_bytes())
            deadlines = [keyword.value.value for call in ast.walk(tree) if isinstance(call, ast.Call)
                         for keyword in call.keywords if keyword.arg == "timeout"
                         and isinstance(keyword.value, ast.Constant)]
            self.assertEqual(deadlines, [240])


if __name__ == "__main__":
    unittest.main()
