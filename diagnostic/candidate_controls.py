"""Actual original dispatch suite plus selected independent-factory refusals."""
from __future__ import annotations
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import time
import traceback
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import isolated_modules as selected

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--execution-arm", choices=("baseline", "candidate"), required=True)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    output = args.output.resolve()
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    from profile_worker import closure
    before = closure(root)
    prepared = selected.prepare(root, output / "execution", args.execution_arm)
    actual = selected.install(output / "execution", args.execution_arm)
    from hepta import hia_program_runtime as runtime
    from hepta import hia_program_runtime_dispatch as dispatch
    from hepta import hia_program_runtime_prepared as metadata
    from hepta.hia_program import verify_program
    from tests.hia_independent_vm import IndependentMachine
    from tests import test_hia_program_runtime_prepared as original
    from tests import test_hia_program_runtime_dispatch as original_dispatch
    from tests.test_hia_program import arithmetic
    LIMITS = (4_000_000, 16 << 20, None, 128)

    class IndependentOriginalBodies(original.PreparedRuntimeSourceTests):
        """All three original report/budget/storage/dynamic method bodies."""
        def setUp(self):
            super().setUp()
            previous = original._Machine
            def machine(program, *limits):
                plan = dispatch.prepare_runtime_dispatch(program, machine_type=IndependentMachine)
                return IndependentMachine(program, *limits) if plan is None else plan.new_machine(program, *limits)
            original._Machine = machine
            self.addCleanup(setattr, original, "_Machine", previous)

    class IndependentFactoryControls(unittest.TestCase):
        def setUp(self):
            self.program = metadata.prepare_runtime_program(verify_program(arithmetic()))
            self.plan = dispatch.prepare_runtime_dispatch(self.program, machine_type=IndependentMachine)
            self.assertIsNotNone(self.plan)

        def invoke(self, factory=None):
            plan = self.plan if factory is None else dispatch.prepare_runtime_dispatch(self.program, machine_type=factory)
            self.assertIsNotNone(plan)
            machine = plan.new_machine(self.program, *LIMITS)
            return machine, machine.invoke(machine.functions["calculate"], [2, 3])

        def test_actual_independent_type_and_package_denial_are_preserved(self):
            with patch.object(runtime._Machine, "package_scalar_reference",
                              side_effect=AssertionError("base package selector must not run")):
                machine, result = self.invoke()
            self.assertIs(type(machine), IndependentMachine)
            self.assertIs(machine.__class__.__bases__[0], runtime._Machine)
            self.assertIsNone(machine.package_scalar_reference())
            self.assertEqual(result, [5])
            self.assertNotIn("invoke", vars(machine))
            self.assertEqual((machine.max_steps, machine.max_heap_bytes, machine.max_call_depth),
                             (4_000_000, 16 << 20, 128))

        def test_prepare_never_evaluates_live_package_selector(self):
            calls = []
            class Selected(runtime._Machine):
                def package_scalar_reference(self):
                    calls.append("package")
                    return None
            plan = dispatch.prepare_runtime_dispatch(self.program, machine_type=Selected)
            self.assertIsNotNone(plan)
            self.assertEqual(calls, [])
            original_machine = Selected(self.program, *LIMITS)
            expected = original_machine.invoke(original_machine.functions["calculate"], [2, 3])
            expected_calls = list(calls)
            calls.clear()
            candidate = plan.new_machine(self.program, *LIMITS)
            self.assertEqual(candidate.invoke(candidate.functions["calculate"], [2, 3]), expected)
            self.assertEqual(calls, expected_calls)
            self.assertTrue(calls)
            self.assertEqual(original._machine_state(candidate), original._machine_state(original_machine))

        def test_live_package_exception_identity_and_tick_are_retained(self):
            error = LookupError("actual selected package exception")
            def raising(machine):
                raise error
            machine = self.plan.new_machine(self.program, *LIMITS)
            with patch.object(IndependentMachine, "package_scalar_reference", raising):
                with self.assertRaises(LookupError) as caught:
                    machine.invoke(machine.functions["calculate"], [2, 3])
                self.assertIs(caught.exception, error)
            self.assertNotIn("invoke", vars(machine))
            expected = IndependentMachine(self.program, *LIMITS)
            with patch.object(IndependentMachine, "package_scalar_reference", raising):
                with self.assertRaises(LookupError):
                    expected.invoke(expected.functions["calculate"], [2, 3])
            self.assertEqual(original._machine_state(machine), original._machine_state(expected))

        def test_constructor_change_uses_original_constructor_once(self):
            calls, error = [], RuntimeError("actual subclass constructor")
            def changed(machine, *arguments):
                calls.append(arguments)
                raise error
            with patch.object(IndependentMachine, "__init__", changed):
                self.assertIsNone(dispatch.prepare_runtime_dispatch(self.program, machine_type=IndependentMachine))
                with self.assertRaises(RuntimeError) as caught:
                    self.plan.new_machine(self.program, *LIMITS)
                self.assertIs(caught.exception, error)
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0], (self.program, *LIMITS))

        def test_late_subclass_operation_uses_exact_dynamic_method(self):
            error = LookupError("actual independent operation")
            def changed(machine, instruction, env, depth):
                raise error
            machine = self.plan.new_machine(self.program, *LIMITS)
            with patch.object(IndependentMachine, "operation", changed):
                self.assertIsNone(dispatch.prepare_runtime_dispatch(self.program, machine_type=IndependentMachine))
                with self.assertRaises(LookupError) as caught:
                    machine.invoke(machine.functions["calculate"], [2, 3])
                self.assertIs(caught.exception, error)
            self.assertNotIn("invoke", vars(machine))

        def test_late_subclass_invoke_uses_selected_class_fallback(self):
            calls = []
            def changed(machine, function, arguments, depth=0):
                calls.append((function["name"], list(arguments), depth))
                return [73]
            machine = self.plan.new_machine(self.program, *LIMITS)
            with patch.object(IndependentMachine, "invoke", changed):
                self.assertIsNone(dispatch.prepare_runtime_dispatch(self.program, machine_type=IndependentMachine))
                self.assertEqual(machine.invoke(machine.functions["calculate"], [2, 3]), [73])
            self.assertEqual(calls, [("calculate", [2, 3], 0)])
            self.assertNotIn("invoke", vars(machine))

        def test_effectful_attribute_lookup_refuses_preparation_without_effects(self):
            calls = []
            class Selected(runtime._Machine):
                def package_scalar_reference(self):
                    return None
                def __getattribute__(self, name):
                    if name == "operation":
                        calls.append(name)
                    return object.__getattribute__(self, name)
            self.assertIsNone(dispatch.prepare_runtime_dispatch(self.program, machine_type=Selected))
            self.assertEqual(calls, [])
            machine = Selected(self.program, *LIMITS)
            self.assertEqual(machine.invoke(machine.functions["calculate"], [2, 3]), [5])
            self.assertEqual(calls, ["operation"])

        def test_second_level_and_foreign_metaclass_refused(self):
            class Derived(IndependentMachine):
                pass
            class Meta(type):
                pass
            class Selected(runtime._Machine, metaclass=Meta):
                def package_scalar_reference(self):
                    return None
            for factory in (Derived, Selected, object, lambda *args: None, None):
                with self.subTest(factory=repr(factory)):
                    self.assertIsNone(dispatch.prepare_runtime_dispatch(self.program, machine_type=factory))

        def test_extra_attribute_and_descriptor_factory_refused(self):
            class Stateful(runtime._Machine):
                extra = 1
                def package_scalar_reference(self):
                    return None
            class Descriptor(runtime._Machine):
                @property
                def package_scalar_reference(self):
                    raise AssertionError("descriptor must never be evaluated")
            for factory in (Stateful, Descriptor):
                with self.subTest(factory=factory.__name__):
                    self.assertIsNone(dispatch.prepare_runtime_dispatch(self.program, machine_type=factory))

        def test_selected_type_cannot_be_mutated_in_immutable_plan(self):
            with self.assertRaises(AttributeError):
                self.plan.machine_type = runtime._Machine
            with self.assertRaises(AttributeError):
                del self.plan.machine_type
            self.assertIs(self.plan.machine_type, IndependentMachine)

        def test_runtime_source_and_original_machine_default_remain_exact(self):
            self.assertEqual(selected.pin(Path(runtime.__file__).read_bytes()),
                             selected.BASELINE["hepta/hia_program_runtime.py"])
            default = dispatch.prepare_runtime_dispatch(self.program)
            self.assertIs(default.machine_type, runtime._Machine)
            machine = default.new_machine(self.program, *LIMITS)
            self.assertIs(type(machine), runtime._Machine)
            self.assertEqual(machine.invoke(machine.functions["calculate"], [2, 3]), [5])

        def test_input_relations_reject_wrong_preimage(self):
            relation = json.loads((HERE / "candidate-edits.json").read_bytes())
            for name, row in relation["changes"].items():
                with self.subTest(path=name), self.assertRaises(ValueError):
                    selected.derive((root / name).read_bytes() + b"\n", row)

        def test_shared_prepared_program_does_not_share_machine_storage(self):
            first = self.plan.new_machine(self.program, *LIMITS)
            second = self.plan.new_machine(self.program, *LIMITS)
            self.assertIs(type(first), IndependentMachine)
            self.assertIsNot(first.owners, second.owners)
            self.assertIsNot(first.chains, second.chains)
            self.assertIsNot(first.functions, second.functions)
            first.invoke(first.functions["calculate"], [2, 3])
            self.assertEqual(second.steps, 0)
            self.assertEqual(second.allocations, 0)

    suite = unittest.TestSuite()
    loader = unittest.TestLoader()
    suite.addTests(loader.loadTestsFromModule(original_dispatch))
    if args.execution_arm == "candidate":
        suite.addTests(loader.loadTestsFromTestCase(IndependentOriginalBodies))
        suite.addTests(loader.loadTestsFromTestCase(IndependentFactoryControls))
    expected = suite.countTestCases()
    start = time.monotonic()
    with (output / "stderr.log").open("w") as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    after = closure(root)
    private_after = selected.verify(output / "execution", args.execution_arm)
    report = {"schema": "hepta.vm.independent-dispatch-source-controls.v1",
              "status": "PASS" if result.wasSuccessful() and not result.skipped
                         and result.testsRun == expected and before == after
                         and private_after == prepared else "HOLD",
              "execution_arm": args.execution_arm,
              "test_count": result.testsRun, "expected_count": expected,
              "failures": [(str(t), text) for t,text in result.failures],
              "errors": [(str(t), text) for t,text in result.errors],
              "skipped": [(str(t), text) for t,text in result.skipped],
              "body_seconds": time.monotonic()-start,
              "source_before": before, "source_after": after,
              "execution_source": actual, "execution_after": private_after,
              "whole_original_gate": False, "production_activated": False}
    raw = json.dumps(report, sort_keys=True, separators=(",",":"), ensure_ascii=True).encode()+b"\n"
    with (output / "report.json").open("xb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    print((output / "stderr.log").read_text(), end="", flush=True)
    print(json.dumps({"status":report["status"],"tests":result.testsRun,
                      "seconds":report["body_seconds"]}), flush=True)
    return 0 if report["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
