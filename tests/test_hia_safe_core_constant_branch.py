"""Exact native constant-branch pruning preserves reachable stack and trap paths."""
from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from hepta.hia_machine_x64 import Code
from hepta.hia_safe_core import _Theory
from hepta.hia_safe_core_x64 import Executor
from hepta.hia_safe_core_x64_decode_native import SELECTOR, installed_safe_core_x64_decode


class ConstantBranchNativeTests(unittest.TestCase):
    def setUp(self):
        selected = os.environ.get(SELECTOR)
        if not selected:
            self.skipTest('requires a bound HIA Safe Core x86 decoder')
        self.native = installed_safe_core_x64_decode(selected)

    @staticmethod
    def finish(code, *, aligned=True):
        code.label('abort')
        if aligned:
            code.push('rbp')
        code.call('abort')
        code.ud2()
        text, relocations = code.finalize()
        return {'text': text, 'entry': 0,
                'calls': {row['offset'] - 1: row['symbol'] for row in relocations}}

    def projection(self, binding, words=0, *, signed=False):
        return self.native.project_scalar_values(binding, words, allow_unsigned_multiply=True,
                                                 allow_signed=signed)

    def reference(self, binding, words=0, *, signed=False):
        import z3
        # Independently decode and execute the final bytes; neither the native
        # projector nor its literal-condition helper is available to this path.
        with patch('hepta.hia_safe_core_x64_decode_native.selected_safe_core_x64_decode',
                   return_value=None):
            theory = _Theory(z3, 15000)
            theory.arguments({'params': [{'name': 'a' + str(i), 'type': 'u64'}
                                         for i in range(words)]})
            machine = Executor(theory, binding, theory.words, None, allow_unsigned_multiply=True,
                               allow_signed=signed)
            outcomes = machine.run()
        return machine, outcomes

    def assert_single_path(self, binding, aborted, *, signed=False):
        projection = self.projection(binding, signed=signed)
        self.assertIsNotNone(projection)
        nodes, _, stop, counts = projection
        self.assertEqual(nodes[stop], (2, 1, 0, 0, int(aborted)))
        self.assertEqual(counts['machine_terminal_paths'], 1)
        self.assertEqual(counts['maximum_observed_stack_bytes'], 16 if aborted else 0)
        machine, outcomes = self.reference(binding, signed=signed)
        self.assertEqual([row['kind'] for row in outcomes], ['abort' if aborted else 'return'])
        self.assertEqual(-machine.minimum_stack_offset, counts['maximum_observed_stack_bytes'])

    def test_literal_test_and_compare_guards_match_independent_execution(self):
        values = ((0, 0), (0, 7), (7, 0), (7, 7), (7, 8),
                  ((1 << 64) - 1, (1 << 64) - 1), (1 << 63, 1))
        for operation in ('test', 'cmp'):
            for left, right in values:
                for condition in ('e', 'ne'):
                    with self.subTest(operation=operation, left=left, right=right, condition=condition):
                        code = Code()
                        code.mov_imm('rax', left)
                        code.mov_imm('rcx', right)
                        getattr(code, operation)('rax', 'rcx')
                        code.jcc(condition, 'abort')
                        code.mov_imm('rax', 23)
                        code.ret()
                        equal = (left & right) == 0 if operation == 'test' else left == right
                        self.assert_single_path(self.finish(code), equal == (condition == 'e'))

    def test_unsigned_full_product_carry_and_overflow_use_unbounded_integer_oracle(self):
        mask = (1 << 64) - 1
        for left, right in ((0, mask), (mask, 0), (1, mask), (mask, 1),
                            (1 << 32, 1 << 32), (mask, 2), (7, 7),
                            ((1 << 32) + 1, (1 << 32) - 1),
                            ((1 << 32) + 2, (1 << 32) - 1),
                            ((1 << 32) - 1, (1 << 32) + 1),
                            ((1 << 32) - 1, (1 << 32) + 2)):
            for condition in ('b', 'ae', 'o', 'no'):
                with self.subTest(left=left, right=right, condition=condition):
                    code = Code()
                    code.mov_imm('rax', left)
                    code.mov_imm('rcx', right)
                    code.mul('rcx')
                    code.jcc(condition, 'abort')
                    code.ret()
                    overflow = left * right > mask
                    # OF branches belong to the reviewed signed-condition profile;
                    # the tested MUL operation still has an unsigned full product.
                    self.assert_single_path(self.finish(code), overflow == (condition in ('b', 'o')),
                                            signed=condition in ('o', 'no'))

    def test_symbolic_input_keeps_both_paths_and_the_abort_stack(self):
        code = Code()
        code.mov_rr('rax', 'rdi')
        code.test('rax', 'rax')
        code.jcc('e', 'abort')
        code.ret()
        binding = self.finish(code)
        _, _, _, counts = self.projection(binding, 1)
        self.assertEqual((counts['machine_terminal_paths'], counts['maximum_observed_stack_bytes']), (2, 16))
        machine, outcomes = self.reference(binding, 1)
        self.assertEqual(len(outcomes), 2)
        self.assertEqual(-machine.minimum_stack_offset, 16)

    def test_constant_guards_preserve_unknown_prefix_replay(self):
        code = Code()
        code.test('rdi', 'rdi')
        code.jcc('e', 'zero')
        code.mov_imm('rax', 7)
        code.mov_imm('rcx', 7)
        code.mul('rcx')
        code.jcc('b', 'abort')
        code.ret()
        code.label('zero')
        code.mov_imm('rcx', 0)
        code.test('rcx', 'rcx')
        code.jcc('e', 'abort')
        code.mov_imm('rax', 23)
        code.ret()
        binding = self.finish(code)
        _, _, _, counts = self.projection(binding, 1)
        self.assertEqual((counts['machine_terminal_paths'], counts['maximum_observed_stack_bytes']), (2, 16))
        machine, outcomes = self.reference(binding, 1)
        self.assertEqual(sorted(row['kind'] for row in outcomes), ['abort', 'return'])
        self.assertEqual(-machine.minimum_stack_offset, 16)

    def test_reachable_bad_abort_alignment_is_still_refused(self):
        for operation in ('test', 'mul'):
            with self.subTest(operation=operation):
                code = Code()
                code.mov_imm('rax', (1 << 63) if operation == 'mul' else 0)
                code.mov_imm('rcx', 2)
                if operation == 'mul':
                    code.mul('rcx')
                else:
                    code.test('rax', 'rax')
                code.jcc('b' if operation == 'mul' else 'e', 'abort')
                code.ret()
                self.assertIsNone(self.projection(self.finish(code, aligned=False)))

    def test_undefined_multiply_flags_do_not_become_constant_decisions(self):
        code = Code()
        code.mov_imm('rax', 7)
        code.mov_imm('rcx', 7)
        code.mul('rcx')
        code.jcc('e', 'abort')
        code.ret()
        self.assertIsNone(self.projection(self.finish(code)))


if __name__ == '__main__':
    unittest.main()
