"""Ordinary checker/VM boundaries of the separate balanced branch profile."""
from copy import deepcopy
import json
import unittest

from hepta.hia_program import verify_program, HIAProgramRejected
from hepta.hia_program_runtime import execute_program, HIAProgramBudgetExceeded
from tools.hia_capability_trace import ROOT
from tools.hia_counted_resource_observation import observe
from tools.hia_counted_resource_witness import validate
from tools.hia_linear_callee_call_cfg import capture as linear_capture
from tools.hia_branch_callee_call_cfg import capture, validate_source, UnsupportedCallProfile
from tools.hia_branch_callee_shape import branch_blocks


def encoded(document):
    return (json.dumps(document, indent=2) + "\n").encode()


class BranchCalleeObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / "tests/fixtures/hia_call_cfg/branch_callee_returned_loans.hepta").read_bytes()
        cls.source = capture(cls.raw)
        cls.observed = observe(cls.raw, cls.source, [3, 19], max_steps=90)
        cls.mutable_raw = (ROOT / "tests/fixtures/hia_call_cfg/branch_callee_mutable_returned_loans.hepta").read_bytes()
        cls.mutable_source = capture(cls.mutable_raw)
        cls.mutable = observe(cls.mutable_raw, cls.mutable_source, [3], max_steps=88)

    def test_original_public_events_and_one_tick_short_boundary(self):
        for count, ticks in ((0, 15), (1, 40), (3, 90), (17, 440)):
            with self.subTest(count=count):
                observation = self.observed if count == 3 else observe(self.raw, self.source, [count, 19], max_steps=ticks)
                checked = validate(self.source, observation)
                ordinary = execute_program(self.raw, "loop_shared_returns", [count, 19], max_steps=ticks)
                self.assertEqual(observation["original_scalar_observation"]["result"], ordinary)
                self.assertEqual((checked["original_steps"], checked["original_frames"]), (ticks, 1 + 2 * count))
                self.assertEqual(ordinary["values"], [(38 * count) % 256])
                with self.assertRaises(HIAProgramBudgetExceeded) as caught:
                    execute_program(self.raw, "loop_shared_returns", [count, 19], max_steps=ticks - 1)
                self.assertEqual((caught.exception.report["error"]["code"], caught.exception.report["steps"]),
                                 ("steps", ticks))

    def test_both_dynamic_branch_arms_are_actually_executed(self):
        scalar = self.observed["original_scalar_observation"]
        guards = [row["scalars"]["branch_condition"] for row in scalar["events"]
                  if row["role"] == "terminator" and row["frame"] != 0
                  and row["block"] == "entry" and "branch_condition" in row["scalars"]]
        self.assertEqual(guards, [False, False, True])
        selected = [row["block"] for row in scalar["events"]
                    if row["role"] == "operation" and row["block"] in {"linear_handoff", "branch_other"}]
        self.assertEqual(selected, ["branch_other", "branch_other", "linear_handoff"])

    def test_costs_inspect_both_arms_and_charge_only_one(self):
        verify_program(self.raw); validate_source(self.source)
        self.assertEqual((self.source["ticks"]["base"], self.source["ticks"]["period"]), (15, 25))
        self.assertEqual(self.source["callee_costs"]["pair"]["total"], 14)
        self.assertEqual(self.source["callee_costs"]["pair"]["branch_balances"],
                         [{"block": "entry", "then_ticks": 10, "else_ticks": 10, "equal": True}])
        self.assertFalse(self.source["ticks"]["unselected_branch_arms_charged"])
        self.assertFalse(self.source["kernel_checked"])

    def test_published_linear_profile_keeps_its_explicit_boundary(self):
        with self.assertRaisesRegex(ValueError, "conditional callee branch"):
            linear_capture(self.raw)

    def test_source_balance_is_a_profile_rule_not_ordinary_checker_acceptance(self):
        doc = json.loads(self.raw); fn = next(f for f in doc["functions"] if f["name"] == "pair")
        other = next(b for b in fn["blocks"] if b["id"] == "branch_other")
        other["ops"].append({"op": "const", "args": [], "out": [{"name": "extra_tick", "type": "usize"}],
                             "attrs": {"value": 3}})
        raw = encoded(doc); verify_program(raw)
        with self.assertRaises(UnsupportedCallProfile) as caught:
            capture(raw)
        self.assertEqual(caught.exception.detail["code"], "E_HIA_BRANCH_CALLEE_PROFILE")
        self.assertEqual(caught.exception.detail["block"], "entry")
        self.assertEqual(caught.exception.detail["actual"], {"then_ticks": 10, "else_ticks": 11})

    def test_boolean_guard_type_is_required_by_actual_checker(self):
        doc = json.loads(self.raw); fn = next(f for f in doc["functions"] if f["name"] == "pair")
        fn["blocks"][0]["term"]["cond"] = "jump_seed"
        with self.assertRaises(HIAProgramRejected) as caught:
            verify_program(encoded(doc))
        self.assertEqual(caught.exception.code, "E_HIA_CFG")

    def test_prepared_guard_slot_cannot_be_changed(self):
        bad = deepcopy(self.source)
        call = next(row for row in bad["metered_projection"]["program"]["body"] if row["kind"] == "call")
        call["frame"]["condition"] = 0
        with self.assertRaisesRegex(ValueError, "differ from the original checker"):
            validate_source(bad)

    def test_prepared_unselected_arm_cannot_be_omitted(self):
        bad = deepcopy(self.source)
        call = next(row for row in bad["metered_projection"]["program"]["body"] if row["kind"] == "call")
        del call["frame"]["when_false"]
        with self.assertRaisesRegex(ValueError, "differ from the original checker"):
            validate_source(bad)

    def test_prepared_edge_arguments_cannot_be_swapped(self):
        bad = deepcopy(self.source)
        call = next(row for row in bad["metered_projection"]["program"]["body"] if row["kind"] == "call")
        call["frame"]["false_arguments"][0] = 3
        with self.assertRaisesRegex(ValueError, "differ from the original checker"):
            validate_source(bad)

    def test_changed_actual_guard_is_refused_on_either_arm(self):
        for expected in (False, True):
            with self.subTest(arm=expected):
                bad = deepcopy(self.observed)
                row = next(e for e in bad["original_scalar_observation"]["events"]
                           if e["role"] == "terminator" and e["scalars"].get("branch_condition") is expected)
                row["scalars"]["branch_condition"] = not expected
                with self.assertRaises(ValueError):
                    validate(self.source, bad)

    def test_changed_actual_selected_edge_is_refused(self):
        bad = deepcopy(self.observed)
        row = next(e for e in bad["original_scalar_observation"]["events"]
                   if e["block"] == "branch_other" and e["role"] == "operation")
        row["block"] = "linear_handoff"
        with self.assertRaises(ValueError):
            validate(self.source, bad)

    def test_original_branch_tick_cannot_be_omitted(self):
        bad = deepcopy(self.observed); events = bad["original_scalar_observation"]["events"]
        event = next(e for e in events if e["role"] == "terminator"
                     and "branch_condition" in e["scalars"])
        events.remove(event)
        with self.assertRaisesRegex(ValueError, "complete event count"):
            validate(self.source, bad)

    def test_changed_original_callee_argument_is_refused(self):
        bad = deepcopy(self.observed)
        bad["original_scalar_observation"]["frames"][1]["scalar_arguments"]["jump_seed"] += 1
        with self.assertRaises(ValueError):
            validate(self.source, bad)

    def test_descendant_effect_interval_cannot_be_shortened(self):
        bad = deepcopy(self.observed)
        next(row for row in bad["calls"] if row["frame"] == 0)["effect_start"] += 1
        with self.assertRaisesRegex(ValueError, "call effect span"):
            validate(self.source, bad)

    def test_nested_scalar_return_cannot_be_substituted(self):
        bad = deepcopy(self.observed)
        next(row for row in bad["returns"] if row["frame"] == 2)["values"][2]["scalar"] += 1
        with self.assertRaisesRegex(ValueError, "physical/scalar returns"):
            validate(self.source, bad)

    def test_both_arms_keep_distinct_mutable_origins_at_both_call_levels(self):
        checked = validate(self.mutable_source, self.mutable)
        self.assertEqual((checked["original_steps"], checked["original_frames"]), (88, 7))
        for call in self.mutable["calls"]:
            arguments = [row for row in call["arguments"] if "resource" in row]
            self.assertEqual(len(arguments), 2)
            self.assertNotEqual(arguments[0]["resource"], arguments[1]["resource"])
            objects = self.mutable["snapshots"][call["after"]]["objects"]
            self.assertEqual(objects[call["results"][0]["resource"]]["parent"], arguments[1]["resource"])
            self.assertEqual(objects[call["results"][1]["resource"]]["parent"], arguments[0]["resource"])

    def test_same_scalar_projection_does_not_allow_origin_swaps_on_either_arm(self):
        scalar = self.mutable["original_scalar_observation"]
        for frame in (1, 2, 5, 6):
            with self.subTest(frame=frame):
                bad = deepcopy(self.mutable)
                values = next(row for row in bad["returns"] if row["frame"] == frame)["values"]
                self.assertEqual(len(values), 2)
                self.assertTrue(all("resource" in value for value in values))
                self.assertNotEqual(values[0]["resource"], values[1]["resource"])
                values.reverse()
                self.assertEqual(bad["original_scalar_observation"], scalar)
                with self.assertRaises(ValueError):
                    validate(self.mutable_source, bad)

    def test_recursive_call_gets_original_source_location(self):
        doc = json.loads(self.raw); fn = next(f for f in doc["functions"] if f["name"] == "pair")
        op = next(b for b in fn["blocks"] if b["id"] == "linear_handoff")["ops"][0]
        op["attrs"]["function"] = "pair"; op["args"].insert(0, "stage_jump_seed")
        raw = encoded(doc); verify_program(raw)
        with self.assertRaises(UnsupportedCallProfile) as caught:
            capture(raw)
        self.assertEqual((caught.exception.detail["function"], caught.exception.detail["block"],
                          caught.exception.detail["operation"], caught.exception.detail["callee"]),
                         ("pair", "linear_handoff", 0, "pair"))

    def test_backedge_is_not_silently_unrolled(self):
        fn = next(f for f in json.loads(self.raw)["functions"] if f["name"] == "pair")
        fn["blocks"][0]["term"]["else"]["target"] = "entry"
        with self.assertRaisesRegex(UnsupportedCallProfile, "backedge"):
            branch_blocks(fn)

    def test_original_counter_unit_obligation_is_unchanged(self):
        doc = json.loads(self.raw); root = next(f for f in doc["functions"] if f["name"] == "loop_shared_returns")
        one = next(op for op in root["blocks"][0]["ops"] if op["out"] and op["out"][0]["name"] == "e_one")
        one["attrs"]["value"] = 2; raw = encoded(doc); verify_program(raw)
        with self.assertRaisesRegex(ValueError, "exact unsigned constant 1"):
            capture(raw)


if __name__ == "__main__":
    unittest.main()
