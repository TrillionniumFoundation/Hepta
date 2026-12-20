"""Exact-byte binding controls; actual native entries use the original suite."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import hia_native_counted_admission as bridge
from tools.hia_capability_trace import identity
from tools.hia_counted_call_cfg import capture
from tools.qualify_hia_counted_call_cfg import CASES


class NativeCountedBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CASES[0].read_bytes()
        cls.trace = capture(cls.raw)
        canonical = cls.trace["resource_trace"]["canonical_core_text"].encode()
        # This synthetic row tests only the pure byte-comparison boundary.
        # It is never issued by capture or counted as native qualification.
        cls.row = {"schema": bridge.SCHEMA, "profile": bridge.PROFILE,
            "raw_core_text": cls.raw.decode(), "raw_core": identity(cls.raw),
            "canonical_core_text": canonical.decode(), "canonical_core": identity(canonical),
            "native_admission_observation": {"native_entry_completed": True,
                "return_status": 0, "canonical_bytes": len(canonical),
                "canonical_core_sha256": identity(canonical)["sha256"]}}

    def test_exact_byte_link_keeps_its_non_authoritative_scope(self):
        result = bridge.bind_trace(self.row, self.trace)
        self.assertTrue(result["exact_original_and_canonical_bytes_equal"])
        self.assertFalse(result["receipt_authorizes_execution"])

    def test_changed_original_bytes_cannot_reuse_a_native_admission(self):
        trace = deepcopy(self.trace)
        trace["raw_core_text"] += "\n"
        trace["source"] = identity(trace["raw_core_text"].encode())
        with self.assertRaisesRegex(ValueError, "another original input"):
            bridge.bind_trace(self.row, trace)

    def test_changed_canonical_bytes_cannot_reuse_a_native_admission(self):
        trace = deepcopy(self.trace)
        trace["resource_trace"]["canonical_core_text"] += " "
        with self.assertRaisesRegex(ValueError, "another canonical Core"):
            bridge.bind_trace(self.row, trace)

    def test_failed_native_status_cannot_link_to_a_valid_reference_trace(self):
        for key, value in (("return_status", 1), ("native_entry_completed", False),
                           ("canonical_bytes", 0), ("canonical_core_sha256", "0" * 64)):
            with self.subTest(key=key):
                row = deepcopy(self.row)
                row["native_admission_observation"][key] = value
                with self.assertRaisesRegex(ValueError, "did not accept"):
                    bridge.bind_trace(row, self.trace)

    def test_no_proof_preparation_after_owner_selection_refusal(self):
        from hepta import hia_native_helpers as helpers
        fields = (bridge.OWNER_PROFILE, "/missing/lowering.json", "0" * 64,
                  "/missing/container.json", "0" * 64, "/missing/core.json", "0" * 64)
        with patch.object(bridge.counted, "capture", side_effect=AssertionError("reference fallback")) as prepare:
            with self.assertRaises(FileNotFoundError):
                bridge.capture(self.raw, fields)
        prepare.assert_not_called()
        self.assertFalse(helpers.native_helpers_scope_active())


if __name__ == "__main__":
    unittest.main()
