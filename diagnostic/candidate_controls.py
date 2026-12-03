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
    prepared = selected.prepare(root, output / "execution", args.execution_arm, before)
    actual = selected.install(output / "execution", args.execution_arm, before)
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


    class FixedShapeControls(unittest.TestCase):
        def prepared(self, document=None):
            from tests.test_hia_program import arithmetic
            program = metadata.prepare_runtime_program(verify_program(
                arithmetic() if document is None else document))
            plan = dispatch.prepare_runtime_dispatch(program, machine_type=IndependentMachine)
            self.assertIsNotNone(plan)
            return program, plan

        def handler(self, document=None, name="calculate"):
            program, plan = self.prepared(document)
            function = plan.function_objects[name]
            handler, prepared = plan.functions[name][1][function["entry"]][0]
            machine = IndependentMachine(program, *LIMITS)
            return program, plan, machine, handler, prepared

        def call_document(self):
            from tests.test_hia_program import m, f, b, i, ret
            calculate = arithmetic()["functions"][0]
            return m(calculate, f("outer", [("a", "i32"), ("z", "i32")], ["i32"],
                ["trap"], [b("entry", [("a", "i32"), ("z", "i32")],
                [i("call", ["a", "z"], [("r", "i32")], function="calculate")],
                ret("r"))]))

        def test_exact_argument_getitem_effects_and_error_identity(self):
            unused, plan, machine, handler, prepared = self.handler()
            self.assertEqual(plan.relations[0]["fixed_shape"], (2, 1))
            error, events = LookupError("second argument read"), []
            class Environment(dict):
                def __getitem__(self, name):
                    events.append(name)
                    if name == "z":
                        raise error
                    return super().__getitem__(name)
            traces = []
            for invoke in (lambda env: machine.operation(prepared[0], env, 0),
                           lambda env: handler(machine, prepared, env, 0)):
                events.clear()
                with self.assertRaises(LookupError) as caught:
                    invoke(Environment(a=2, z=3))
                self.assertIs(caught.exception, error)
                traces.append(list(events))
            self.assertEqual(traces, [["a", "z"], ["a", "z"]])

        def test_full_arity_refusal_precedes_result_validation(self):
            unused, plan, machine, handler, prepared = self.handler(self.call_document(), "outer")
            calls = []
            machine.invoke = lambda *unused: []
            def validator(*values):
                calls.append(values)
                raise AssertionError("arity must refuse first")
            outcomes = []
            with patch.object(runtime, "scalar_value_valid", validator):
                for invoke in (lambda env: machine.operation(prepared[0], env, 0),
                               lambda env: handler(machine, prepared, env, 0)):
                    with self.assertRaises(runtime.HIAProgramRejected) as caught:
                        invoke({"a": 2, "z": 3})
                    outcomes.append((type(caught.exception), str(caught.exception)))
            self.assertEqual(*outcomes)
            self.assertEqual(calls, [])

        def test_custom_call_result_keeps_len_and_iteration_effects(self):
            unused, plan, machine, handler, prepared = self.handler(self.call_document(), "outer")
            events = []
            class Values(list):
                def __len__(self):
                    events.append("len")
                    return super().__len__()
                def __iter__(self):
                    events.append("iter")
                    return super().__iter__()
            machine.invoke = lambda *unused: Values([5])
            rows = []
            for invoke in (lambda env: machine.operation(prepared[0], env, 0),
                           lambda env: handler(machine, prepared, env, 0)):
                env = {"a": 2, "z": 3}
                events.clear()
                invoke(env)
                rows.append((dict(env), list(events)))
            self.assertEqual(*rows)
            self.assertEqual(rows[0][1], ["len", "iter"])

        def test_dynamic_zip_and_len_keep_complete_old_result_tail(self):
            unused, plan, machine, handler, prepared = self.handler()
            real_zip, real_len = zip, len
            events = []
            def changed_zip(*values):
                events.append(("zip", tuple(type(value).__name__ for value in values)))
                return real_zip(*values)
            def changed_len(value):
                events.append(("len", type(value).__name__))
                return real_len(value)
            rows = []
            with patch.object(runtime, "zip", changed_zip, create=True), patch.object(
                    runtime, "len", changed_len, create=True):
                for invoke in (lambda env: machine.operation(prepared[0], env, 0),
                               lambda env: handler(machine, prepared, env, 0)):
                    env = {"a": 2, "z": 3}
                    events.clear()
                    invoke(env)
                    rows.append((dict(env), list(events)))
            self.assertEqual(*rows)
            self.assertTrue(any(event[0] == "zip" for event in rows[0][1]))
            self.assertEqual(sum(event[0] == "len" for event in rows[0][1]), 2)

        def test_scalar_validation_still_runs_once_and_keeps_exception_identity(self):
            unused, plan, machine, handler, prepared = self.handler()
            error, calls = RuntimeError("actual scalar validator"), []
            def validator(*values):
                calls.append(values)
                raise error
            with patch.object(runtime, "scalar_value_valid", validator):
                for invoke in (lambda env: machine.operation(prepared[0], env, 0),
                               lambda env: handler(machine, prepared, env, 0)):
                    calls.clear()
                    env = {"a": 2, "z": 3}
                    with self.assertRaises(RuntimeError) as caught:
                        invoke(env)
                    self.assertIs(caught.exception, error)
                    self.assertEqual(calls, [(5, "i32")])
                    self.assertNotIn("r", env)

        def test_argument_list_subclass_second_iteration_exception_is_retained(self):
            program, plan = self.prepared()
            error = LookupError("actual second argument iteration")
            class Arguments(list):
                def __init__(self):
                    super().__init__([2, 3])
                    self.calls = 0
                def __iter__(self):
                    self.calls += 1
                    if self.calls == 2:
                        raise error
                    return super().__iter__()
            for fast in (False, True):
                machine = plan.new_machine(program, *LIMITS) if fast else IndependentMachine(program, *LIMITS)
                args = Arguments()
                with self.assertRaises(LookupError) as caught:
                    machine.invoke(machine.functions["calculate"], args)
                self.assertIs(caught.exception, error)
                self.assertEqual(args.calls, 2)
                if fast:
                    self.assertNotIn("invoke", vars(machine))

        def test_plain_list_custom_scalar_finalizer_order_is_not_skipped(self):
            from tests.test_hia_program import m, f, b, c, ret, jump
            document = m(f("ignored", [("a", "i32"), ("z", "i32")], ["i32"], [],
                [b("entry", [("a", "i32"), ("z", "i32")], [], jump("exit")),
                 b("exit", [], [c("one", "i32", 1)], ret("one"))]))
            program, plan = self.prepared(document)
            events = []
            class Number(int):
                def __del__(self):
                    events.append(int(self))
            rows = []
            for fast in (False, True):
                machine = plan.new_machine(program, *LIMITS) if fast else IndependentMachine(program, *LIMITS)
                events.clear()
                result = machine.invoke(machine.functions["ignored"], [Number(2), Number(3)])
                rows.append((result, list(events)))
            self.assertEqual(*rows)
            self.assertEqual(sorted(rows[0][1]), [2, 3])

        def test_dynamic_enumerate_uses_complete_original_return_body(self):
            program, plan = self.prepared()
            error, calls = LookupError("actual return enumerator"), []
            def changed(*values):
                calls.append("enumerate")
                raise error
            rows = []
            with patch.object(runtime, "enumerate", changed, create=True):
                for fast in (False, True):
                    machine = plan.new_machine(program, *LIMITS) if fast else IndependentMachine(program, *LIMITS)
                    calls.clear()
                    with self.assertRaises(LookupError) as caught:
                        machine.invoke(machine.functions["calculate"], [2, 3])
                    self.assertIs(caught.exception, error)
                    rows.append((machine.steps, list(calls)))
            self.assertEqual(*rows)
            self.assertEqual(rows[0][1], ["enumerate"])

        def test_borrowed_return_runs_original_parent_and_loan_checks(self):
            from tests.test_hia_program import m, f, b, ret
            fn = f("identity", [("view", "readbuf")], ["readbuf"], [],
                   [b("entry", [("view", "readbuf")], [], ret("view"))])
            fn["return_loans"] = ["view"]
            document = m(fn)
            document["schema"] = "hepta.hia.program.v8"
            program, plan = self.prepared(document)
            self.assertIs(plan.no_return_loans["identity"], False)
            rows = []
            for fast in (False, True):
                machine = plan.new_machine(program, *LIMITS) if fast else IndependentMachine(program, *LIMITS)
                parent = runtime._View(runtime._Owner(-1, bytearray(b"x")), False)
                value = machine.invoke(machine.functions["identity"], [parent])[0]
                self.assertIsNot(value, parent)
                self.assertIs(value.parent, parent)
                rows.append((machine.steps, machine.loans_started, machine.loans_ended))
            self.assertEqual(*rows)
            self.assertEqual(rows[0][1:], (1, 0))

        def test_wrong_fixed_shape_limits_refuse_during_preparation(self):
            parts = dispatch._operation_parts()
            for shape in ((-1, 1), (9, 1), (1, 4), (True, 1), (1, False)):
                with self.subTest(shape=shape), self.assertRaises(ValueError):
                    dispatch._fixed_shape(parts[3], parts[4], shape)

    suite = unittest.TestSuite()
    loader = unittest.TestLoader()
    suite.addTests(loader.loadTestsFromModule(original_dispatch))
    if args.execution_arm == "candidate":
        suite.addTests(loader.loadTestsFromTestCase(IndependentOriginalBodies))
        suite.addTests(loader.loadTestsFromTestCase(IndependentFactoryControls))
        suite.addTests(loader.loadTestsFromTestCase(FixedShapeControls))
    expected = suite.countTestCases()
    start = time.monotonic()
    with (output / "stderr.log").open("w") as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    after = closure(root)
    private_after = selected.verify(output / "execution", args.execution_arm, before)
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
