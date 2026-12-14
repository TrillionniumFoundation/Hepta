"""Core references consumed by both generations of the native CLI gate."""
from __future__ import annotations

import struct
import unittest

from tools.hia_selfhost_owned_exec import independent_reference


class SelfhostOwnedExecutableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = independent_reference()
        cls.cases = {row["id"]: row for row in cls.reference["cases"]}

    def test_page_boundaries_preserve_exact_extent_initial_zero_and_last_byte(self):
        for operation in ("new", "try"):
            for size in (0, 1, 8, 4095, 4096, 4097, 65535, 1 << 20):
                with self.subTest(operation=operation, size=size):
                    row = self.cases[f"{operation}-{size}"]
                    observed = bytes.fromhex(row["reference"]["output_hex"])
                    self.assertEqual(struct.unpack_from("<Q", observed)[0], size)
                    self.assertEqual(observed[8:11], b"\x01\0\0")
                    self.assertEqual(observed[11:13], bytes([183 if size == 1 else 57, 183]) if size else bytes(2))
                    self.assertEqual(observed[13:], bytes(51))
                    resources = row["reference"]["resources"]
                    self.assertEqual(resources["allocation_attempts"], int(size != 0))
                    self.assertEqual(resources["owners_created"], resources["owners_dropped"])
                    self.assertEqual(resources["live_bytes"], 0)

    def test_oversize_and_allocator_failure_have_distinct_independent_controls(self):
        for size in (1 << 63, (1 << 64) - 1):
            optional = self.cases["try-oversize-" + str(size)]["reference"]
            mandatory = self.cases["new-oversize-" + str(size)]["reference"]
            self.assertEqual(optional["status"], "returned")
            self.assertEqual(optional["output_hex"], bytes(64).hex())
            self.assertEqual(optional["resources"]["allocation_attempts"], 0)
            self.assertEqual(mandatory["error"]["code"], "allocation")
        self.assertGreater(self.reference["failed_kernel_request_bytes"],
                           self.reference["kernel_address_space_limit_bytes"])
        for operation in ("new", "try"):
            row = self.cases[operation + "-kernel-enomem"]
            self.assertEqual(row["mode"], "owned-memory-limit")
            self.assertEqual(row["reference"]["allocation_fail_at"], 1)
            self.assertEqual(row["reference"]["resources"]["allocation_attempts"], 1)
            self.assertGreaterEqual(row["reference"]["heap_budget_bytes"],
                                    self.reference["failed_kernel_request_bytes"])

    def test_release_loop_closes_each_allocation_before_next_iteration(self):
        row = self.cases["repeated-release-under-address-space-limit"]
        resources = row["reference"]["resources"]
        self.assertEqual(row["mode"], "owned-memory-limit")
        self.assertEqual(resources["allocations"], 128)
        self.assertEqual(resources["frees"], 128)
        self.assertEqual(resources["peak_bytes"], 1 << 20)
        self.assertEqual(resources["live_bytes"], 0)
        self.assertEqual(row["expected_hex"], "80")

    def test_nonaliasing_and_surviving_neighbor_bytes_are_observed(self):
        row = self.cases["distinct-owners-and-surviving-neighbor"]
        self.assertEqual(row["expected_hex"], "3939b7b7")
        self.assertEqual(row["reference"]["output_hex"], "3939b7b7" + "00" * 60)
        self.assertEqual(row["reference"]["resources"]["peak_bytes"], 8192)
        self.assertEqual(row["reference"]["resources"]["frees"], 2)

    def test_move_call_cfg_tuple_and_owned_parent_returned_loans_are_closed(self):
        expected_groups = ("flow-repeated-move", "flow-forward-owner", "flow-tail-self",
            "flow-nested-loan", "flow-owner-from-later", "flow-owner-and-loan-loop",
            "owner-return-buffer", "owner-return-u8-buffer", "owner-return-buffer-usize",
            "owner-backward-transfer", "owner-fallible-empty", "owner-tail-transfer",
            "loan-caller-owned-parent")
        for group in expected_groups:
            selected = [row for name, row in self.cases.items() if name.startswith(group)]
            self.assertTrue(selected, group)
            for row in selected:
                self.assertEqual(row["reference"]["status"], "returned")
                self.assertEqual(row["reference"]["resources"]["live_owners"], 0)
                self.assertEqual(row["reference"]["resources"]["live_local_loans"], 0)

    def test_profile_refusals_remain_distinct_from_invalid_resource_programs(self):
        rows = {row["id"]: row["general_core"] for row in self.reference["refusals"]}
        for name in ("flat-allocator-imports-refused", "chain-operations-require-object-mode",
                     "chain-in-dormant-signature-requires-object-mode",
                     "flat-u64-allocator-imports-refused",
                     "flat-u64-buffer-in-dormant-signature-refused"):
            self.assertEqual(rows[name], "accepted_general_core")
        for name in ("leaked-owner", "duplicate-owner-drop"):
            self.assertEqual(rows[name], "E_HIA_RESOURCE")
        self.assertEqual(rows["drop-with-live-loan"], "E_HIA_LOAN")
        self.assertEqual(rows["missing-alloc-effect"], "E_HIA_EFFECT")
        self.assertTrue(self.reference["before_B0"])
        self.assertFalse(self.reference["whole_language_or_all_input_proof"])


if __name__ == "__main__":
    unittest.main()
