"""Pure-data complete corpus and independent physical-journal decoder controls."""
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from tools.qualify_hia_cold_argument_records import COMPILES, logical_journal, plans, qualify


def raw_chunk(data):
    return b"HIAQAZ02" + struct.pack("<3Q", len(data), len(data), 0) + data


def reference(size, offset):
    return b"HIAQAZ03" + struct.pack("<4Q", size, 8, 3, offset)


class ArgumentJournalGateTests(unittest.TestCase):
    def test_disabled_original_assertions_refuse_before_output_access(self):
        with patch("tools.qualify_hia_cold_argument_records.sys.flags", SimpleNamespace(optimize=1)), \
             patch("tools.qualify_hia_cold_argument_records.Path") as path:
            with self.assertRaisesRegex(ValueError, "assertions must remain enabled"):
                qualify("unused-bootstrap", "unused-output", "unused-head")
            path.assert_not_called()

    def test_complete_fixed_three_plan_domain_and_no_target_spawn(self):
        rows = plans()
        self.assertEqual([(name, len(plan.nodes)) for name, plan, _ in rows],
                         [("all-arguments", 514), ("word-heavy", 2050), ("payload-boundaries", 75)])
        self.assertTrue(all(meta["operation"] != 5 for _, plan, _ in rows for _, meta in plan.nodes))
        self.assertEqual([len(meta["args"]) for _, meta in rows[0][1].nodes if meta["operation"] == 4],
                         list(range(1, 129)))
        self.assertEqual(len(COMPILES), 10)
        self.assertEqual(COMPILES[-2:], (("old-driver.hepta", "cold-bulk-word"), ("new-driver.hepta", "cold-bulk-word")))

    def test_complete_bytes_equal_across_valid_chunk_partitions(self):
        data = bytes(range(256)) * 4
        a, _ = logical_journal(raw_chunk(data))
        b, _ = logical_journal(raw_chunk(data[:64]) + raw_chunk(data[64:]))
        self.assertEqual(a, data)
        self.assertEqual(b, data)

    def test_back_reference_requires_real_complete_prior_physical_boundary(self):
        data = bytes(range(64))
        first = raw_chunk(data)
        actual, chunks = logical_journal(first + reference(len(data), 0))
        self.assertEqual(actual, data * 2)
        self.assertEqual(len(chunks), 2)
        for offset in (1, 32, len(first), len(first) + 40, (1 << 64) - 1):
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                logical_journal(first + reference(len(data), offset))

    def test_back_reference_chain_and_size_change_are_rejected(self):
        first = raw_chunk(bytes(64))
        with self.assertRaises(ValueError):
            logical_journal(first + reference(64, 0) + reference(64, len(first)))
        with self.assertRaises(ValueError):
            logical_journal(first + reference(63, 0))

    def test_truncation_unknown_magic_and_extra_bytes_are_rejected(self):
        good = raw_chunk(bytes(range(64)))
        for bad in (good[:31], good[:-1], good + b"x", b"HIAQAZ04" + good[8:]):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                logical_journal(bad)

    def test_original_sixteen_kib_limit_is_kept(self):
        self.assertEqual(logical_journal(raw_chunk(bytes(16384)))[0], bytes(16384))
        for count in (0, 16385):
            with self.subTest(count=count), self.assertRaises(ValueError):
                logical_journal(raw_chunk(bytes(count)))


if __name__ == "__main__":
    unittest.main()
