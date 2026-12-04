"""IndependentMachine prepared-dispatch semantics and exact reader refusals."""
from __future__ import annotations
import copy
from hashlib import sha256
from pathlib import Path
from types import MethodType
import unittest
from unittest.mock import patch
import weakref

from hepta import hia_program_runtime as runtime
from hepta import hia_program_runtime_dispatch as dispatch
from hepta import hia_program_runtime_prepared as metadata
from hepta.hia_program import verify_program
from tests.hia_independent_vm import IndependentMachine
from tests import test_hia_program_runtime_prepared as original
from tests.test_hia_program import arithmetic, b, c, f, i, m, ret
from tools import read_hia_slot_public_observations_v4 as reader

ROOT = Path(__file__).resolve().parents[1]
LIMITS = (4_000_000, 16 << 20, None, 128)


class IndependentOriginalRuntimeTests(original.PreparedRuntimeSourceTests):
    """Keep all three complete original semantics methods and their assertions."""
    def setUp(self):
        super().setUp()
        previous = original._Machine
        def machine(program, *limits):
            plan = dispatch.prepare_runtime_dispatch(
                program, machine_type=IndependentMachine)
            return dispatch.fresh_machine(
                program, limits, plan, machine_type=IndependentMachine)
        original._Machine = machine
        self.addCleanup(setattr, original, "_Machine", previous)


