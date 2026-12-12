"""Complete report equivalence and partial writes for shared HIA literal calls."""
from __future__ import annotations

import ast
import copy
import json
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from tools import generate_hia_shared_build_report as author


ROOT = Path(__file__).resolve().parents[1]
HELPERS = ('append_words_8', 'append_words_4', 'append_words_2', 'append_word_tail')


def function_names(compact):
    return {node.name: f'f{index}' for index, node in enumerate(
        ast.parse(author.source_program(compact_literals=compact)).body)}


def machine(program):
    return _Machine(program, 10_000_000, 32 << 20, None, 128)


def outcome(operation, owner):
    try:
        result = ('returned', operation())
    except HIAProgramTrap as exc:
        result = ('trap', exc.code)
    return result, bytes(owner.data)


class SharedReportLiteralCallsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = assemble_program(render_assembly(author.document(compact_literals=False)))
        cls.current = assemble_program(render_assembly(author.document()))
        cls.old_names, cls.new_names = function_names(False), function_names(True)

    def test_expansion_restores_every_complete_original_function(self):
        class Expand(ast.NodeTransformer):
            def visit_Assign(self, node):
                call = node.value
                if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
                    return node
                name = call.func.id
                if name not in HELPERS:
                    return node
                words = call.args[2:]
                sizes = [ast.Constant(8)] * len(words)
                if name == 'append_word_tail':
                    words, sizes = words[:2], [ast.Constant(8), words[2]]
                else:
                    self_outer.assertEqual(len(words), int(name.rsplit('_', 1)[1]))
                return [ast.Assign(copy.deepcopy(node.targets), ast.Call(
                    ast.Name('append_word', ast.Load()),
                    copy.deepcopy(call.args[:2] + [word, size]), []))
                    for word, size in zip(words, sizes, strict=True)]

        self_outer = self
        current = ast.parse(author.source_program())
        original = ast.parse(author.source_program(compact_literals=False))
        helpers = [node.name for node in current.body if node.name in HELPERS]
        self.assertEqual(helpers, list(HELPERS))
        current.body = [node for node in current.body if node.name not in HELPERS]
        expanded = Expand().visit(current)
        self.assertEqual(ast.dump(expanded, include_attributes=False),
                         ast.dump(original, include_attributes=False))
        for name, identifier in self.old_names.items():
            self.assertEqual(self.new_names[name], identifier)

    def compare_helper(self, name, words, sizes, offset, capacity):
        initial = bytes((i * 37 + 165) & 255 for i in range(capacity))
        before, after = _Owner(1, bytearray(initial)), _Owner(2, bytearray(initial))
        old, new = machine(self.original), machine(self.current)

        def original():
            at = offset
            for word, size in zip(words, sizes, strict=True):
                at = old.invoke(old.functions[self.old_names['append_word']],
                                [_View(before, True), at, word, size])[0]
            return at

        def current():
            arguments = [_View(after, True), offset, *words]
            if name == 'append_word_tail':
                arguments.append(sizes[-1])
            return new.invoke(new.functions[self.new_names[name]], arguments)[0]

        self.assertEqual(outcome(current, after), outcome(original, before))

    def test_every_group_preserves_each_partial_write_and_bounds_trap(self):
        for count in (2, 4, 8):
            words = [int.from_bytes(bytes((i * 59 + j * 17) & 255 for j in range(8)), 'little')
                     for i in range(count)]
            for offset in (0, 3):
                for capacity in range(offset + count * 8 + 2):
                    with self.subTest(count=count, offset=offset, capacity=capacity):
                        self.compare_helper(f'append_words_{count}', words, [8] * count, offset, capacity)
        for tail in range(1, 8):
            for capacity in range(3 + 8 + tail + 2):
                with self.subTest(tail=tail, capacity=capacity):
                    self.compare_helper('append_word_tail',
                        [0xfedcba9876543210, 0x123456789abcdef0], [8, tail], 3, capacity)

    def test_public_reports_keep_complete_buffers_and_refusals(self):
        def observe(program, payload, capacity, workspace):
            owners = [_Owner(i + 1, bytearray(raw)) for i, raw in enumerate(
                (payload, b'\xa5' * capacity, b'\x91' * workspace))]
            vm = machine(program)
            try:
                status = ('returned', vm.invoke(vm.functions['f0'],
                    [_View(owner, i != 0) for i, owner in enumerate(owners)])[0])
            except HIAProgramTrap as exc:
                status = ('trap', exc.code)
            return status, *(bytes(owner.data) for owner in owners)

        original = (json.dumps({'artifact_bytes': 64, 'artifact_sha256': '0' * 64,
            'binary_inventory': {}, 'exports': ['sample'], 'kind': 'object', 'toolchain': None},
            indent=2, sort_keys=True) + '\n').encode()
        wire = struct.pack('<8s2Q32s32s', author.MAGIC, 4096, 2047,
                           bytes(range(32)), bytes(reversed(range(32)))) + original
        cases = [(wire, n, 96) for n in (0, 128, 4096, 8192)]
        cases += [(struct.pack('<8s2Q', author.INPUT_ERROR_MAGIC, observation, mode), n, 0)
                  for observation, mode in ((1, 0), (2, 0o040000), (2, 0o100000), (3, 0), (0, 0))
                  for n in (0, 255, 256, 512)]
        cases += [(b'HIAFD001' + token, 0, 0) for token in
                  (b'00000003', b'7fffffff', b'00000002', b'FFFFFFFF', b'123')]
        cases += [(payload, 256, 96) for payload in
                  (b'', b'bad', b'HIASBR03' + bytes(160), b'HIASIMR1' + bytes(456))]
        for index, (payload, capacity, workspace) in enumerate(cases):
            with self.subTest(case=index):
                self.assertEqual(observe(self.current, payload, capacity, workspace),
                                 observe(self.original, payload, capacity, workspace))
        valid = observe(self.current, wire, 8192, 96)
        self.assertEqual(valid[0][0], 'returned')
        self.assertGreater(valid[0][1], 0)
        self.assertLess(valid[0][1], 8192)
        self.assertEqual(json.loads(valid[2][:valid[0][1]])['kind'], 'shared')

    def test_checked_source_stays_inside_original_compiler_and_linker_bounds(self):
        from tools.generate_hia_elf_linker import WIRE_LIMIT, OUTPUT_LIMIT
        from tools.generate_hia_native_filter import WIRE_BYTES, OUTPUT_BYTES
        raw = render_assembly(author.document()).encode()
        self.assertEqual((ROOT / author.SOURCE_PATH).read_bytes(), raw)
        self.assertLess(len(raw), 1 << 20)
        self.assertLessEqual(len(self.current.as_dict()['functions']), 128)
        self.assertLessEqual(max(len(f['params']) for f in self.current.as_dict()['functions']), 16)
        self.assertEqual((WIRE_LIMIT, OUTPUT_LIMIT, WIRE_BYTES, OUTPUT_BYTES), (8 << 20,) * 4)


if __name__ == '__main__':
    unittest.main()
