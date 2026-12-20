"""Actual ordinary checker/VM boundaries of the additional linear profile."""
from copy import deepcopy
import json
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program, HIAProgramBudgetExceeded
from tools.hia_capability_trace import ROOT
from tools.hia_counted_resource_observation import observe
from tools.hia_counted_resource_witness import validate
from tools.hia_nested_counted_call_cfg import capture as nested_capture
from tools.hia_linear_callee_call_cfg import capture, validate_source, UnsupportedCallProfile
from tools.hia_linear_callee_shape import linear_blocks


def encoded(document):
    return (json.dumps(document, indent=2) + "\n").encode()


class LinearCalleeObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / "tests/fixtures/hia_call_cfg/linear_callee_returned_loans.hepta").read_bytes()
        cls.source = capture(cls.raw)
        cls.observed = observe(cls.raw, cls.source, [1, 19], max_steps=38)
        cls.mutable_raw = (ROOT / "tests/fixtures/hia_call_cfg/linear_callee_mutable_returned_loans.hepta").read_bytes()
        cls.mutable_source = capture(cls.mutable_raw)
        cls.mutable = observe(cls.mutable_raw, cls.mutable_source, [1], max_steps=44)

    def test_original_events_and_one_tick_short_boundary(self):
        for count, ticks in ((0, 15), (1, 38), (3, 84), (17, 406)):
            with self.subTest(count=count):
                observation = self.observed if count == 1 else observe(self.raw, self.source, [count, 19], max_steps=ticks)
                checked = validate(self.source, observation)
                ordinary = execute_program(self.raw, "loop_shared_returns", [count, 19], max_steps=ticks)
                self.assertEqual(observation["original_scalar_observation"]["result"], ordinary)
                self.assertEqual((checked["original_steps"], checked["original_frames"]), (ticks, 1 + 2 * count))
                self.assertEqual(ordinary["values"], [(38 * count) % 256])
                with self.assertRaises(HIAProgramBudgetExceeded) as caught:
                    execute_program(self.raw, "loop_shared_returns", [count, 19], max_steps=ticks - 1)
                self.assertEqual((caught.exception.report["error"]["code"], caught.exception.report["steps"]), ("steps", ticks))

    def test_actual_core_admission_and_source_costs(self):
        verify_program(self.raw); validate_source(self.source)
        self.assertEqual((self.source["ticks"]["base"], self.source["ticks"]["period"]), (15, 23))
        self.assertEqual(self.source["callee_blocks"]["pair"], ["entry", "linear_handoff"])
        self.assertEqual(self.source["callee_costs"]["pair"]["total"], 12)
        self.assertEqual(self.source["callee_costs"]["pair"]["jumps"], 1)
        self.assertEqual(self.source["callee_costs"]["pair_leaf"]["total"], 8)
        self.assertFalse(self.source["kernel_checked"])

    def test_published_nested_profile_keeps_its_original_boundary(self):
        with self.assertRaisesRegex(ValueError, "one normal-return block"):
            nested_capture(self.raw)

    def test_prepared_jump_cost_is_reobserved(self):
        bad = deepcopy(self.source); bad["callee_costs"]["pair"]["jumps"] = 0
        with self.assertRaisesRegex(ValueError, "differ from the original checker"):
            validate(bad, self.observed)

    def test_prepared_jump_arguments_cannot_be_swapped(self):
        bad = deepcopy(self.source)
        call = next(row for row in bad["metered_projection"]["program"]["body"] if row["kind"] == "call")
        call["frame"][0]["arguments"][0] = 3
        with self.assertRaisesRegex(ValueError, "differ from the original checker"):
            validate_source(bad)

    def test_child_cannot_skip_its_actual_parent(self):
        bad = deepcopy(self.observed); bad["original_scalar_observation"]["frames"][2]["parent"] = 0
        with self.assertRaises(ValueError):
            validate(self.source, bad)

    def test_changed_call_scalar_argument_is_refused(self):
        bad = deepcopy(self.observed); bad["original_scalar_observation"]["frames"][1]["scalar_arguments"]["jump_seed"] = 2
        with self.assertRaises(ValueError):
            validate(self.source, bad)

    def test_original_jump_tick_cannot_be_omitted(self):
        bad = deepcopy(self.observed)
        events = bad["original_scalar_observation"]["events"]
        jump = next(row for row in events if row["frame"] == 1 and row["block"] == "entry")
        events.remove(jump)
        with self.assertRaisesRegex(ValueError, "complete event count"):
            validate(self.source, bad)

    def test_original_jump_target_cannot_be_changed_in_observation(self):
        bad = deepcopy(self.observed)
        first = next(row for row in bad["original_scalar_observation"]["events"]
                     if row["frame"] == 1 and row["block"] == "linear_handoff")
        first["block"] = "entry"
        with self.assertRaises(ValueError):
            validate(self.source, bad)

    def test_nonzero_simultaneous_jump_argument_is_checked(self):
        bad = deepcopy(self.observed)
        first = next(row for row in bad["original_scalar_observation"]["events"]
                     if row["frame"] == 1 and row["block"] == "linear_handoff")
        self.assertEqual(first["scalars"]["stage_jump_seed"], 1)
        first["scalars"]["stage_jump_seed"] = 2
        with self.assertRaises(ValueError):
            validate(self.source, bad)

    def test_descendant_effect_span_cannot_be_shortened(self):
        bad = deepcopy(self.observed)
        next(row for row in bad["calls"] if row["frame"] == 0)["effect_start"] += 1
        with self.assertRaisesRegex(ValueError, "call effect span"):
            validate(self.source, bad)

    def test_scalar_return_cannot_be_substituted(self):
        bad = deepcopy(self.observed)
        next(row for row in bad["returns"] if row["frame"] == 2)["values"][2]["scalar"] += 1
        with self.assertRaisesRegex(ValueError, "physical/scalar returns"):
            validate(self.source, bad)

    def test_both_mutable_return_levels_keep_distinct_actual_origins(self):
        checked = validate(self.mutable_source, self.mutable)
        self.assertEqual((checked["original_steps"], checked["original_frames"]), (44, 3))
        for call in self.mutable["calls"]:
            arguments = [row for row in call["arguments"] if "resource" in row]
            self.assertEqual(len(arguments), 2)
            self.assertNotEqual(arguments[0], arguments[1])
            objects = self.mutable["snapshots"][call["after"]]["objects"]
            self.assertEqual(objects[call["results"][0]["resource"]]["parent"], arguments[1]["resource"])
            self.assertEqual(objects[call["results"][1]["resource"]]["parent"], arguments[0]["resource"])

    def test_returned_loans_cannot_be_swapped_at_either_layer(self):
        for frame in (1, 2):
            with self.subTest(frame=frame):
                bad = deepcopy(self.mutable)
                next(row for row in bad["returns"] if row["frame"] == frame)["values"].reverse()
                with self.assertRaises(ValueError):
                    validate(self.mutable_source, bad)

    def test_accepted_conditional_callee_gets_structured_profile_refusal(self):
        doc = json.loads(self.raw); fn = next(f for f in doc["functions"] if f["name"] == "pair")
        block = fn["blocks"][0]; edge = {k: v for k, v in block["term"].items() if k != "op"}
        block["ops"] = [{"op": "const", "args": [], "attrs": {"value": True},
                         "out": [{"name": "linear_condition", "type": "bool"}]}]
        block["term"] = {"op": "branch", "cond": "linear_condition", "then": edge, "else": deepcopy(edge)}
        raw = encoded(doc); verify_program(raw)
        with self.assertRaises(UnsupportedCallProfile) as caught:
            capture(raw)
        self.assertEqual((caught.exception.detail["code"], caught.exception.detail["block"]),
                         ("E_HIA_LINEAR_CALLEE_PROFILE", "entry"))

    def test_recursive_call_gets_actual_source_location(self):
        doc = json.loads(self.raw); fn = next(f for f in doc["functions"] if f["name"] == "pair")
        op = fn["blocks"][1]["ops"][0]; op["attrs"]["function"] = "pair"
        op["args"].insert(0, "stage_jump_seed")
        raw = encoded(doc); verify_program(raw)
        with self.assertRaises(UnsupportedCallProfile) as caught:
            capture(raw)
        self.assertEqual((caught.exception.detail["function"], caught.exception.detail["block"],
                          caught.exception.detail["operation"], caught.exception.detail["callee"]),
                         ("pair", "linear_handoff", 0, "pair"))

    def test_structural_backedge_requires_a_separate_loop_contract(self):
        fn = next(f for f in json.loads(self.raw)["functions"] if f["name"] == "pair")
        fn["blocks"][0]["term"]["target"] = "entry"
        with self.assertRaisesRegex(UnsupportedCallProfile, "backedge"):
            linear_blocks(fn)

    def test_original_root_unit_obligation_is_unchanged(self):
        doc = json.loads(self.raw); root = next(f for f in doc["functions"] if f["name"] == "loop_shared_returns")
        one = next(op for op in root["blocks"][0]["ops"] if op["out"] and op["out"][0]["name"] == "e_one")
        one["attrs"]["value"] = 2; raw = encoded(doc); verify_program(raw)
        with self.assertRaisesRegex(ValueError, "exact unsigned constant 1"):
            capture(raw)


if __name__ == "__main__":
    unittest.main()