class IndependentDispatchTests(unittest.TestCase):
    def setUp(self):
        self.program = metadata.prepare_runtime_program(verify_program(arithmetic()))
        self.plan = dispatch.prepare_runtime_dispatch(
            self.program, machine_type=IndependentMachine)
        self.assertIsNotNone(self.plan)

    def machine(self, plan=None, limits=LIMITS):
        return dispatch.fresh_machine(self.program, limits,
            self.plan if plan is None else plan, machine_type=IndependentMachine)

    @staticmethod
    def invoke(machine):
        try:
            result = ("return", machine.invoke(machine.functions["calculate"], [2, 3]))
        except (runtime.HIAProgramTrap, runtime.HIAProgramBudgetExceeded,
                runtime.HIAProgramRejected) as error:
            result = ("exception", type(error), str(error), vars(error))
        counters = {key: value for key, value in vars(machine).items()
                    if type(value) in (int, bool, str, float, type(None))}
        return result, counters, machine.resources()

    def test_fresh_independent_type_every_tick_and_counter_match_original(self):
        old = IndependentMachine(self.program, *LIMITS)
        new = self.machine()
        self.assertIs(type(new), IndependentMachine)
        self.assertIs(new._dispatch_plan, self.plan)
        self.assertEqual(self.invoke(new), self.invoke(old))
        self.assertNotIn("invoke", vars(new))
        self.assertIsNone(new.scalar_reference)
        self.assertIsNone(new.package_scalar_reference())
        another = self.machine()
        self.assertIsNot(another, new)
        self.assertEqual(another.steps, 0)
        self.assertIsNot(another.owners, new.owners)
        self.assertIsNot(another.chains, new.chains)

    def test_original_step_and_call_depth_limits_are_not_skipped(self):
        old = IndependentMachine(self.program, *LIMITS)
        self.invoke(old)
        for steps in (0, old.steps - 1, old.steps, old.steps + 1):
            for depth in (-1, 0, 1):
                with self.subTest(steps=steps, depth=depth):
                    limits = (steps, 16 << 20, None, depth)
                    self.assertEqual(self.invoke(self.machine(limits=limits)),
                        self.invoke(IndependentMachine(self.program, *limits)))

    def test_package_native_is_forbidden_and_constructor_still_selects_once(self):
        calls = []
        def selected():
            calls.append("selected")
            return None
        def forbidden(*arguments):
            raise AssertionError("base package/native fallback must not run")
        with patch.object(runtime, "selected_scalar_reference", selected), \
             patch.object(runtime._Machine, "package_scalar_reference", forbidden):
            machine = self.machine()
            self.assertEqual(self.invoke(machine)[0], ("return", [5]))
            self.assertEqual(calls, ["selected"])

    def test_constructor_override_is_invoked_before_fallback(self):
        previous = runtime._Machine.__init__
        calls = []
        def initialize(machine, *limits):
            calls.append("constructor")
            previous(machine, *limits)
        with patch.object(IndependentMachine, "__init__", initialize):
            self.assertIsNone(dispatch.prepare_runtime_dispatch(
                self.program, machine_type=IndependentMachine))
            machine = self.machine()
            self.assertEqual(calls, ["constructor"])
            self.assertNotIn("_dispatch_plan", vars(machine))
            self.assertEqual(self.invoke(machine)[0], ("return", [5]))

    def test_constructor_exception_identity_is_preserved(self):
        error = RuntimeError("actual independent constructor exception")
        def initialize(machine, *arguments):
            raise error
        with patch.object(IndependentMachine, "__init__", initialize):
            with self.assertRaises(RuntimeError) as caught:
                self.machine()
            self.assertIs(caught.exception, error)

    def test_operation_override_and_code_change_preserve_dynamic_execution(self):
        error = LookupError("actual independent operation")
        def operation(machine, instruction, env, depth):
            raise error
        with patch.object(IndependentMachine, "operation", operation):
            self.assertIsNone(dispatch.prepare_runtime_dispatch(
                self.program, machine_type=IndependentMachine))
            machine = self.machine()
            self.assertNotIn("_dispatch_plan", vars(machine))
            with self.assertRaises(LookupError) as caught:
                machine.invoke(machine.functions["calculate"], [2, 3])
            self.assertIs(caught.exception, error)
        machine = self.machine()
        with patch.object(IndependentMachine, "operation", operation):
            with self.assertRaises(LookupError) as caught:
                machine.invoke(machine.functions["calculate"], [2, 3])
            self.assertIs(caught.exception, error)
            self.assertNotIn("invoke", vars(machine))

    def test_late_class_invocation_is_not_hidden_by_instance_dispatch(self):
        machine = self.machine()
        calls = []
        def invoke(current, function, arguments, depth=0):
            calls.append((current, function, arguments, depth))
            return [73]
        with patch.object(IndependentMachine, "invoke", invoke):
            self.assertIsNone(dispatch.prepare_runtime_dispatch(
                self.program, machine_type=IndependentMachine))
            self.assertEqual(machine.invoke(machine.functions["calculate"], [2, 3]), [73])
            self.assertIs(calls[0][0], machine)
            self.assertNotIn("invoke", vars(machine))
            next_machine = self.machine()
            self.assertNotIn("_dispatch_plan", vars(next_machine))
            self.assertEqual(next_machine.invoke(next_machine.functions["calculate"], [2, 3]), [73])

    def test_instance_and_nested_invocation_replacements_remain_live(self):
        parameters = [("a", "i32"), ("b", "i32")]
        document = m(
            f("callee", parameters, ["i32"], ["trap"], [
                b("entry", parameters,
                  [i("int.add.checked", ["a", "b"], [("sum", "i32")])], ret("sum"))]),
            f("caller", parameters, ["i32"], ["trap"], [
                b("entry", parameters,
                  [i("call", ["a", "b"], [("sum", "i32")], function="callee")], ret("sum"))]))
        program = metadata.prepare_runtime_program(verify_program(document))
        plan = dispatch.prepare_runtime_dispatch(program, machine_type=IndependentMachine)
        machine = plan.new_machine(program, *LIMITS)
        before = runtime._Machine.tick
        def changed(current, function, arguments, depth=0):
            return [97]
        def tick(current):
            before(current)
            if current.steps == 2:
                IndependentMachine.invoke = changed
        try:
            with patch.object(runtime._Machine, "tick", tick):
                self.assertEqual(machine.invoke(machine.functions["caller"], [2, 3]), [97])
            self.assertNotIn("invoke", vars(machine))
        finally:
            if "invoke" in vars(IndependentMachine):
                del IndependentMachine.invoke
        machine = self.machine()
        replacement = lambda function, arguments, depth=0: [89]
        machine.invoke = replacement
        self.assertEqual(machine.invoke(machine.functions["calculate"], [2, 3]), [89])
        self.plan._release(machine)
        self.assertIs(machine.invoke, replacement)

    def test_subclass_descriptors_metaclass_and_extra_behavior_do_not_acquire_fast_path(self):
        for name in ("__init__", "operation", "invoke"):
            with self.subTest(name=name), patch.object(
                    IndependentMachine, name, staticmethod(getattr(runtime._Machine, name))):
                self.assertIsNone(dispatch.prepare_runtime_dispatch(
                    self.program, machine_type=IndependentMachine))
        class Extra(IndependentMachine):
            pass
        class CustomMeta(type):
            pass
        class Custom(runtime._Machine, metaclass=CustomMeta):
            def package_scalar_reference(self):
                return None
        class Attribute(runtime._Machine):
            def package_scalar_reference(self):
                return None
            def __getattribute__(self, name):
                return object.__getattribute__(self, name)
        for cls in (Extra, Custom, Attribute):
            with self.subTest(cls=cls):
                self.assertIsNone(dispatch.prepare_runtime_dispatch(
                    self.program, machine_type=cls))
        with patch.object(IndependentMachine, "extra_state", 1, create=True):
            self.assertIsNone(dispatch.prepare_runtime_dispatch(
                self.program, machine_type=IndependentMachine))
            machine = self.machine()
            self.assertNotIn("_dispatch_plan", vars(machine))

    def test_machine_type_cannot_be_silently_substituted(self):
        old = dispatch.fresh_machine(self.program, LIMITS, self.plan)
        self.assertIs(type(old), runtime._Machine)
        self.assertNotIn("_dispatch_plan", vars(old))
        plain = dispatch.prepare_runtime_dispatch(self.program)
        machine = dispatch.fresh_machine(
            self.program, LIMITS, plain, machine_type=IndependentMachine)
        self.assertIs(type(machine), IndependentMachine)
        self.assertNotIn("_dispatch_plan", vars(machine))

    def test_changed_program_and_root_exception_release_own_binding(self):
        changed = metadata.prepare_runtime_program(verify_program(arithmetic("int.mul.checked")))
        machine = self.plan.new_machine(changed, *LIMITS)
        self.assertNotIn("_dispatch_plan", vars(machine))
        self.assertEqual(self.invoke(machine)[0], ("return", [6]))
        machine = self.machine(limits=(0, 16 << 20, None, 128))
        result = self.invoke(machine)
        self.assertEqual(result[0][0], "exception")
        self.assertNotIn("invoke", vars(machine))
        reference = weakref.ref(machine)
        del machine
        self.assertIsNone(reference())


