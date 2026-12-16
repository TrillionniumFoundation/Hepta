"""Keyword observer snapshot contract controls on owned Python buffers.

Actual image execution remains the unchanged complete module qualification.
"""
from __future__ import annotations
from hashlib import sha256
import unittest
from unittest.mock import patch
from tools import hia_selfhost_keyword_child as observer

class KeywordObserverSnapshotTests(unittest.TestCase):
    def test_observer_covers_complete_table_and_keeps_adjacent_regions_separate(self):
        from tools import generate_hia_selfhost_keyword_modules as candidate
        self.assertEqual((observer.TABLE_START, observer.TABLE_END, observer.LIMIT),
                         (candidate.TABLE_START, candidate.TABLE_END, candidate.LIMIT))
        self.assertEqual(observer.TABLE_END - observer.TABLE_START, len(candidate.table_bytes()))
        for offset, inside in ((observer.TABLE_END - 1, True), (observer.TABLE_END, False)):
            def entry(source, source_length, output, capacity, workspace, extent):
                workspace[offset] = b"Z"
                return 0
            result = observer.invoke(entry, b"HIA", capacity=16, fill=81)
            self.assertEqual(result["table_preserved_by_entry"], not inside)
            self.assertEqual(result["workspace_outside_table_unchanged"], inside)

    def test_initialization_edit_and_entry_snapshots_are_independent(self):
        start, end = observer.TABLE_START, observer.TABLE_END
        for size in (observer.LIMIT - 1, observer.LIMIT, observer.LIMIT + 64):
            for fill in (0, 81, 255):
                with self.subTest(workspace_size=size, fill=fill):
                    calls = []
                    def initializer(source, source_length, output, capacity, workspace, extent):
                        self.assertEqual(extent, size)
                        workspace[start] = b"K"
                        workspace[end - 1] = b"L"
                        calls.append("initializer")
                        return 17
                    def entry(source, source_length, output, capacity, workspace, extent):
                        self.assertEqual(workspace[start], b"K")
                        self.assertEqual(workspace[start + 1], b"M")
                        self.assertEqual(workspace[end - 2], b"N")
                        workspace[start + 2] = b"O"
                        calls.append("entry")
                        return 0
                    with patch.object(observer.time, "monotonic_ns", side_effect=(100, 117)):
                        result = observer.invoke(
                            entry, b"HIA", capacity=16, fill=fill, initializer=initializer,
                            edits=((start + 1, ord("M")), (end - 2, ord("N"))),
                            include_table_hex=True, workspace_size=size)
                    initialized = bytearray([fill]) * (end - start)
                    initialized[0], initialized[-1] = ord("K"), ord("L")
                    edited = bytearray(initialized)
                    edited[1], edited[-2] = ord("M"), ord("N")
                    final = bytearray(edited)
                    final[2] = ord("O")
                    self.assertEqual(calls, ["initializer", "entry"])
                    self.assertEqual(result["initializer_result"], 17)
                    self.assertEqual(result["table_before_sha256"], sha256(initialized).hexdigest())
                    self.assertEqual(result["table_before_entry_sha256"], sha256(edited).hexdigest())
                    self.assertEqual(result["table_after_sha256"], sha256(final).hexdigest())
                    self.assertEqual(result["table_hex"], final.hex())
                    self.assertFalse(result["table_preserved_by_entry"])
                    self.assertTrue(result["workspace_outside_table_unchanged"])
                    self.assertTrue(result["workspace_after_required_span_unchanged"])
                    self.assertTrue(result["source_unchanged"])
                    self.assertTrue(result["output_unchanged"])
                    self.assertTrue(result["three_buffers_allocated_disjoint"])
                    self.assertEqual(result["native_elapsed_ns"], 17)
                    self.assertEqual(result["workspace_bytes"], size)
                    self.assertIsNone(result["produced_sha256"])

    def test_full_workspace_and_extra_span_observations_remain_active(self):
        def entry(source, source_length, output, capacity, workspace, extent):
            workspace[0] = b"Z"
            workspace[observer.LIMIT + 7] = b"Y"
            return 0
        result = observer.invoke(
            entry, b"HIA", capacity=16, fill=0, workspace_size=observer.LIMIT + 64)
        self.assertTrue(result["table_preserved_by_entry"])
        self.assertEqual(result["table_before_sha256"], result["table_after_sha256"])
        self.assertEqual(result["table_before_entry_sha256"], result["table_after_sha256"])
        self.assertFalse(result["workspace_outside_table_unchanged"])
        self.assertFalse(result["workspace_after_required_span_unchanged"])
        self.assertEqual(result["workspace_header"]["0"], ord("Z"))
        self.assertTrue(result["source_unchanged"])
        self.assertTrue(result["output_unchanged"])
        self.assertIsNone(result["table_hex"])

    def test_source_output_and_return_observations_remain_active(self):
        def entry(source, source_length, output, capacity, workspace, extent):
            self.assertEqual(source_length, 3)
            self.assertEqual(capacity, 16)
            source[1] = b"x"
            output[:2] = b"ok"
            return 2
        result = observer.invoke(entry, b"HIA", capacity=16)
        self.assertFalse(result["source_unchanged"])
        self.assertFalse(result["output_unchanged"])
        self.assertEqual(result["produced_sha256"], sha256(b"ok").hexdigest())
        self.assertEqual(result["result_u64"], 2)
        self.assertEqual(result["core_u32"], 2)
        self.assertEqual(result["abi_high32"], 0)
        self.assertTrue(result["table_preserved_by_entry"])
        self.assertTrue(result["workspace_outside_table_unchanged"])
        self.assertTrue(result["workspace_after_required_span_unchanged"])

if __name__ == "__main__":
    unittest.main()
