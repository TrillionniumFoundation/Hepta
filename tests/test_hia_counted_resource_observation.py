"""Real VM boundary controls, keeping the original evaluator installed."""
from copy import deepcopy
import json
import sys
import unittest
from hepta import hia_program_runtime as runtime
from tools.hia_counted_call_cfg import capture
from tools.hia_capability_trace import canonical
from tools.hia_counted_resource_observation import observe
from tools.hia_counted_resource_witness import validate
from tools.qualify_hia_counted_call_cfg import CASES

class OriginalPhysicalObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CASES[0].read_bytes(); cls.source = capture(cls.raw)
        cls.observed = observe(cls.raw, cls.source, [1, 19], max_steps=34)

    def test_same_run_alias_forwarding_and_nonzero_bytes(self):
        result = validate(self.source, self.observed)
        self.assertEqual((result["original_steps"], result["physical_objects"], result["forwarded_returns"]), (34, 5, 1))
        call = self.observed["calls"][0]
        self.assertEqual(call["arguments"][0], call["arguments"][1])
        forwarded = next(r for r in self.observed["effects"] if r["kind"] == "forwarded_return")
        snap = self.observed["snapshots"][forwarded["after"]]
        self.assertEqual(snap["counters"]["loans_started"], sum(o["kind"] == "view" for o in snap["objects"]) - 1)
        self.assertEqual([r["action"]["value"] for r in result["effects"] if r["action"]["kind"] == "read"], [19] * 5)

    def test_mutable_swapped_origins_and_actual_write_bytes(self):
        raw = CASES[1].read_bytes(); source = capture(raw)
        observed = observe(raw, source, [1], max_steps=40); result = validate(source, observed)
        self.assertEqual(result["original_steps"], 40)
        self.assertTrue({43, 71} <= {r["action"]["value"] for r in result["effects"] if r["action"]["kind"] == "write"})
        call = observed["calls"][0]; objects = observed["snapshots"][call["after"]]["objects"]
        self.assertEqual(objects[call["results"][0]["resource"]]["parent"], call["arguments"][1]["resource"])
        self.assertEqual(objects[call["results"][1]["resource"]]["parent"], call["arguments"][0]["resource"])

    def test_omitted_forwarded_constructor_is_refused(self):
        bad = deepcopy(self.observed)
        bad["effects"] = [r for r in bad["effects"] if r["kind"] != "forwarded_return"]
        with self.assertRaisesRegex(ValueError, "unbound snapshots|unaccounted"):
            validate(self.source, bad)

    def test_unattributed_byte_change_is_refused(self):
        bad = deepcopy(self.observed)
        row = next(r for r in bad["effects"] if r["kind"] == "operation" and r["instruction"]["op"] == "buffer.load")
        bad["snapshots"][row["before"]]["objects"][0]["data"][0] = 20
        with self.assertRaisesRegex(ValueError, "unaccounted"):
            validate(self.source, bad)

    def test_counter_is_not_filled_at_constructor_boundary(self):
        bad = deepcopy(self.observed)
        row = next(r for r in bad["effects"] if r["kind"] == "forwarded_return")
        bad["snapshots"][row["after"]]["counters"]["loans_started"] += 1
        with self.assertRaisesRegex(ValueError, "constructor timing"):
            validate(self.source, bad)

    def test_missing_owner_registry_entry_is_refused(self):
        bad = deepcopy(self.observed)
        next(s for s in bad["snapshots"] if s["owner_registry"])["owner_registry"] = []
        with self.assertRaisesRegex(ValueError, "owner registry"):
            validate(self.source, bad)

    def test_distinct_live_owners_cannot_share_unobserved_storage(self):
        raw = CASES[1].read_bytes(); source = capture(raw)
        bad = observe(raw, source, [0], max_steps=25)
        owners = next([o for o in s["objects"] if o["kind"] == "owner" and o["active"]]
                      for s in bad["snapshots"] if sum(o["kind"] == "owner" and o["active"] for o in s["objects"]) == 2)
        owners[1]["storage"] = owners[0]["storage"]
        with self.assertRaisesRegex(ValueError, "alias one physical bytearray"):
            validate(source, bad)

    def test_call_cannot_substitute_a_different_physical_argument(self):
        bad = deepcopy(self.observed); bad["calls"][0]["arguments"][0] = {"resource": 0}
        with self.assertRaisesRegex(ValueError, "simultaneous resource/scalar bindings"):
            validate(self.source, bad)

    def test_branch_boolean_cannot_be_retyped_as_integer(self):
        bad = deepcopy(self.observed)
        changed = False
        for snapshot in bad["snapshots"]:
            values = snapshot["frames"][-1]["scalars"]
            found = next((n for n, v in values.items() if v is True), None)
            if found is not None:
                values[found] = 1; changed = True; break
        self.assertTrue(changed)
        with self.assertRaisesRegex(ValueError, "scalar type"):
            validate(self.source, bad)

    def test_secondary_references_cannot_use_equal_json_booleans(self):
        forwarded = next(i for i, r in enumerate(self.observed["effects"]) if r["kind"] == "forwarded_return")
        owner_snapshot = next(i for i, s in enumerate(self.observed["snapshots"]) if s["owner_registry"])
        resource_snapshot = next(i for i, s in enumerate(self.observed["snapshots"])
                                 if s["frames"][0]["environment"])
        resource_name = next(iter(self.observed["snapshots"][resource_snapshot]["frames"][0]["environment"]))
        paths = [
            ("effects", 0, "frame"), ("effects", 0, "event"),
            ("effects", 0, "operation"), ("effects", 0, "effect_start"),
            ("effects", forwarded, "return_slot"), ("returns", 0, "frame"),
            ("snapshots", 0, "frames", 0, "frame"),
            ("snapshots", owner_snapshot, "owner_registry", 0, "ident"),
            ("snapshots", owner_snapshot, "owner_registry", 0, "resource"),
            ("snapshots", resource_snapshot, "frames", 0, "environment", resource_name),
        ]
        for path in paths:
            with self.subTest(path=path):
                bad = deepcopy(self.observed); container = bad
                for key in path[:-1]:
                    container = container[key]
                original = container[path[-1]]
                self.assertIs(type(original), int)
                self.assertIn(original, (0, 1))
                container[path[-1]] = bool(original)
                self.assertEqual(original, container[path[-1]])
                with self.assertRaisesRegex(ValueError, "exact physical reference"):
                    validate(self.source, bad)

    def test_primitive_effect_index_is_original_creation_order(self):
        bad = deepcopy(self.observed); bad["effects"][0]["effect_start"] = 1
        with self.assertRaisesRegex(ValueError, "actual creation order"):
            validate(self.source, bad)

    def test_operation_result_boolean_cannot_alias_an_observed_integer(self):
        bad = deepcopy(self.observed)
        row = next(r for r in bad["effects"] if r.get("kind") == "operation"
                   and r["instruction"]["op"] == "const" and r["results"] == [{"scalar": 1}])
        self.assertIs(type(row["results"][0]["scalar"]), int)
        row["results"][0]["scalar"] = True
        with self.assertRaisesRegex(ValueError, "scalar type"):
            validate(self.source, bad)

    def _same_failure(self, raw, source, steps, expected):
        failures = []
        for run in (lambda: runtime.execute_program(raw, source["resource_trace"]["function"], [1, 19], max_steps=steps),
                    lambda: observe(raw, source, [1, 19], max_steps=steps)):
            with self.assertRaises(expected) as raised:
                run()
            failures.append(raised.exception)
        self.assertEqual(failures[0].code, failures[1].code)
        self.assertEqual(canonical(failures[0].report), canonical(failures[1].report))
        self.assertIsNone(sys.getprofile())

    def test_original_short_budget_failure_survives_observation(self):
        self._same_failure(self.raw, self.source, 33, runtime.HIAProgramBudgetExceeded)

    def test_original_bounds_trap_survives_observation(self):
        document = json.loads(self.raw)
        root = next(f for f in document["functions"] if f["name"] == self.source["resource_trace"]["function"])
        index = next(op for op in root["blocks"][0]["ops"] if op["out"] and op["out"][0]["name"] == "e_index")
        index["attrs"]["value"] = 2
        raw = canonical(document).encode(); source = capture(raw)
        self._same_failure(raw, source, 34, runtime.HIAProgramTrap)

    def test_changed_constructor_refused_before_execution(self):
        original = runtime._View.__init__
        def changed(self, parent, mutable, active=True):
            self.parent, self.mutable, self.active = parent, False, active
        try:
            runtime._View.__init__ = changed
            with self.assertRaisesRegex(ValueError, "resource constructor changed"):
                observe(self.raw, self.source, [1, 19], max_steps=34)
        finally:
            runtime._View.__init__ = original
        self.assertIsNone(sys.getprofile())

if __name__ == "__main__":
    unittest.main()
