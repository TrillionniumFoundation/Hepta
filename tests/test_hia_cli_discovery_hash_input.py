"""Finite current SHA input lowering, complete predecessors, and real Core VM bytes."""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
from pathlib import Path
import unittest

from tools import generate_hia_cli_discovery_json as generator
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View

ROOT = Path(__file__).resolve().parents[1]
E9_SOURCE = {'bytes': 340439,
             'sha256': '75a61016a151b6a80fd558c06da182e1d25652220b9d38cb6fe8fcf5c3935dcc'}


def encoded(node):
    return ast.dump(node, include_attributes=False)


def old_current_document(nodes, table_calls):
    """Reconstruct the complete public e9 document through its original builder."""
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = generator.total_scalar_functions(nodes)
    inline = generator.current_linear_helpers(nodes)
    functions = []
    for node in nodes:
        builder = generator.DiscoveryBuilder(node, names, signatures, total,
            inline_functions=inline, table_calls=table_calls, bounded_current=True)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
            'params': [builder.param(value) for value in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return generator.compact_authoring_cfg({
        'schema': 'hepta.hia.program.v9', 'module': 'cli_discovery_json',
        'functions': functions})


def bit_dependencies(expression, value):
    """Interpret this restricted bit network as exact per-output dependencies.

    AND with a literal selects wires; shifts move wires; OR unions wires.
    There is no arithmetic carry or data-dependent operation in this grammar.
    Hence this computes the Boolean function for every u64 value, not samples.
    """
    if isinstance(expression, ast.Name) and expression.id == 'value':
        return value
    if isinstance(expression, ast.BinOp):
        left = bit_dependencies(expression.left, value)
        if isinstance(expression.op, ast.BitOr):
            right = bit_dependencies(expression.right, value)
            return tuple(a | b for a, b in zip(left, right, strict=True))
        if not isinstance(expression.right, ast.Constant) or type(expression.right.value) is not int:
            raise ValueError('bit-network operand is not a literal')
        amount = expression.right.value
        if isinstance(expression.op, ast.BitAnd) and 0 <= amount < 1 << 64:
            return tuple(bits if (amount >> index) & 1 else frozenset()
                         for index, bits in enumerate(left))
        if isinstance(expression.op, ast.LShift) and 0 <= amount < 64:
            return tuple(frozenset() if index < amount else left[index - amount]
                         for index in range(64))
        if isinstance(expression.op, ast.RShift) and 0 <= amount < 64:
            return tuple(left[index + amount] if index + amount < 64 else frozenset()
                         for index in range(64))
    raise ValueError('unproved operation in current input word shuffle')


class CurrentDiscoveryHashInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.physical = {
            name: (ROOT / name).read_bytes()
            for name in ('tools/generate_hia_cli_discovery_json.py',
                         'tools/generate_hia_selfhost.py',
                         'tools/generate_hia_sha256.py',
                         'examples/hia_bootstrap/cli_discovery_json.hepta',
                         'tests/test_hia_cli_discovery_hash_input.py')
        }
        cls.source, _ = generator.source_program()
        cls.original_nodes, cls.table_calls, cls.old_proof = generator.current_bounded_lowering(cls.source)
        cls.nodes, cls.proof = generator.current_hash_input_lowering(cls.original_nodes)
        old = render_assembly(old_current_document(cls.original_nodes, cls.table_calls)).encode()
        if {'bytes': len(old), 'sha256': sha256(old).hexdigest()} != E9_SOURCE:
            raise ValueError('complete public e9 HIA predecessor changed')
        current = render_assembly(generator.document(cls.source, word_memory=True)).encode()
        if current != cls.physical['examples/hia_bootstrap/cli_discovery_json.hepta']:
            raise ValueError('complete current HIA author output changed')
        cls.programs = tuple(map(assemble_program, (old, current)))
        cls.hash_name = 'f' + str(next(i for i, node in enumerate(cls.nodes) if node.name == 'hash_json'))

    @classmethod
    def tearDownClass(cls):
        for name, raw in cls.physical.items():
            if (ROOT / name).read_bytes() != raw:
                raise ValueError('hash input control source changed: ' + name)

    def test_complete_program_inverse_retains_every_other_function(self):
        restored = copy.deepcopy(self.nodes)
        index = next(i for i, node in enumerate(restored) if node.name == 'hash_json')
        restored[index], inverse = generator.current_hash_input_words(restored[index], inverse=True)
        self.assertEqual(inverse, self.proof['hash_input_words'])
        self.assertEqual(encoded(ast.Module(body=restored, type_ignores=[])),
                         encoded(ast.Module(body=self.original_nodes, type_ignores=[])))
        self.assertTrue(self.proof['complete_program_inverse_identical'])
        self.assertTrue(self.proof['all_other_functions_unchanged'])
        self.assertTrue(self.old_proof['complete_ast_inverse_identical'])
        original_hash = self.original_nodes[index]
        again, forward = generator.current_hash_input_words(original_hash)
        self.assertEqual(encoded(again), encoded(self.nodes[index]))
        self.assertEqual(forward, inverse)

    def test_all_64_input_bits_prove_big_endian_and_no_high_word_influence(self):
        arm = ast.parse(generator.CURRENT_HASH_INPUT_NEW).body[0]
        self.assertIsInstance(arm, ast.If)
        self.assertEqual(ast.unparse(arm.test), 'block + i * 4 + 4 <= n')
        self.assertEqual(ast.unparse(arm.body[0]), 'value = word_load(w, 65536 + block + i * 4)')
        wires = tuple(frozenset((index,)) for index in range(64))
        for assignment in arm.body[1:3]:
            self.assertIsInstance(assignment, ast.Assign)
            self.assertEqual(ast.unparse(assignment.targets[0]), 'value')
            wires = bit_dependencies(assignment.value, wires)
        expected = tuple(frozenset(((3 - index // 8) * 8 + index % 8,))
                         if index < 32 else frozenset() for index in range(64))
        self.assertEqual(wires, expected)
        self.assertEqual(set().union(*wires), set(range(32)))
        self.assertEqual(ast.unparse(arm.body[3]), 'j = 4')
        self.assertEqual([encoded(node) for node in arm.orelse],
                         [encoded(node) for node in ast.parse(generator.CURRENT_HASH_INPUT_OLD).body])

    def test_every_message_length_bounds_every_aligned_full_word(self):
        self.assertEqual((generator.JSON_BASE, generator.WORK_BYTES, generator.JSON_BYTES),
                         (65536, 131072, 65536))
        seen = 0
        for length in range(65536):
            padded = (length + 72) & ((1 << 64) - 64)
            self.assertEqual(padded % 64, 0)
            self.assertLessEqual(padded, 65600)
            if length < 4:
                continue
            last = (length // 4 - 1) * 4
            self.assertEqual(last % 4, 0)
            self.assertLessEqual(last + 4, length)
            self.assertLessEqual(last, 65528)
            self.assertLessEqual(65536 + last + 8, 131072)
            seen += 1
        self.assertEqual(seen, 65532)

    def observe_hash(self, length, fill):
        payload = bytes((index * 73 + length * 11 + fill) & 255 for index in range(length))
        before = bytearray(bytes((fill,)) * generator.WORK_BYTES)
        before[generator.JSON_BASE:generator.JSON_BASE + length] = payload
        observations = []
        for program in self.programs:
            owner = _Owner(0, bytearray(before))
            machine = _Machine(program, 10000000, 8 << 20, None, 128)
            result = machine.invoke(machine.functions[self.hash_name], [_View(owner, True), length])
            observations.append((result, bytes(owner.data), machine.resources()))
        self.assertEqual(observations[0], observations[1])
        result, memory, resources = observations[1]
        self.assertEqual(result, [32])
        self.assertEqual(memory[generator.RAW_HASH:generator.RAW_HASH + 32], sha256(payload).digest())
        self.assertEqual(memory[generator.JSON_BASE:], bytes(before[generator.JSON_BASE:]))

    def test_real_core_vm_all_padding_residues_and_two_unread_tail_fills(self):
        for length in range(128):
            for fill in (0x5a, 0xc3):
                with self.subTest(length=length, fill=fill):
                    self.observe_hash(length, fill)

    def test_real_core_vm_last_full_words_and_partial_words_at_workspace_end(self):
        # These are exact input-word components, not another full 64 KiB SHA
        # run: the retained whole SHA reaches its original 10M-step budget.
        # Keep that original budget and execute the original padding function.
        import struct
        import textwrap
        originals = ast.parse(self.source).body
        padded = next(node for node in originals if node.name == 'padded_byte')
        helpers = generator.current_linear_helpers(originals)
        prefix = """def word_probe(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    n = word_load(s, 0)
    index = word_load(s, 8)
    block = index & 18446744073709551552
    i = (index - block) >> 2
    padded = (n + 72) & 18446744073709551552
"""
        suffix = """    word_store(o, 0, value)
    word_store(o, 8, j)
    return 0
"""
        support = '\n' + ast.unparse(padded) + '\n' + '\n'.join(
            ast.unparse(node) for node in helpers.values())
        programs = []
        for body in (generator.CURRENT_HASH_INPUT_OLD, generator.CURRENT_HASH_INPUT_NEW):
            authored = prefix + textwrap.indent(body, '    ') + suffix + support
            document = generator.document(authored, word_memory=True)
            programs.append(assemble_program(render_assembly(document).encode()))
        for length in (65531, 65532, 65535):
            for index in range(65472, 65600, 4):
                for fill in (0x5a, 0xc3):
                    with self.subTest(length=length, index=index, fill=fill):
                        source = struct.pack('<2Q', length, index)
                        work = bytearray(bytes((fill,)) * generator.WORK_BYTES)
                        payload = bytes((i * 73 + length * 11) & 255 for i in range(length))
                        work[generator.JSON_BASE:generator.JSON_BASE + length] = payload
                        before = [source, b'\xa5' * 16, bytes(work)]
                        observations = []
                        for program in programs:
                            owners = [_Owner(i, bytearray(raw)) for i, raw in enumerate(before)]
                            machine = _Machine(program, 10000000, 8 << 20, None, 128)
                            result = machine.invoke(machine.functions['f0'],
                                [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])
                            observations.append((result, [bytes(owner.data) for owner in owners],
                                                 machine.resources()))
                        self.assertEqual(observations[0], observations[1])
                        result, memory, resources = observations[1]
                        self.assertEqual(result, [0])
                        self.assertEqual(memory[0], source)
                        self.assertEqual(memory[2], bytes(work))
                        self.assertEqual(int.from_bytes(memory[1][8:16], 'little'), 4)

    def test_whole_hash_body_mutations_and_direction_changes_refuse(self):
        original = next(node for node in self.original_nodes if node.name == 'hash_json')
        selected = next(node for node in self.nodes if node.name == 'hash_json')
        bad_original = copy.deepcopy(original)
        bad_original.body.append(ast.Pass())
        with self.assertRaises(ValueError):
            generator.current_hash_input_words(bad_original)
        for inverse in (0, 1, None, 'inverse'):
            with self.subTest(direction=inverse), self.assertRaises(ValueError):
                generator.current_hash_input_words(original, inverse=inverse)
        for old, new in ((16711935, 16711934), (65536, 65535), (4, 5)):
            changed = copy.deepcopy(selected)
            candidates = [node for node in ast.walk(changed)
                          if isinstance(node, ast.Constant) and type(node.value) is int
                          and node.value == old]
            self.assertTrue(candidates)
            candidates[0].value = new
            with self.subTest(literal=old), self.assertRaises(ValueError):
                generator.current_hash_input_words(changed, inverse=True)

    def test_changed_entry_or_unrelated_function_cannot_enter_new_lowering(self):
        for index in (0, 1, len(self.original_nodes) - 1):
            changed = copy.deepcopy(self.original_nodes)
            changed[index].body.append(ast.Pass())
            with self.subTest(function=changed[index].name), self.assertRaises(ValueError):
                generator.current_hash_input_lowering(changed)

    def test_generic_document_keeps_old_unselected_hash_body(self):
        tree = ast.parse(self.source)
        tree.body[0].body[-1].value = ast.Constant(0)
        changed = ast.unparse(ast.fix_missing_locations(tree))
        nodes, calls, proof = generator.current_bounded_lowering(changed)
        self.assertIsNone(proof)
        self.assertEqual(calls, frozenset())
        self.assertEqual(encoded(ast.Module(body=nodes, type_ignores=[])),
                         encoded(ast.parse(changed)))
        with self.assertRaises(ValueError):
            generator.current_hash_input_lowering(nodes)


if __name__ == '__main__':
    unittest.main()
