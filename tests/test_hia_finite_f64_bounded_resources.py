"""Composed finite-F64 budgets retain the complete allocation-free scope."""
from __future__ import annotations

from copy import deepcopy
import unittest

from hepta.hia_program import verify_program
from hepta.hia_static_budget import HIAStaticBudgetRejected, qualify_bounded_resources
from tests.test_hia_finite_f64 import scalar_program as v10_program
from tests.test_hia_finite_f64_divsqrt import scalar_program as v11_program
from tests.test_hia_program import b, f, i, ret

LIMITS = {
    "max_allocator_interactions": 0,
    "max_vm_ticks": 64,
    "max_call_depth": 4,
    "max_live_heap_bytes": 0,
}


class FiniteF64BoundedResourceTests(unittest.TestCase):
    def test_both_explicit_profiles_cover_every_scalar_export_with_zero_payload(self):
        for make, report_schema, event_schema in (
            (v10_program, "hepta.hia.bounded-resources.v2", "hepta.hia.static-budget.v5"),
            (v11_program, "hepta.hia.bounded-resources.v3", "hepta.hia.static-budget.v6"),
        ):
            document = make()
            checked = verify_program(document)
            with self.subTest(schema=document["schema"]):
                report = qualify_bounded_resources(document, limits=LIMITS)
                self.assertEqual(report["schema"], report_schema)
                self.assertEqual(report["core_sha256"], checked.sha256)
                self.assertEqual(report["core_schema"], document["schema"])
                self.assertEqual(report["limits"], LIMITS)
                self.assertEqual([row["function"] for row in report["exports"]],
                                 document["exports"])
                self.assertTrue(all(row["max_live_heap_bytes"] == 0
                                    for row in report["exports"]))
                self.assertEqual(report["borrowed_entry_payload"], [])
                self.assertEqual(report["static_events"]["schema"], event_schema)
                self.assertFalse(report["claims"]["process_rss_or_native_stack_bytes_bounded"])
                self.assertFalse(report["claims"]["retained_receipt_grants_admission"])

    def test_unused_owned_resource_is_rejected_by_the_composed_entry(self):
        for make in (v10_program, v11_program):
            document = deepcopy(make())
            document["functions"].append(f("unused_owner", [("owned", "buffer")],
                [], ["alloc"], [b("entry", [("owned", "buffer")],
                    [i("owner.drop", ["owned"])], ret())]))
            verify_program(document)
            with self.subTest(schema=document["schema"]):
                with self.assertRaises(HIAStaticBudgetRejected) as rejected:
                    qualify_bounded_resources(document, limits=LIMITS)
                self.assertEqual(rejected.exception.code, "E_HIA_BUDGET_PROFILE")

    def test_zero_heap_does_not_waive_the_original_tick_limit(self):
        for make in (v10_program, v11_program):
            document = make()
            with self.subTest(schema=document["schema"]):
                with self.assertRaises(HIAStaticBudgetRejected) as rejected:
                    qualify_bounded_resources(document, limits={**LIMITS, "max_vm_ticks": 1})
                self.assertEqual(rejected.exception.code, "E_HIA_BUDGET_EXCEEDED")


if __name__ == "__main__":
    unittest.main()
