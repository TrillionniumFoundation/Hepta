"""The Slot reference interpreter must not consult an installed native image."""
from __future__ import annotations

import ctypes
import struct
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Owner, _View
from tests.hia_independent_vm_blocks import prepare_independent_runtime
from hepta.hia_slot_operations_native import SOURCE
from hepta.hia_slot_operations_protocol import (
    CLAIM, CLAIMED, INITIALIZE, ISSUED, MODES, OUTPUT_BYTES, REQUEST_BYTES,
    REQUEST_MAGIC, RESULT_MAGIC, STATE_BYTES, STATE_MAGIC,
)
from tests.hia_slot_operations_observer import _VMEntry


class SlotVMOracleIndependenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prepared = prepare_independent_runtime(assemble_program(SOURCE.read_bytes()))

    def setUp(self):
        self.package = self.enterContext(patch(
            'hepta.hia_default_native.default_integer_image',
            side_effect=AssertionError('independent Slot VM consulted a package image')))
        self.mapping = self.enterContext(patch(
            'hepta.hia_slot_operations_native.NativeSlotOperations.__init__',
            side_effect=AssertionError('independent Slot VM mapped a native controller')))
        self.entry = _VMEntry(*self.prepared, _Owner, _View)

    def invoke(self, raw, state):
        source = ctypes.create_string_buffer(raw, REQUEST_BYTES)
        output = ctypes.create_string_buffer(OUTPUT_BYTES)
        code = self.entry(source, REQUEST_BYTES, output, OUTPUT_BYTES, state, STATE_BYTES)
        self.assertEqual(source.raw, raw)
        return code, output.raw

    def test_all_fifteen_initialization_and_claim_routes_remain_interpreted(self):
        identity = (0x123456789ABCDEF, 0xFEDCBA987654321)
        for name, mode in MODES.items():
            with self.subTest(method=name):
                state = ctypes.create_string_buffer(STATE_BYTES)
                raw = struct.pack('<16Q', REQUEST_MAGIC, INITIALIZE, 0, 0, 0,
                                  mode, *identity, *([0] * 8))
                code, output = self.invoke(raw, state)
                self.assertEqual(code, OUTPUT_BYTES)
                words = struct.unpack('<12Q', output)
                state_words = struct.unpack('<24Q', state.raw)
                self.assertEqual(words[:2], (RESULT_MAGIC, 0))
                self.assertGreater(words[2], 0)
                self.assertEqual(words[3:7], (1, ISSUED, mode, 0))
                self.assertEqual(words[8:10], identity)
                self.assertEqual(state_words[:3], (STATE_MAGIC, 1, mode))
                raw = struct.pack('<16Q', REQUEST_MAGIC, CLAIM, 1, words[2], 0,
                                  mode, *identity, *([0] * 8))
                code, claimed = self.invoke(raw, state)
                self.assertEqual(code, OUTPUT_BYTES)
                claimed_words = struct.unpack('<12Q', claimed)
                self.assertEqual(claimed_words[:4], words[:4])
                self.assertEqual(claimed_words[4:7], (CLAIMED, mode, 0))
                self.assertEqual(claimed_words[8:10], identity)
        self.assertEqual(self.entry.entries, 30)
        self.assertEqual(self.entry.events, {'0': 15, '1': 15})
        self.package.assert_not_called()
        self.mapping.assert_not_called()

    def test_invalid_request_keeps_state_untouched_without_native_consultation(self):
        state = ctypes.create_string_buffer(STATE_BYTES)
        code, output = self.invoke(bytes(REQUEST_BYTES), state)
        self.assertEqual(code, 4294967293)
        self.assertEqual(output, bytes(OUTPUT_BYTES))
        self.assertEqual(state.raw, bytes(STATE_BYTES))
        self.package.assert_not_called()
        self.mapping.assert_not_called()


