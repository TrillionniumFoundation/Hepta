"""Ordinary source/VM nested-call boundaries, with original per-event costs."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program, HIAProgramBudgetExceeded
from tools.hia_capability_trace import ROOT
from tools.hia_counted_call_cfg import capture as leaf_capture
from tools.hia_counted_resource_observation import observe
from tools.hia_counted_resource_witness import validate
from tools.hia_nested_counted_call_cfg import capture, UnsupportedCallProfile, validate_source
from tools.qualify_hia_counted_call_cfg import CASES


def encoded(document):
    return (json.dumps(document, indent=2) + "\n").encode()


def wrap_leaf(raw):
    document = json.loads(raw)
    original = document["functions"][0]
    helper = deepcopy(original)
    helper["name"] = original["name"] + "_inner"
    outputs = [{"name": "returned_" + str(index), "type": typ}
               for index, typ in enumerate(original["returns"])]
    original["blocks"][0]["ops"] = [{"op": "call",
        "args": [parameter["name"] for parameter in original["params"]],
        "out": outputs, "attrs": {"function": helper["name"]}}]
    original["blocks"][0]["term"] = {"op": "ret", "values": [output["name"] for output in outputs]}
    document["functions"].insert(0, helper)
    return encoded(document)


class NestedCallObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / "tests/fixtures/hia_call_cfg/nested_returned_loans.hepta").read_bytes()
        cls.source = capture(cls.raw)
        cls.observed = observe(cls.raw, cls.source, [1, 19], max_steps=37)
        cls.mutable_raw = wrap_leaf(CASES[1].read_bytes())
        cls.mutable_source = capture(cls.mutable_raw)
        cls.mutable = observe(cls.mutable_raw, cls.mutable_source, [1], max_steps=43)

    def test_same_original_events_and_exact_tick_budget(self):
        self.assertEqual((self.source["ticks"]["base"], self.source["ticks"]["period"]), (15, 22))
        for count, ticks in [(0, 15), (1, 37), (3, 81), (17, 389)]:
            with self.subTest(count=count):
                observation = self.observed if count == 1 else observe(
                    self.raw, self.source, [count, 19], max_steps=ticks)
                witness = validate(self.source, observation)
                original = execute_program(self.raw, "loop_shared_returns", [count, 19], max_steps=ticks)
                self.assertEqual(observation["original_scalar_observation"]["result"], original)
                self.assertEqual(witness["original_steps"], ticks)
                self.assertEqual(witness["original_frames"], 1 + 2 * count)
                self.assertEqual(original["values"], [(38 * count) % 256])
                with self.assertRaises(HIAProgramBudgetExceeded) as caught:
                    execute_program(self.raw, "loop_shared_returns", [count, 19], max_steps=ticks - 1)
                self.assertEqual(caught.exception.report["error"]["code"], "steps")
                self.assertEqual(caught.exception.report["steps"], ticks)

    def test_nested_source_replays_the_ordinary_checker(self):
        checked = verify_program(self.raw)
        self.assertEqual(len(checked.as_dict()["functions"]), 3)
        validate_source(self.source)
        self.assertFalse(self.source["kernel_checked"])
        self.assertFalse(self.source["static_resource_walk_kernel_checked"])
        self.assertFalse(self.source["receipt_authorizes_execution"])
        self.assertEqual(self.source["postorder_functions"], ["pair_leaf", "pair", "loop_shared_returns"])
        self.assertEqual(self.source["callee_costs"]["pair_leaf"]["total"], 8)
        self.assertEqual(self.source["callee_costs"]["pair"]["total"], 11)

    def test_existing_leaf_profile_still_refuses_nested_source(self):
        with self.assertRaisesRegex(ValueError, "actually called leaves"):
            leaf_capture(self.raw)

    def test_modified_prepared_cost_is_reobserved_and_refused(self):
        bad = deepcopy(self.source)
        bad["callee_costs"]["pair"]["total"] -= 1
        with self.assertRaisesRegex(ValueError, "differ from the original checker"):
            validate(bad, self.observed)

    def test_nested_child_parent_cannot_skip_the_original_frame(self):
        bad = deepcopy(self.observed)
        bad["original_scalar_observation"]["frames"][2]["parent"] = 0
        with self.assertRaisesRegex(ValueError, "actual call event"):
            validate(self.source, bad)

    def test_child_function_must_match_the_original_call(self):
        bad = deepcopy(self.observed)
        bad["original_scalar_observation"]["frames"][2]["function"] = "pair"
        with self.assertRaises(ValueError):
            validate(self.source, bad)

    def test_nested_scalar_arguments_cannot_be_changed(self):
        bad = deepcopy(self.observed)
        bad["original_scalar_observation"]["frames"][2]["scalar_arguments"]["index"] = 1
        with self.assertRaises(ValueError):
            validate(self.source, bad)

    def test_nested_return_scalar_cannot_be_substituted(self):
        bad = deepcopy(self.observed)
        returned = next(row for row in bad["returns"] if row["frame"] == 2)
        returned["values"][2]["scalar"] += 1
        with self.assertRaisesRegex(ValueError, "physical/scalar returns"):
            validate(self.source, bad)

    def test_nested_subtree_effect_cannot_be_omitted_from_outer_interval(self):
        bad = deepcopy(self.observed)
        outer = next(row for row in bad["calls"] if row["frame"] == 0)
        outer["effect_start"] += 1
        with self.assertRaisesRegex(ValueError, "call effect span"):
            validate(self.source, bad)

    def test_outer_call_cannot_absorb_the_callers_next_effect(self):
        bad = deepcopy(self.observed)
        outer = next(row for row in bad["calls"] if row["frame"] == 0)
        outer["effect_stop"] += 1
        with self.assertRaisesRegex(ValueError, "call effect span"):
            validate(self.source, bad)

    def test_missing_nested_tick_is_refused(self):
        bad = deepcopy(self.observed)
        del bad["original_scalar_observation"]["events"][14]
        with self.assertRaisesRegex(ValueError, "complete event count"):
            validate(self.source, bad)

    def test_mutable_nested_returns_keep_distinct_swapped_origins(self):
        witness = validate(self.mutable_source, self.mutable)
        self.assertEqual((witness["original_steps"], witness["original_frames"]), (43, 3))
        for call in self.mutable["calls"]:
            objects = self.mutable["snapshots"][call["after"]]["objects"]
            self.assertNotEqual(call["arguments"][0], call["arguments"][1])
            self.assertEqual(objects[call["results"][0]["resource"]]["parent"], call["arguments"][1]["resource"])
            self.assertEqual(objects[call["results"][1]["resource"]]["parent"], call["arguments"][0]["resource"])

    def test_mutable_nested_return_loan_cannot_be_swapped_again(self):
        bad = deepcopy(self.mutable)
        returned = next(row for row in bad["returns"] if row["frame"] == 2)
        returned["values"].reverse()
        with self.assertRaisesRegex(ValueError, "physical/scalar returns"):
            validate(self.mutable_source, bad)

    def test_recursive_call_gets_an_actual_callsite_diagnostic(self):
        document = json.loads(self.raw)
        wrapper = next(fn for fn in document["functions"] if fn["name"] == "pair")
        wrapper["blocks"][0]["ops"][0]["attrs"]["function"] = "pair"
        raw = encoded(document)
        verify_program(raw)
        with self.assertRaises(UnsupportedCallProfile) as caught:
            capture(raw)
        self.assertEqual(caught.exception.detail["function"], "pair")
        self.assertEqual(caught.exception.detail["block"], "entry")
        self.assertEqual(caught.exception.detail["operation"], 0)
        self.assertEqual(caught.exception.detail["callee"], "pair")
        self.assertFalse(caught.exception.detail["kernel_checked"])

    def test_false_unit_constant_still_fails_counter_obligation(self):
        document = json.loads(self.raw)
        function = next(fn for fn in document["functions"] if fn["name"] == "loop_shared_returns")
        setup = next(block for block in function["blocks"] if block["id"] == function["entry"])
        one = next(op for op in setup["ops"] if op["out"] and op["out"][0]["name"] == "e_one")
        one["attrs"]["value"] = 2
        raw = encoded(document)
        verify_program(raw)
        with self.assertRaisesRegex(ValueError, "exact unsigned constant 1"):
            capture(raw)


if __name__ == "__main__":
    unittest.main()
