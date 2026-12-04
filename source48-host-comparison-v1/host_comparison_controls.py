"""Compare the current hosted VM with the complete, pinned F23 predecessor.

This is a source-only diagnostic. The predecessor is loaded from its unchanged
full file; it is not reconstructed from the candidate or an optimized handler.
"""
from pathlib import Path
from hashlib import sha256
import ast
import importlib.util
import json
import sys
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parent
ROOT = BASE / 'source-host-after'
OLD_PATH = BASE / 'source-before/hepta/hia_program_runtime.py'
OLD_BYTES = OLD_PATH.read_bytes()
assert len(OLD_BYTES) == 52550
assert sha256(OLD_BYTES).hexdigest() == '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca'
sys.path.insert(0, str(ROOT))
from hepta import hia_program_runtime as current
from hepta import hia_reference_runtime_sources as history
from hepta.hia_program import verify_program
from tests.hia_independent_vm import prepare_independent_runtime
from tests.test_hia_program import b, c, f, i, m, ret

SPEC = importlib.util.spec_from_file_location('hepta._comparison_f23_predecessor', OLD_PATH)
old = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = old
SPEC.loader.exec_module(old)


class OldIndependentMachine(old._Machine):
    def package_scalar_reference(self):
        return None


class HostedComparisonControls(unittest.TestCase):
    def setUp(self):
        self.forbidden = []
        for name in (
            'hepta.hia_default_native.default_integer_image',
            'hepta.hia_slot_operations_native.NativeSlotOperations.__init__',
            'hepta.hia_program_runtime_dispatch.RuntimeDispatch.__init__',
            'hepta.hia_program_runtime_dispatch.RuntimeDispatch.new_machine',
            'hepta.hia_program_runtime_dispatch.prepare_runtime_dispatch',
            'hepta.hia_program_runtime_dispatch.fresh_machine',
        ):
            self.forbidden.append(self.enterContext(patch(name, side_effect=AssertionError(name))))

    def tearDown(self):
        for forbidden in self.forbidden:
            forbidden.assert_not_called()
        self.assertEqual(OLD_PATH.read_bytes(), OLD_BYTES)

    @staticmethod
    def document(opcode='compare.lt'):
        parameters = [('a', 'i32'), ('b', 'i32')]
        return m(f('compare', parameters, ['bool'], [], [
            b('entry', parameters, [i(opcode, ['a', 'b'], [('value', 'bool')])], ret('value'))]))

    @staticmethod
    def constants():
        return m(f('compare', [], ['bool'], [], [b('entry', [], [
            c('a', 'i32', 2), c('b', 'i32', 3),
            i('compare.lt', ['a', 'b'], [('value', 'bool')])], ret('value'))]))

    def machines(self, document=None, steps=256):
        checked = verify_program(self.document() if document is None else document)
        program, factory = prepare_independent_runtime(checked)
        return (OldIndependentMachine(program, steps, 1 << 20, None, 128),
                factory(program, steps, 1 << 20, None, 128))

    @staticmethod
    def observation(machine, arguments):
        try:
            result = ('returned', machine.invoke(machine.functions['compare'], arguments))
        except BaseException as error:
            result = ('raised', type(error).__name__, str(error), getattr(error, 'code', None))
        return result, machine.steps, machine.resources()

    @staticmethod
    def operate(machine, instruction, values):
        env = {'a': values[0], 'b': values[1]}
        try:
            result = ('returned', machine.operation(instruction, env, 0))
        except BaseException as error:
            result = ('raised', type(error).__name__, str(error), error.args)
        return result, env.get('value', '<absent>'), machine.steps, machine.resources()

    def test_only_the_comparison_branch_changes_and_full_history_is_exact(self):
        before, after = ast.parse(OLD_BYTES), ast.parse(Path(current.__file__).read_bytes())
        def machine(tree):
            return next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == '_Machine')
        old_class, new_class = machine(before), machine(after)
        old_operation = next(n for n in old_class.body if isinstance(n, ast.FunctionDef) and n.name == 'operation')
        new_operation = next(n for n in new_class.body if isinstance(n, ast.FunctionDef) and n.name == 'operation')
        def comparison(function):
            return next(n for n in ast.walk(function) if isinstance(n, ast.If)
                        and ast.unparse(n.test) == "op.startswith('compare.')")
        old_branch, new_branch = comparison(old_operation), comparison(new_operation)
        self.assertEqual(len(old_branch.body), 2)
        new_branch.body = old_branch.body
        self.assertEqual(ast.dump(after, include_attributes=False), ast.dump(before, include_attributes=False))
        new_bytes = Path(current.__file__).read_bytes()
        self.assertEqual(history.PACKAGE_SCALAR_SHA256, sha256(new_bytes).hexdigest())
        self.assertEqual(history.word_runtime_source(new_bytes), history.word_runtime_source(OLD_BYTES))
        self.assertEqual(sha256(history.word_runtime_source(new_bytes)).hexdigest(),
                         'db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0')
        with self.assertRaises(ValueError):
            history.word_runtime_source(new_bytes + b'\n')

    def test_all_six_exact_integer_comparisons_preserve_values_ticks_and_resources(self):
        for suffix in ('eq', 'ne', 'lt', 'le', 'gt', 'ge'):
            for values in ([0, 0], [2, 3], [3, 2], [-2147483648, 2147483647],
                           [2147483647, -2147483648], [-1, -1]):
                with self.subTest(opcode=suffix, values=values):
                    original, candidate = self.machines(self.document('compare.' + suffix))
                    expected = self.observation(original, values)
                    actual = self.observation(candidate, values)
                    self.assertEqual(actual, expected)
                    self.assertEqual(actual[1], 3)

    def test_bool_subclass_and_private_operands_keep_all_six_ordered_callbacks(self):
        events = []
        class Number(int):
            def __eq__(self, value): events.append('eq'); return int(self) == int(value)
            def __ne__(self, value): events.append('ne'); return int(self) != int(value)
            def __lt__(self, value): events.append('lt'); return int(self) < int(value)
            def __le__(self, value): events.append('le'); return int(self) <= int(value)
            def __gt__(self, value): events.append('gt'); return int(self) > int(value)
            def __ge__(self, value): events.append('ge'); return int(self) >= int(value)
        class Private:
            def __getattribute__(self, key):
                if key == '__class__':
                    raise AssertionError('operand __class__ was consulted')
                return object.__getattribute__(self, key)
            def __eq__(self, value): events.append('eq'); return False
            def __ne__(self, value): events.append('ne'); return True
            def __lt__(self, value): events.append('lt'); return True
            def __le__(self, value): events.append('le'); return True
            def __gt__(self, value): events.append('gt'); return False
            def __ge__(self, value): events.append('ge'); return False
        for suffix in ('eq', 'ne', 'lt', 'le', 'gt', 'ge'):
            instruction = i('compare.' + suffix, ['a', 'b'], [('value', 'bool')])
            for values, callbacks in (([False, True], []), ([Number(2), 3], ['eq', 'ne', 'lt', 'le', 'gt', 'ge']),
                                      ([Private(), Private()], ['eq', 'ne', 'lt', 'le', 'gt', 'ge'])):
                original, candidate = self.machines()
                events.clear(); expected = self.operate(original, instruction, values); prior = events[:]
                events.clear(); actual = self.operate(candidate, instruction, values)
                self.assertEqual(actual, expected)
                self.assertEqual(events, prior)
                self.assertEqual(events, callbacks)

    def test_nonselected_comparison_preserves_original_exception_identity(self):
        error = LookupError('original nonselected less-than callback')
        events = []
        class Number(int):
            def __eq__(self, value): events.append('eq'); return True
            def __ne__(self, value): events.append('ne'); return False
            def __lt__(self, value): events.append('lt'); raise error
        instruction = i('compare.eq', ['a', 'b'], [('value', 'bool')])
        for machine in self.machines():
            events.clear()
            with self.assertRaises(LookupError) as caught:
                machine.operation(instruction, {'a': Number(2), 'b': 3}, 0)
            self.assertIs(caught.exception, error)
            self.assertEqual(events, ['eq', 'ne', 'lt'])

    def test_opcode_subclass_preserves_all_original_hash_equality_and_prefix_effects(self):
        events = []
        class Opcode(str):
            def __getattribute__(self, key):
                if key == '__class__':
                    raise AssertionError('opcode __class__ was consulted')
                return str.__getattribute__(self, key)
            def __eq__(self, value): events.append(('eq', value)); return str.__eq__(self, value)
            def __hash__(self): events.append(('hash',)); return str.__hash__(self)
            def startswith(self, prefix, *args):
                events.append(('prefix', prefix)); return str.startswith(self, prefix, *args)
        for suffix in ('eq', 'ne', 'lt', 'le', 'gt', 'ge'):
            instruction = i(Opcode('compare.' + suffix), ['a', 'b'], [('value', 'bool')])
            original, candidate = self.machines()
            events.clear(); expected = self.operate(original, instruction, [2, 3]); prior = events[:]
            events.clear(); actual = self.operate(candidate, instruction, [2, 3])
            self.assertEqual(actual, expected)
            self.assertEqual(events, prior)
            self.assertIn(('prefix', 'compare.'), events)

    def test_unknown_opcode_retains_original_complete_fallback_and_error(self):
        instruction = i('compare.unknown', ['a', 'b'], [('value', 'bool')])
        original, candidate = self.machines()
        expected = self.operate(original, instruction, [2, 3])
        actual = self.operate(candidate, instruction, [2, 3])
        self.assertEqual(actual, expected)
        self.assertEqual(actual[0], ('raised', 'KeyError', "'compare.unknown'", ('compare.unknown',)))

    def test_added_runtime_type_and_int_globals_are_not_consulted(self):
        instruction = i('compare.lt', ['a', 'b'], [('value', 'bool')])
        observations = []
        for module, machine in zip((old, current), self.machines()):
            with patch.object(module, 'type', create=True, side_effect=AssertionError('new global type')) as kind, \
                 patch.object(module, 'int', create=True, side_effect=AssertionError('new global int')) as integer:
                observations.append(self.operate(machine, instruction, [2, 3]))
                kind.assert_not_called(); integer.assert_not_called()
        self.assertEqual(*observations)
        self.assertIs(observations[1][1], True)

    def test_each_original_tick_budget_and_interrupt_identity_are_kept(self):
        for limit in range(7):
            original, candidate = self.machines(steps=limit)
            self.assertEqual(self.observation(candidate, [2, 3]), self.observation(original, [2, 3]))
        error = KeyboardInterrupt('same actual tick interruption')
        for module, machine in zip((old, current), self.machines()):
            tick = module._Machine.tick
            def interrupt(subject):
                tick(subject)
                if subject.steps == 2:
                    raise error
            with patch.object(module._Machine, 'tick', interrupt):
                with self.assertRaises(KeyboardInterrupt) as caught:
                    machine.invoke(machine.functions['compare'], [2, 3])
                self.assertIs(caught.exception, error)
                self.assertEqual(machine.steps, 2)

    def test_operation_replaced_during_tick_is_used_by_the_next_original_operation(self):
        observations = []
        for module, machine in zip((old, current), self.machines(self.constants())):
            operation, tick = module._Machine.operation, module._Machine.tick
            events = []
            def replacement(subject, instruction, environment, depth):
                events.append((instruction['op'], subject.steps))
                return operation(subject, instruction, environment, depth)
            def change(subject):
                tick(subject)
                if subject.steps == 3:
                    module._Machine.operation = replacement
            try:
                with patch.object(module._Machine, 'tick', change):
                    observations.append((self.observation(machine, []), events))
            finally:
                module._Machine.operation = operation
        self.assertEqual(*observations)
        self.assertEqual(observations[1][1], [('const', 3), ('compare.lt', 4)])

    def test_live_operation_code_mutation_preserves_the_actual_error_and_tick(self):
        observations = []
        for module, machine in zip((old, current), self.machines(self.constants())):
            operation, tick = module._Machine.operation, module._Machine.tick
            code = operation.__code__
            def replaced(self, instruction, environment, depth):
                raise RuntimeError('actual changed original operation code')
            def change(subject):
                tick(subject)
                if subject.steps == 3:
                    operation.__code__ = replaced.__code__
            try:
                with patch.object(module._Machine, 'tick', change):
                    observations.append(self.observation(machine, []))
            finally:
                operation.__code__ = code
        self.assertEqual(*observations)
        self.assertEqual(observations[1][0][1], 'RuntimeError')
        self.assertEqual(observations[1][1], 3)

    def test_original_scalar_validation_is_live_and_preserves_exception_identity(self):
        error = RuntimeError('actual scalar validation')
        instruction = i('compare.lt', ['a', 'b'], [('value', 'bool')])
        calls = []
        def reject(*args):
            calls.append(args)
            raise error
        for module, machine in zip((old, current), self.machines()):
            calls.clear()
            with patch.object(module, 'scalar_value_valid', reject):
                with self.assertRaises(RuntimeError) as caught:
                    machine.operation(instruction, {'a': 2, 'b': 3}, 0)
            self.assertIs(caught.exception, error)
            self.assertEqual(calls, [(True, 'bool')])

    def test_existing_explicit_scalar_prefixes_keep_original_priority(self):
        instruction = i('compare.lt', ['a', 'b'], [('value', 'bool')])
        observations = []
        for machine in self.machines():
            calls = []
            class Scalar:
                def operation(self, opcode, typ, args):
                    calls.append(('explicit', opcode, typ, args)); return False
                def package_integer_operation(self, opcode, typ, args):
                    calls.append(('package', opcode, typ, args)); return False
            machine.scalar_reference = Scalar()
            first = self.operate(machine, instruction, [2, 3])
            machine.scalar_reference = None
            machine.package_scalar_reference = lambda: Scalar()
            second = self.operate(machine, instruction, [2, 3])
            observations.append((first, second, calls))
        self.assertEqual(*observations)
        self.assertEqual(observations[1][2], [('explicit', 'compare.lt', 'bool', [2, 3]),
                                            ('package', 'compare.lt', 'bool', [2, 3])])


if __name__ == '__main__':
    unittest.main(verbosity=2)