class IndependentDispatchReaderTests(unittest.TestCase):
    """Real prepared source bindings; synthetic counters only for parser controls."""
    @classmethod
    def setUpClass(cls):
        from tests import hia_slot_operations_observer as observer
        from tests.hia_slot_operations_qualification_support import pin
        old_backend, length = observer._BACKEND, len(observer._SETUP)
        try:
            backend = observer.prepare_backend(ROOT, "vm", None)
            cls.admission = copy.deepcopy(backend["admission"])
            cls.entry = backend["entry"]
        finally:
            observer._BACKEND = old_backend
            del observer._SETUP[length:]
        cls.pins = {name: pin(ROOT / name) for name in reader.VM_DISPATCH_SOURCES}
        cls.pins["examples/hia_bootstrap/slot_operations.hepta"] = pin(
            ROOT / "examples/hia_bootstrap/slot_operations.hepta")
        cls.counts = {"returned_entries": 1, "dispatch_entries": 1,
                      "fallback_entries": 0, "steps_total": 1}

    def test_package_prohibition_replacement_before_preparation_is_rejected(self):
        from tests import hia_slot_operations_observer as observer
        def package(machine):
            return object()
        with patch.object(IndependentMachine, "package_scalar_reference", package):
            with self.assertRaisesRegex(ValueError, "package prohibition"):
                observer._independent_machine(ROOT)
        method = IndependentMachine.package_scalar_reference
        before = method.__code__
        try:
            method.__code__ = package.__code__
            with self.assertRaisesRegex(ValueError, "package prohibition"):
                observer._independent_machine(ROOT)
        finally:
            method.__code__ = before
        with patch.object(IndependentMachine, "package_scalar_reference",
                          staticmethod(method)):
            with self.assertRaisesRegex(ValueError, "package prohibition"):
                observer._independent_machine(ROOT)

    def test_entry_rejects_selected_native_or_late_package_route_before_invocation(self):
        import ctypes
        request = ctypes.create_string_buffer(128)
        before = self.entry.entries
        def run():
            return self.entry(ctypes.addressof(request), 128, 0, 0, 0, 0)
        with patch.object(runtime, "selected_scalar_reference", lambda: object()):
            with self.assertRaisesRegex(AssertionError, "native/package route"):
                run()
        with patch.object(IndependentMachine, "package_scalar_reference", lambda self: object()):
            with self.assertRaisesRegex(AssertionError, "native/package route"):
                run()
        self.assertEqual(self.entry.entries, before)

    def test_rebinding_product_pin_cannot_replace_the_independent_interpreter(self):
        admission, pins = copy.deepcopy(self.admission), copy.deepcopy(self.pins)
        key = "tests/hia_independent_vm.py"
        changed = {"bytes": 331, "sha256": "0" * 64}
        admission["dispatch"]["sources"][key] = changed
        pins[key] = changed
        with self.assertRaisesRegex(ValueError, "no-package interpreter"):
            reader.admit_vm_dispatch(admission, self.counts, pins)

    def test_actual_admitted_source_profile_and_complete_builder_closure(self):
        from tools.build_hia_slot_operations import INPUTS
        from tests.hia_slot_operations_observer import VM_DISPATCH_SOURCES
        self.assertEqual(tuple(VM_DISPATCH_SOURCES), reader.VM_DISPATCH_SOURCES)
        self.assertTrue(set(reader.VM_DISPATCH_SOURCES) <= set(INPUTS))
        self.assertEqual(reader.admit_vm_dispatch(
            self.admission, self.counts, self.pins)["profile"], reader.VM_DISPATCH_PROFILE)
        self.assertEqual(sha256((ROOT / "hepta/hia_program_runtime.py").read_bytes()).hexdigest(),
                         dispatch._RUNTIME_SHA256)

    def test_missing_foreign_or_unbound_dispatch_source_is_rejected(self):
        for change in ("missing", "extra", "foreign", "missing-product"):
            admission, pins = copy.deepcopy(self.admission), copy.deepcopy(self.pins)
            key = "hepta/hia_program_runtime_dispatch.py"
            if change == "missing":
                del admission["dispatch"]["sources"][key]
            elif change == "extra":
                admission["dispatch"]["sources"]["extra"] = {"bytes": 0, "sha256": "0" * 64}
            elif change == "foreign":
                admission["dispatch"]["sources"][key]["sha256"] = "0" * 64
            else:
                del pins[key]
            with self.subTest(change=change), self.assertRaises(ValueError):
                reader.admit_vm_dispatch(admission, self.counts, pins)

    def test_old_unlabelled_native_fallback_and_budget_claims_are_rejected(self):
        mutations = [
            ("dispatch", None), ("native_mapping", True),
            ("native_cold_qualification", True), ("step_limit", 4_000_001),
            ("scratch_bytes", True), ("call_depth", 129)]
        for key, value in mutations:
            admission = copy.deepcopy(self.admission)
            admission[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                reader.admit_vm_dispatch(admission, self.counts, self.pins)
        for key, value in (("profile", "old"), ("native_fallback", True),
                           ("package_fallback", True), ("fresh_machine_per_entry", False),
                           ("instructions", 0), ("preparation_wall_ns", 0),
                           ("preparation_process_cpu_ns", True), ("relations_sha256", "00")):
            admission = copy.deepcopy(self.admission)
            admission["dispatch"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                reader.admit_vm_dispatch(admission, self.counts, self.pins)

    def test_actual_entry_and_tick_accounting_cannot_be_missing_or_inflated(self):
        for key, value in (("dispatch_entries", 0), ("dispatch_entries", True),
                           ("fallback_entries", 1), ("returned_entries", 0),
                           ("steps_total", 0), ("steps_total", 4_000_001),
                           ("steps_total", True)):
            counts = dict(self.counts, **{key: value})
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                reader.admit_vm_dispatch(self.admission, counts, self.pins)


if __name__ == "__main__":
    unittest.main()
