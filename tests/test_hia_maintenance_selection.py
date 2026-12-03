"""Selection boundary controls; these do not qualify a native NDU image.

Real policy qualification additionally needs all admitted same-parent native
resources. These controls exercise the public process request and refusal
records without fabricating a successful rank or silently replacing its cost
conversion with Python arithmetic.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import tempfile
import time
import unittest
from unittest import mock

from tools import hia_maintenance_selection as selection
from tools.hia_maintenance_evidence import encoded


def request(arm="ordinary", ids=("retain", "candidate.3")):
    now = time.monotonic_ns()
    return {"schema": selection.SCHEMA, "arm": arm,
        "pool": [{"id": name} for name in ids],
        "objective_sha256": sha256(b"selection-boundary-fixture-objective").hexdigest(),
        "generation": 1, "ndu_bridge": None,
        "parent_binding_sha256": sha256(b"UNAUTHENTICATED_BOUNDARY_FIXTURE").hexdigest(),
        "original_deadline_ns": now + 180_000_000_000,
        "original_boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        "native_deadline_ns": now + 1_000_000_000, "native_allowance_ns": 1_000_000_000,
        "affinity": sorted(os.sched_getaffinity(0))}


class SelectionBoundaries(unittest.TestCase):
    def test_ordered_registered_subset_keeps_original_ids(self):
        value = request()
        self.assertIs(selection.checked_request(value), value)
        self.assertEqual([row["id"] for row in value["pool"]], ["retain", "candidate.3"])

    def test_no_duplicate_unknown_reordered_or_missing_original_identity(self):
        for ids in ((), ("candidate.1",), ("retain", "candidate.1", "candidate.1"),
                    ("retain", "candidate.3", "candidate.1"), ("retain", "candidate.4")):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                selection.checked_request(request(ids=ids))

    def test_no_optional_missing_extra_or_unversioned_fields(self):
        for field in tuple(request()):
            value = request(); del value[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                selection.checked_request(value)
        for name, value in (("schema", "other"), ("arbitrary_extension", True)):
            changed = request(); changed[name] = value
            with self.subTest(name=name), self.assertRaises(ValueError):
                selection.checked_request(changed)

    def test_integer_aliases_and_native_limit_expansion_refuse(self):
        mutations = (("generation", True), ("generation", 0), ("generation", 1 << 64),
                     ("original_deadline_ns", True), ("native_deadline_ns", True),
                     ("native_allowance_ns", True), ("native_allowance_ns", 0),
                     ("native_allowance_ns", selection.NATIVE_NS + 1))
        for field, number in mutations:
            value = request(); value[field] = number
            with self.subTest(field=field, number=number), self.assertRaises(ValueError):
                selection.checked_request(value)
        value = request(); value["native_deadline_ns"] = value["original_deadline_ns"] + 1
        with self.assertRaises(ValueError):
            selection.checked_request(value)

    def test_native_bridge_is_mandatory_and_explicit_for_ndu(self):
        value = request("ndu")
        with self.assertRaises(ValueError):
            selection.checked_request(value)
        value["ndu_bridge"] = {"binary": "/explicit/not-executed", "build_receipt": "/explicit/receipt"}
        self.assertIs(selection.checked_request(value), value)
        for bridge in ({"binary": "relative", "build_receipt": "/receipt"},
                       {"binary": "/binary"}, {"binary": "/binary", "build_receipt": "/receipt", "trust": True}):
            changed = deepcopy(value); changed["ndu_bridge"] = bridge
            with self.subTest(bridge=bridge), self.assertRaises(ValueError):
                selection.checked_request(changed)

    def test_exact_affinity_and_complete_associations(self):
        for field, invalid in (("affinity", []), ("affinity", [True]), ("affinity", [2, 1]),
                               ("affinity", [0, 0]), ("objective_sha256", "a" * 63),
                               ("parent_binding_sha256", "G" * 64)):
            value = request(); value[field] = invalid
            with self.subTest(field=field, invalid=invalid), self.assertRaises(ValueError):
                selection.checked_request(value)

    def test_mismatched_memory_boot_affinity_and_expired_deadline_refuse_before_policy(self):
        with tempfile.TemporaryDirectory(prefix="hia-selection-boundaries-") as temporary:
            output = Path(temporary) / "observation"
            with mock.patch.object(selection.resource, "getrlimit", return_value=(1, 1)):
                with self.assertRaisesRegex(ValueError, "512 MiB"):
                    selection.observe(request(), output)
            for field, invalid, message in (("original_boot_id", "not-the-original-boot", "timing host"),
                                            ("affinity", [65535], "timing host"),
                                            ("native_deadline_ns", 1, "expired or renewed")):
                value = request(); value[field] = invalid
                with mock.patch.object(selection.resource, "getrlimit", return_value=(selection.MEMORY_BYTES,) * 2):
                    with self.subTest(field=field), self.assertRaisesRegex(ValueError, message):
                        selection.observe(value, output)
                self.assertFalse(output.exists())

    def test_future_native_origin_cannot_renew_remainder(self):
        value = request(); value["native_allowance_ns"] = 1
        with tempfile.TemporaryDirectory(prefix="hia-selection-renewal-") as temporary:
            with mock.patch.object(selection.resource, "getrlimit", return_value=(selection.MEMORY_BYTES,) * 2):
                with self.assertRaisesRegex(ValueError, "expired or renewed"):
                    selection.observe(value, Path(temporary) / "observation")

    def test_known_policy_refusal_retains_request_and_complete_error_without_fake_success(self):
        value = request()
        with tempfile.TemporaryDirectory(prefix="hia-selection-refusal-") as temporary:
            output = Path(temporary) / "observation"
            with mock.patch.object(selection.resource, "getrlimit", return_value=(selection.MEMORY_BYTES,) * 2), \
                    mock.patch("tools.hia_maintenance_strategy.select", side_effect=ValueError("deliberate refusal")) as policy:
                with self.assertRaisesRegex(ValueError, "deliberate refusal"):
                    selection.observe(value, output)
            result = json.loads((output / "RESULT.json").read_bytes())
            self.assertEqual(result["status"], "failed")
            self.assertIsNone(result["selection"])
            self.assertEqual(result["native_observations"], [])
            self.assertFalse(result["installation_authenticated_by_this_child"])
            self.assertTrue(result["original_owner_terminal_receipt_required"])
            self.assertEqual((output / "objects" / result["request_sha256"]).read_bytes(), encoded(value))
            self.assertEqual(policy.call_args.kwargs["registered_ids"], selection.VARIANTS)
            self.assertGreater(policy.call_args.kwargs["remaining_native_ns"], 0)
            self.assertLessEqual(policy.call_args.kwargs["remaining_native_ns"], value["native_allowance_ns"])
            self.assertGreaterEqual(result["ended_ns"], result["started_ns"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