class IndependentBlockControls(unittest.TestCase):
    """Every observation still reaches the original live interpreter operation."""

    @staticmethod
    def program():
        return assemble_program(b"""hia-asm.v1 hepta.hia.program.v8 independent_blocks
fn f0() -> (u64) effects(read,write,trap) entry(b0)
block b0()
  v0:u64 = const() {"value":2}
  v1:u64 = const() {"value":3}
  v2:u64 = int.add.wrap(v0,v1)
  ret(v2)
end
""")

    def setUp(self):
        self.package = self.enterContext(patch(
            'hepta.hia_default_native.default_integer_image',
            side_effect=AssertionError('independent VM consulted a package image')))
        self.mapping = self.enterContext(patch(
            'hepta.hia_slot_operations_native.NativeSlotOperations.__init__',
            side_effect=AssertionError('independent VM mapped a native controller')))

    def tearDown(self):
        self.package.assert_not_called()
        self.mapping.assert_not_called()

    def prepared(self, steps=128, depth=128):
        program, factory = prepare_independent_runtime(self.program())
        return program, factory, factory(program, steps, 1 << 20, None, depth)

    @staticmethod
    def result(machine, function, arguments, depth=None):
        try:
            value = (machine.invoke(function, arguments) if depth is None
                     else machine.invoke(function, arguments, depth))
        except BaseException as error:
            return type(error), str(error), machine.steps
        return value, machine.steps, machine.allocations, machine.frees

    def test_fresh_arguments_and_each_original_step_boundary(self):
        from tests.hia_independent_vm import IndependentMachine
        source = b"""hia-asm.v1 hepta.hia.program.v8 independent_arguments
fn f0(v0:u64,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64,v1:u64)
  v2:u64 = int.add.wrap(v0,v1)
  ret(v2)
end
"""
        for arguments in ([2, 3], [17, 29], [(1 << 64) - 1, 2]):
            for limit in range(5):
                with self.subTest(arguments=arguments, max_steps=limit):
                    program, factory = prepare_independent_runtime(assemble_program(source))
                    actual = factory(program, limit, 1 << 20, None, 128)
                    prior = IndependentMachine(program, limit, 1 << 20, None, 128)
                    self.assertEqual(self.result(actual, actual.functions['f0'], arguments),
                                     self.result(prior, prior.functions['f0'], arguments))
                    self.assertIsNot(actual.owners, prior.owners)
                    self.assertIsNot(actual.chains, prior.chains)

    def test_every_operation_uses_the_actual_original_function_and_tick(self):
        from hepta.hia_program_runtime import _Machine
        program, factory, machine = self.prepared()
        original, code = _Machine.operation, _Machine.operation.__code__
        seen = []

        def observe(current, instruction, environment, depth):
            self.assertIs(original.__code__, code)
            seen.append((instruction['op'], current.steps))
            return original(current, instruction, environment, depth)

        with patch.object(_Machine, 'operation', new=observe):
            self.assertEqual(machine.invoke(machine.functions['f0'], []), [5])
        self.assertEqual(seen, [('const', 2), ('const', 3), ('int.add.wrap', 4)])
        self.assertEqual(machine.steps, 5)

    def test_in_place_operation_code_replacement_keeps_the_original_error(self):
        from hepta.hia_program_runtime import _Machine
        from tests.hia_independent_vm import IndependentMachine
        program, factory, machine = self.prepared()
        prior = IndependentMachine(program, 128, 1 << 20, None, 128)
        original, code = _Machine.operation, _Machine.operation.__code__

        def replacement(self, instruction, environment, depth):
            raise RuntimeError('changed live operation')

        try:
            original.__code__ = replacement.__code__
            self.assertEqual(self.result(machine, machine.functions['f0'], []),
                             self.result(prior, prior.functions['f0'], []))
            self.assertEqual(machine.steps, 2)
        finally:
            original.__code__ = code

    def test_in_place_invoke_code_replacement_keeps_the_original_error(self):
        from hepta.hia_program_runtime import _Machine
        from tests.hia_independent_vm import IndependentMachine
        program, factory, machine = self.prepared()
        prior = IndependentMachine(program, 128, 1 << 20, None, 128)
        original, code = _Machine.invoke, _Machine.invoke.__code__

        def replacement(self, function, arguments, depth=0):
            raise RuntimeError('changed live invocation')

        try:
            original.__code__ = replacement.__code__
            self.assertEqual(self.result(machine, machine.functions['f0'], []),
                             self.result(prior, prior.functions['f0'], []))
            self.assertEqual(machine.steps, 0)
        finally:
            original.__code__ = code

    def test_changed_omitted_default_keeps_explicit_depth_distinct(self):
        from hepta.hia_program_runtime import _Machine, HIAProgramBudgetExceeded
        program, factory, implicit = self.prepared(depth=1)
        explicit = factory(program, 128, 1 << 20, None, 1)
        original, defaults = _Machine.invoke, _Machine.invoke.__defaults__
        try:
            original.__defaults__ = (1,)
            with self.assertRaises(HIAProgramBudgetExceeded) as caught:
                implicit.invoke(implicit.functions['f0'], [])
            self.assertEqual(caught.exception.code, 'calls')
            self.assertEqual(implicit.steps, 0)
            self.assertEqual(explicit.invoke(explicit.functions['f0'], [], 0), [5])
            self.assertEqual(explicit.steps, 5)
        finally:
            original.__defaults__ = defaults

    def test_interrupt_identity_and_original_tick_are_preserved(self):
        from hepta.hia_program_runtime import _Machine
        program, factory, machine = self.prepared()
        original = _Machine.tick
        interruption = KeyboardInterrupt('original tick boundary')

        def tick(current):
            original(current)
            if current.steps == 2:
                raise interruption

        with patch.object(_Machine, 'tick', new=tick):
            with self.assertRaises(KeyboardInterrupt) as caught:
                machine.invoke(machine.functions['f0'], [])
        self.assertIs(caught.exception, interruption)
        self.assertEqual(machine.steps, 2)

    def test_foreign_functions_preserve_original_error_precedence(self):
        from tests.hia_independent_vm import IndependentMachine
        for function in (None, {}, {'name': 'foreign'}):
            for depth_limit in (0, 128):
                with self.subTest(function=function, max_call_depth=depth_limit):
                    program, factory, machine = self.prepared(depth=depth_limit)
                    prior = IndependentMachine(program, 128, 1 << 20, None, depth_limit)
                    self.assertEqual(self.result(machine, function, []),
                                     self.result(prior, function, []))

    def test_root_methods_release_without_collection_at_explicit_depths(self):
        import gc
        import weakref
        enabled = gc.isenabled()
        gc.disable()
        try:
            for depth in (0, 1):
                program, factory, machine = self.prepared()
                reference = weakref.ref(machine)
                self.assertEqual(machine.invoke(machine.functions['f0'], [], depth), [5])
                self.assertNotIn('invoke', vars(machine))
                del machine
                self.assertIsNone(reference())
        finally:
            if enabled:
                gc.enable()


if __name__ == '__main__':
    unittest.main()
