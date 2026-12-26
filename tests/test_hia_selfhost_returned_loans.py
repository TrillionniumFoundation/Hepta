"""Parameter identity is separate from a view's graph position and byte contents."""
from __future__ import annotations

import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import HIAProgramRejected, execute_program
from tools.hia_selfhost_loans import reference_source
from tools.hia_selfhost_returned_loans import cases, refusals


class SelfhostReturnedLoanSourceTests(unittest.TestCase):
    def test_real_views_survive_calls_cfg_and_tail_renaming_with_closed_ledgers(self):
        rows = cases()
        self.assertEqual(len(rows), 36)
        self.assertEqual({r["program"] for r in rows}, {
            "loan-" + mode + "-" + shape for mode in ("read", "mut")
            for shape in ("forward", "child", "cfg", "tail")} | {"loan-backward",
                "loan-shared-three-slots", "loan-swapped-formals", "loan-caller-owned-parent"})
        for row in rows:
            with self.subTest(case=row["id"]):
                observed = execute_program(assemble_program(reference_source(row)), "reference_entry", [])
                self.assertEqual(observed["values"], [0, *bytes.fromhex(row["expected_hex"])])
                self.assertEqual(observed["resources"]["live_owners"], 0)
                self.assertEqual(observed["resources"]["live_local_loans"], 0)
        # One source per native compiled-program cache key, regardless of input.
        for name in {row["program"] for row in rows}:
            self.assertEqual(len({row["source"] for row in rows if row["program"] == name}), 1)

    def test_malformed_or_unbound_contracts_are_real_core_refusals(self):
        for row in refusals():
            with self.subTest(case=row["id"]), self.assertRaises(HIAProgramRejected):
                assemble_program(row["source"].encode())

    def test_origin_tables_do_not_overlap_or_expand_workspace(self):
        from itertools import combinations
        from tools.generate_hia_selfhost import QBASE, ORIGINBASE, BLOCKORIGIN
        from tools.hia_selfhost_limits import (
            SELFHOST_LAYOUT, LEGACY_MODULE_LAYOUT, MAX_BLOCKS, MODULE_MAX_BLOCKS,
        )
        self.assertEqual((QBASE, ORIGINBASE, BLOCKORIGIN),
                         tuple(SELFHOST_LAYOUT[name] for name in
                               ("QBASE", "ORIGINBASE", "BLOCKORIGIN")))
        for profile, layout, blocks in (("current", SELFHOST_LAYOUT, MAX_BLOCKS),
                                        ("legacy-module", LEGACY_MODULE_LAYOUT, MODULE_MAX_BLOCKS)):
            with self.subTest(profile=profile):
                self.assertEqual(layout["QBASE"] + 256 * 8, layout["ORIGINBASE"])
                regions = {
                    "queue": (layout["QBASE"], 256 * 8),
                    "value-origins": (layout["ORIGINBASE"], 2048),
                    "block-kinds": (layout["KBASE"], blocks),
                    "block-origins": (layout["BLOCKORIGIN"], blocks * 16),
                }
                for region, (start, size) in regions.items():
                    with self.subTest(region=region):
                        self.assertGreaterEqual(start, 0)
                        self.assertGreater(size, 0)
                        self.assertLessEqual(start + size, 1048576)
                for left, right in combinations(regions, 2):
                    a, size_a = regions[left]
                    b, size_b = regions[right]
                    with self.subTest(left=left, right=right):
                        self.assertTrue(a + size_a <= b or b + size_b <= a)
        # The old module profile retains its original adjacent origin tables.
        self.assertEqual(LEGACY_MODULE_LAYOUT["ORIGINBASE"] + 2048,
                         LEGACY_MODULE_LAYOUT["BLOCKORIGIN"])
        # The current block-origin table follows block kinds and precedes calls.
        self.assertEqual(SELFHOST_LAYOUT["KBASE"] + MAX_BLOCKS, BLOCKORIGIN)
        self.assertLessEqual(BLOCKORIGIN + MAX_BLOCKS * 16, SELFHOST_LAYOUT["CBASE"])


if __name__ == "__main__":
    unittest.main()
