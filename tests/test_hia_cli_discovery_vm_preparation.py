"""Current CLI execution preparation without changing any retained VM source."""
from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
from types import FunctionType, ModuleType
import unittest
from unittest.mock import patch

from hepta import hia_program_runtime as runtime
from hepta.hia_program import verify_program
from tools import hia_cli_discovery_source_history as history
from tools import hia_cli_discovery_controls as controls
from tools import hia_cli_discovery_vm_preparation as preparation
from tests import test_hia_program_runtime_prepared as original

ROOT = Path(__file__).resolve().parents[1]


def observe(function, factory, *arguments):
    namespace = dict(function.__globals__, _Machine=factory)
    return FunctionType(function.__code__, namespace, function.__name__,
                        function.__defaults__, function.__closure__)(*arguments)


class CliVmPreparationTests(unittest.TestCase):
    def test_complete_original_controls_and_runtime_sources_are_unchanged(self):
        for name, digest in preparation.SOURCE_PINS.items():
            self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), digest)
        raw = (ROOT / history.CONTROL).read_bytes()
        selected, proof = history.selected_ast(raw, (preparation.MACHINE_SELECTION,))
        self.assertTrue(proof['complete_inverse_identical'])
        self.assertEqual(proof['fixture_statement_selections'], 1)
        # The original complete function still owns the labels, all three
        # complete buffers, tick count, result checks and terminal source read.
        old = next(n for n in ast.parse(raw).body
                   if isinstance(n, ast.FunctionDef) and n.name == 'vm_controls')
        new = next(n for n in selected.body
                   if isinstance(n, ast.FunctionDef) and n.name == 'vm_controls')
        self.assertEqual(len(old.body), len(new.body))
        self.assertIn('10000000, 8 << 20, None, 128', ast.unparse(new))
        self.assertIn('assert after == actual', ast.unparse(new))
        for altered in (raw.replace(b'10000000, 8 << 20, None, 128',
                                    b'10000001, 8 << 20, None, 128'),
                        raw + b'\nmachine = _Machine(program, 10000000, 8 << 20, None, 128)\n'):
            with self.assertRaises(ValueError):
                history.selected_ast(altered, (preparation.MACHINE_SELECTION,))

    def test_every_case_has_fresh_machine_with_exact_original_limits(self):
        checked = verify_program(original.arithmetic())
        factory = preparation.Preparation()
        first = factory(checked, *original._LIMITS)
        second = factory(checked, *original._LIMITS)
        self.assertIsNot(first, second)
        self.assertIsNot(first.owners, second.owners)
        self.assertIsNot(first.chains, second.chains)
        self.assertEqual(first.invoke(first.functions['calculate'], [2, 3]), [5])
        self.assertEqual(second.steps, 0)
        self.assertEqual(factory.report()['preparations'], 1)
        self.assertEqual(factory.report()['prepared_machines'], 2)
        for field, value in zip(('max_steps', 'max_heap_bytes', 'allocation_fail_at',
                                 'max_call_depth'), original._LIMITS):
            self.assertEqual(getattr(first, field), value)

    def test_arithmetic_traps_allocations_and_step_budget_keep_complete_reports(self):
        factory = preparation.Preparation()
        cases = [
            (original.arithmetic(), 'calculate', (2147483647, 1), original._LIMITS),
            (original.arithmetic('int.add.wrap'), 'calculate', (2147483647, 1), original._LIMITS),
            (original.arithmetic('int.div.checked'), 'calculate', (1, 0), original._LIMITS),
            (original.resource_program(), 'owned', (17, 97), original._LIMITS),
            (original.resource_program(), 'owned', (100, 7), (4000000, 10, None, 128)),
            (original.resource_program(), 'owned', (4, 7), (4000000, 16 << 20, 1, 128)),
            (original.resource_program(), 'owned', (4, 7), (2, 16 << 20, None, 128)),
            (original.joined_loan_program(), 'join', (True,), original._LIMITS),
            (original.joined_loan_program(), 'join', (False,), original._LIMITS),
        ]
        for source, name, arguments, limits in cases:
            with self.subTest(name=name, arguments=arguments, limits=limits):
                program = verify_program(source)
                self.assertEqual(observe(original._observe, factory, program, name, arguments, limits),
                                 original._observe(program, name, arguments, limits))

    def test_three_complete_borrowed_buffers_and_resource_state_match(self):
        program = verify_program(original._borrowed_program())
        factory = preparation.Preparation()
        for value in (0, 37, 255):
            self.assertEqual(observe(original._observe_borrowed, factory, program, value),
                             original._observe_borrowed(program, value))
        self.assertEqual(factory.report()['fresh_machines'], 3)
        self.assertEqual(factory.report()['preparations'], 1)

    def test_late_operation_replacement_is_executed(self):
        program = verify_program(original.arithmetic())
        factory = preparation.Preparation()
        factory(program, *original._LIMITS)
        error = RuntimeError('actual changed VM operation')
        def changed(*arguments):
            raise error
        with patch.object(runtime._Machine, 'operation', changed):
            machine = factory(program, *original._LIMITS)
            with self.assertRaises(RuntimeError) as caught:
                machine.invoke(machine.functions['calculate'], [2, 3])
            self.assertIs(caught.exception, error)
        machine = factory(program, *original._LIMITS)
        self.assertEqual(machine.invoke(machine.functions['calculate'], [2, 3]), [5])

    def test_actual_instruction_time_operation_replacement_is_executed(self):
        program = verify_program(original.arithmetic())
        factory = preparation.Preparation()
        machine = factory(program, *original._LIMITS)
        error = RuntimeError('actual instruction-time operation')
        tick, operation = runtime._Machine.tick, runtime._Machine.operation
        def changed(*arguments):
            raise error
        def changing_tick(current):
            tick(current)
            runtime._Machine.operation = changed
        try:
            with patch.object(runtime._Machine, 'tick', changing_tick):
                with self.assertRaises(RuntimeError) as caught:
                    machine.invoke(machine.functions['calculate'], [2, 3])
                self.assertIs(caught.exception, error)
                # The retained invocation ticks once on entry and once for
                # its first actual operation before observing the replacement.
                self.assertEqual(machine.steps, 2)
        finally:
            runtime._Machine.operation = operation

    def test_changed_complete_program_bytes_use_actual_current_decoder(self):
        program = verify_program(original.arithmetic())
        changed = verify_program(original.arithmetic('int.mul.checked'))
        factory = preparation.Preparation()
        factory(program, *original._LIMITS)
        before = program.canonical_bytes
        try:
            object.__setattr__(program, 'canonical_bytes', changed.canonical_bytes)
            machine = factory(program, *original._LIMITS)
            self.assertEqual(machine.invoke(machine.functions['calculate'], [2, 3]), [6])
            self.assertNotIn('_dispatch_plan', vars(machine))
        finally:
            object.__setattr__(program, 'canonical_bytes', before)

    def test_actual_current_control_selection_binds_whole_physical_sources(self):
        class Held:
            root = ROOT
            def __init__(self):
                self.captured = {}
            def capture(self, name):
                self.captured.setdefault(name, (self.root / name).read_bytes())
                return self.captured[name]
        held = Held()
        current = ModuleType('tools._test_complete_current_controls')
        current.__dict__.update(vars(controls))
        current._current_capabilities = history.current_capabilities
        selected = preparation.select_controls(held, current)
        self.assertIsNot(selected, controls)
        self.assertEqual(selected.VM_LABELS, controls.VM_LABELS)
        self.assertEqual(selected.WORK_BYTES, 131072)
        self.assertIs(selected._prepared_cli_vm, held.vm_preparation)
        self.assertTrue(held.vm_preparation_ast['complete_inverse_identical'])
        self.assertTrue(all(count > 0 for count in
                            held.vm_preparation_ast['loaded_dependency_functions'].values()))
        self.assertEqual(set(held.captured), {preparation.SELF, *preparation.SOURCE_PINS})
        self.assertEqual(held.vm_preparation.report()['fresh_machines'], 0)
        held.captured[history.CONTROL] += b'\n'
        with self.assertRaisesRegex(ValueError, 'preparation source differs'):
            preparation.select_controls(held, current)

    def test_changed_loaded_preparation_bodies_are_refused_before_selection(self):
        class Held:
            root = ROOT
            def capture(self, name):
                return (self.root / name).read_bytes()
        current = ModuleType('tools._test_loaded_current_controls')
        current.__dict__.update(vars(controls))
        current._current_capabilities = history.current_capabilities
        def changed(*args, **kwargs):
            raise AssertionError('changed body must not execute')
        for owner, name in ((preparation.Preparation, '__call__'),
                            (preparation.metadata, 'prepare_runtime_program'),
                            (preparation.dispatch, 'prepare_runtime_dispatch'),
                            (preparation.dispatch, 'fresh_machine'),
                            (preparation.dispatch.RuntimeDispatch, 'new_machine')):
            with self.subTest(name=name), patch.object(owner, name, changed):
                with self.assertRaisesRegex(ValueError, 'loaded complete|loaded complete original'):
                    preparation.select_controls(Held(), current)
        for function in (preparation.Preparation.__call__,
                         preparation.metadata.prepare_runtime_program,
                         preparation.dispatch.prepare_runtime_dispatch):
            original_code = function.__code__
            try:
                function.__code__ = changed.__code__
                with self.assertRaisesRegex(ValueError, 'loaded complete|loaded complete original'):
                    preparation.select_controls(Held(), current)
            finally:
                function.__code__ = original_code

    def test_loaded_property_static_method_and_default_bindings_are_refused(self):
        prepared = preparation.metadata
        dispatch = preparation.dispatch
        raw_metadata = (ROOT / 'hepta/hia_program_runtime_prepared.py').read_bytes()
        raw_dispatch = (ROOT / 'hepta/hia_program_runtime_dispatch.py').read_bytes()
        with patch.object(prepared._PreparedRuntimeProgram, 'sha256', property(lambda self: 'changed')):
            with self.assertRaisesRegex(ValueError, 'loaded complete function'):
                preparation.loaded_preparation_functions(prepared, raw_metadata)
        method = vars(dispatch.RuntimeDispatch)['_original_invoke']
        with patch.object(dispatch.RuntimeDispatch, '_original_invoke', method.__func__):
            with self.assertRaisesRegex(ValueError, 'loaded static method'):
                preparation.loaded_preparation_functions(dispatch, raw_dispatch)
        with patch.object(dispatch._handler, '__defaults__', (123,)):
            with self.assertRaisesRegex(ValueError, 'loaded function defaults'):
                preparation.loaded_preparation_functions(dispatch, raw_dispatch)


if __name__ == '__main__':
    unittest.main()
