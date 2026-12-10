"""Actual final source selections and the full original producer AST."""
import json
from pathlib import Path
import tempfile
import unittest
from tools import hia_native_final_native_prepare as current
ROOT=Path(__file__).resolve().parents[1]

class NativeFinalPreparationSelectionTests(unittest.TestCase):
    def test_complete_original_producer_factory_and_callbacks(self):
        entry=current.preparation_function()
        self.assertEqual(entry.__name__,'main')
        self.assertIs(entry.__globals__['_capture_typed_selection'],current.capture_typed)
        self.assertIs(entry.__globals__['_capture_common_selection'],current.capture_selection)
        self.assertIn('_capture_u64_selection',entry.__globals__)
        self.assertIn('_capture_retained_generation_selection',entry.__globals__)
        self.assertIn('_capture_bridge_selection',entry.__globals__)

    def test_actual_typed_selection_captures_final_and_all_retained_sources(self):
        row=current.capture_typed(ROOT)
        self.assertEqual(row['source_count'],1878)
        self.assertEqual(row['profile'],current.selected.PROFILE)
        self.assertEqual(set(row['native_additions']),set(current.selected.ADDITIONS))
        self.assertEqual(row['retained_1876_authority'],
            dict(zip(('bytes','sha256'),current.selected.previous.AUTHORITY_PIN)))
        self.assertEqual(row['retained_1875_cold_catalog'],
            dict(zip(('bytes','sha256'),current.selected.previous.COLD_PIN)))
        self.assertEqual(set(row['selection_sources']),set(current.TYPED_SOURCES))
        self.assertFalse(row['whole_native_delivery_qualified'])
        current.unchanged_typed(ROOT,row)
        changed=dict(row,source_count=1934)
        with self.assertRaises(ValueError):current.unchanged_typed(ROOT,changed)

    def test_actual_operator_selection_keeps_all_original_author_controls(self):
        row=current.capture_selection(ROOT)
        self.assertEqual(row['profile'],current.PROFILE)
        self.assertEqual(set(row['selection_sources']),set(current.SOURCES))
        self.assertFalse(row['native_execution_claimed'])
        current.unchanged(ROOT,row)

    def test_foreign_physical_selection_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            for capture in (current.capture_typed,current.capture_selection):
                with self.assertRaises(ValueError):capture(Path(directory))

if __name__=='__main__':unittest.main()
