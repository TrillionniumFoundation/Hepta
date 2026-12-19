"""Finite original-interpreter observations and their source/control refusals."""
import copy
import json
import sys
import unittest

from hepta import hia_program_runtime as runtime
from tools.hia_counted_call_cfg import capture
from tools.qualify_hia_capability_call_cfg_trace import CASES
from tools import hia_counted_vm_observation as vm


class CountedVmObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CASES[0].read_bytes()
        cls.source = capture(cls.raw)
        cls.observation = vm.observe(cls.raw, cls.source, [3, 19], max_steps=72)

    def refused(self, change, pattern=None):
        value = copy.deepcopy(self.observation)
        change(value)
        with self.assertRaisesRegex(ValueError, pattern or "."):
            vm.validate(self.source, value)

    def test_original_results_match_for_both_programs_and_all_four_counts(self):
        methods = (runtime._Machine.invoke, runtime._Machine.operation, runtime._Machine.tick,
                   runtime.execute_program)
        for index, path in enumerate(CASES):
            raw = path.read_bytes()
            source = capture(raw)
            for count in (0, 1, 3, 17):
                with self.subTest(case=index, count=count):
                    arguments = [count, 19] if index == 0 else [count]
                    ticks = source["ticks"]["base"] + count * source["ticks"]["period"]
                    ordinary = runtime.execute_program(raw, source["resource_trace"]["function"],
                                                       arguments, max_steps=ticks)
                    observed = vm.observe(raw, source, arguments, max_steps=ticks)
                    self.assertEqual(observed["result"], ordinary)
                    summary = observed["control_summary"]
                    self.assertEqual(summary["header_counters"], list(range(count, -1, -1)))
                    self.assertEqual((summary["actual_ticks"], summary["actual_frames"]), (ticks, count + 1))
                    self.assertEqual(len(observed["events"]), ticks)
                    self.assertEqual(observed["result"]["input_sha256"],
                                     source["resource_trace"]["canonical_core"]["sha256"])
                    self.assertIsNone(sys.getprofile())
                    self.assertFalse(summary["general_evaluator_refinement_proved"])
        self.assertEqual(methods, (runtime._Machine.invoke, runtime._Machine.operation,
                                  runtime._Machine.tick, runtime.execute_program))

    def test_original_one_tick_short_failure_and_profile_cleanup_are_preserved(self):
        with self.assertRaises(runtime.HIAProgramBudgetExceeded) as ordinary:
            runtime.execute_program(self.raw, self.source["resource_trace"]["function"],
                                    [3, 19], max_steps=71)
        with self.assertRaises(runtime.HIAProgramBudgetExceeded) as observed:
            vm.observe(self.raw, self.source, [3, 19], max_steps=71)
        self.assertEqual(ordinary.exception.report, observed.exception.report)
        self.assertIsNone(sys.getprofile())

    def test_existing_profile_is_refused_and_preserved(self):
        def existing(_frame, _event, _argument):
            return None
        try:
            sys.setprofile(existing)
            with self.assertRaisesRegex(ValueError, "otherwise uninstrumented"):
                vm.observe(self.raw, self.source, [3, 19], max_steps=72)
            self.assertIs(sys.getprofile(), existing)
        finally:
            sys.setprofile(None)

    def test_preexisting_delegating_method_replacements_are_refused(self):
        for owner, name in ((runtime._Machine, "tick"), (runtime._Machine, "operation"),
                            (runtime._Machine, "invoke"), (runtime, "execute_program")):
            original = getattr(owner, name)
            def replacement(*args, **kwargs):
                return original(*args, **kwargs)
            try:
                setattr(owner, name, replacement)
                with self.subTest(method=name), self.assertRaisesRegex(ValueError, "original evaluator code"):
                    vm.observe(self.raw, self.source, [3, 19], max_steps=72)
                self.assertIsNone(sys.getprofile())
            finally:
                setattr(owner, name, original)

    def test_same_code_with_changed_runtime_default_is_refused(self):
        original = runtime.execute_program.__kwdefaults__
        try:
            runtime.execute_program.__kwdefaults__ = dict(original, max_call_depth=255)
            with self.assertRaisesRegex(ValueError, "original evaluator code or defaults"):
                vm.observe(self.raw, self.source, [3, 19], max_steps=72)
            self.assertIsNone(sys.getprofile())
        finally:
            runtime.execute_program.__kwdefaults__ = original

    def test_missing_reordered_and_wrong_callsite_ticks_are_refused(self):
        self.refused(lambda value: value["events"].pop())
        self.refused(lambda value: value["events"].reverse())
        self.refused(lambda value: value["events"][2].__setitem__("source_line", 1))
        self.refused(lambda value: value["events"][2].__setitem__("step_before", 1))

    def test_callee_interval_parent_and_depth_are_refused(self):
        self.refused(lambda value: value["frames"][1].__setitem__("call_event", 0))
        self.refused(lambda value: value["frames"][1].__setitem__("parent", 1))
        self.refused(lambda value: value["frames"][1].__setitem__("depth", 0))

    def test_wrong_branch_or_backedge_is_refused(self):
        document = json.loads(self.source["resource_trace"]["canonical_core_text"])
        function = next(fn for fn in document["functions"]
                        if fn["name"] == self.source["resource_trace"]["function"])
        header = next(block for block in function["blocks"]
                      if block["id"] == self.source["control"]["header"])
        def branch(value):
            row = next(row for row in value["events"] if row["frame"] == 0
                       and row["role"] == "terminator" and row["block"] == header["id"])
            row["scalars"][header["term"]["cond"]] = False
        self.refused(branch, "reflected semantics")
        def backedge(value):
            row = next(row for row in value["events"] if row["frame"] == 0
                       and row["role"] == "terminator" and row["block"] == self.source["control"]["body"])
            row["scalars"][self.source["control"]["backedge_counter"]] = 3
        self.refused(backedge, "reflected semantics")

    def test_bool_counter_and_scalar_change_outside_output_are_refused(self):
        def counter(value):
            row = next(row for row in value["events"] if row["frame"] == 0
                       and row["role"] == "terminator" and row["block"] == self.source["control"]["header"])
            row["scalars"][self.source["control"]["header_counter"]] = True
        self.refused(counter, "untyped")
        def outside(value):
            row = next(row for row in value["events"] if row["frame"] == 0
                       and row["role"] == "terminator" and row["block"] == self.source["control"]["body"])
            row["scalars"][self.source["control"]["body_zero"]] = 4
        self.refused(outside, "outside its output footprint")

    def test_original_source_result_and_public_arguments_are_bound(self):
        self.refused(lambda value: value["runtime_source"].__setitem__("sha256", "0" * 64))
        self.refused(lambda value: value["result"].__setitem__("input_sha256", self.source["source"]["sha256"]))
        self.refused(lambda value: value["arguments"].__setitem__(0, 4))
        changed = copy.deepcopy(self.source)
        changed["control"]["header_counter"] = changed["control"]["header_zero"]
        with self.assertRaisesRegex(ValueError, "original checker"):
            vm.validate(changed, self.observation)

    def test_public_result_types_summary_and_scope_cannot_change(self):
        self.refused(lambda value: value["result"]["values"].__setitem__(0, float(value["result"]["values"][0])))
        self.refused(lambda value: value["result"].__setitem__("result", 987654321))
        self.refused(lambda value: value["result"].__setitem__("word_bits", 64.0))
        self.refused(lambda value: value["result"].__setitem__("source_used", 0))
        self.refused(lambda value: value["result"]["claims"].__setitem__("finite_core_execution", 1))
        retained = json.loads(json.dumps(self.observation))
        self.assertEqual(vm.validate(self.source, retained), self.observation["control_summary"])

    def test_finite_lean_witnesses_use_actual_observed_counter_sequences(self):
        observations = [vm.observe(self.raw, self.source, [count, 19], max_steps=15 + 19 * count)
                        for count in (0, 1, 3, 17)]
        rendered = vm.render(self.source, observations)
        self.assertIn("Step 18446744073709551616 3 2", rendered)
        self.assertIn("Trace 18446744073709551616 17 17 0", rendered)
        self.assertIn("completed_iterations sample_3", rendered)
        self.assertIn("Execution 18446744073709551616 15 19 3 72", rendered)
        self.assertIn("Execution 18446744073709551616 15 19 0 15 := Execution.finish", rendered)
        self.assertIn("338 = 15 + 17 * 19", rendered)
        self.assertIn("execution_ticks sample_3_execution", rendered)
        self.assertEqual(len(vm.MODEL_THEOREMS), 4)
        with self.assertRaisesRegex(ValueError, "sample counts or order"):
            vm.render(self.source, [self.observation] * 4)
        with self.assertRaisesRegex(ValueError, "sample counts or order"):
            vm.render(self.source, list(reversed(observations)))
        observations[-1]["control_summary"]["complete_cycles"] = 16
        with self.assertRaisesRegex(ValueError, "control summary"):
            vm.render(self.source, observations)

    def test_kernel_execution_data_uses_original_ticks_for_both_resource_cases(self):
        for index, path in enumerate(CASES):
            raw = path.read_bytes()
            source = capture(raw)
            observations = []
            for count in (0, 1, 3, 17):
                arguments = [count, 19] if index == 0 else [count]
                budget = source["ticks"]["base"] + count * source["ticks"]["period"]
                observations.append(vm.observe(raw, source, arguments, max_steps=budget))
            rendered = vm.render(source, observations)
            for observation in observations:
                actual = observation["result"]["steps"]
                count = observation["control_summary"]["header_counters"][0]
                self.assertIn(f" {count} {actual} := Execution.", rendered)
            observations[2]["control_summary"]["actual_ticks"] += 1
            with self.assertRaisesRegex(ValueError, "control summary"):
                vm.render(source, observations)


if __name__ == "__main__":
    unittest.main()
