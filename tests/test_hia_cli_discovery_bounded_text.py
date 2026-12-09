"""Complete private text lowering and ordinary Core VM buffer equivalence."""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import generate_hia_cli_discovery_json as generator
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View

ROOT = Path(__file__).resolve().parents[1]
PREDECESSOR = {'bytes': 341585,
               'sha256': 'd64dfb824539fe939f9ae56c08f908ea5dbdc11c50a5621bb6e1e79e0f002aed'}


def encoded(nodes):
    return ast.dump(ast.Module(body=nodes, type_ignores=[]), include_attributes=False)


def document(nodes, table_calls):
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


class CurrentDiscoveryBoundedTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.physical = {name: (ROOT / name).read_bytes() for name in (
            'tools/generate_hia_cli_discovery_json.py',
            'tools/generate_hia_selfhost.py', 'tools/generate_hia_sha256.py',
            'examples/hia_bootstrap/cli_discovery_json.hepta',
            'tests/test_hia_cli_discovery_bounded_text.py')}
        cls.source, _ = generator.source_program()
        prior, cls.table_calls, _bounded = generator.current_bounded_lowering(cls.source)
        cls.prior, _hash = generator.current_hash_input_lowering(prior)
        cls.selected, cls.proof = generator.current_text_lowering(cls.prior)
        old_raw = render_assembly(document(cls.prior, cls.table_calls)).encode()
        if {'bytes': len(old_raw), 'sha256': sha256(old_raw).hexdigest()} != PREDECESSOR:
            raise ValueError('complete bounded-text HIA predecessor changed')
        current = render_assembly(document(cls.selected, cls.table_calls)).encode()
        if current != cls.physical['examples/hia_bootstrap/cli_discovery_json.hepta']:
            raise ValueError('complete bounded-text current HIA differs')
        if generator.generation()[0] != current:
            raise ValueError('complete current author output differs')
        cls.programs = tuple(map(assemble_program, (old_raw, current)))
        cls.functions = {node.name: 'f' + str(index) for index, node in enumerate(cls.prior)}
        cls.table, _, _ = generator.structured_table()
        cls.table_raw = cls.table.encode()
        cls.domain = generator.current_text_table_domain(cls.table)

    @classmethod
    def tearDownClass(cls):
        for name, raw in cls.physical.items():
            if (ROOT / name).read_bytes() != raw:
                raise ValueError('bounded text control source changed: ' + name)

    def test_complete_program_and_whole_hia_inverse(self):
        restored, proof = generator.current_text_lowering(self.selected, inverse=True)
        self.assertEqual(encoded(restored), encoded(self.prior))
        self.assertEqual(proof, self.proof)
        replay, replay_proof = generator.current_text_lowering(restored)
        self.assertEqual(encoded(replay), encoded(self.selected))
        self.assertEqual(proof, replay_proof)
        self.assertEqual(self.proof['changed_functions'], ['quoted', 'indent'])
        changed = [a.name for a, b in zip(self.prior, self.selected, strict=True)
                   if ast.dump(a, include_attributes=False) != ast.dump(b, include_attributes=False)]
        self.assertEqual(changed, ['quoted', 'indent'])
        self.assertTrue(self.proof['all_other_functions_unchanged'])
        self.assertEqual(self.proof['final_json_documents_stored'], 0)
        self.assertEqual(self.proof['catalog_digests_stored'], 0)

    def test_complete_table_payloads_sort_writes_and_original_depth_bound(self):
        self.assertEqual(self.domain['string_count'], 317)
        self.assertEqual(self.domain['maximum_string_bytes'], 144)
        self.assertEqual(self.domain['maximum_table_depth'], 5)
        self.assertEqual(self.domain['original_renderer_depth_limit'], 32)
        self.assertEqual(self.domain['maximum_indent_bytes'], 64)
        self.assertEqual(self.domain['hex_string_range'], [1184, 1248])
        self.assertEqual(self.domain['json_range'], [65536, 131072])
        for identifier, at, size in self.domain['string_ranges']:
            kind, _flags, raw = self.table.nodes[identifier - 1]
            self.assertEqual(kind, 3)
            self.assertEqual(self.table_raw[at - 4096:at - 4096 + size], raw)
            self.assertTrue(all(32 <= byte < 128 and byte not in (34, 92) for byte in raw))
            self.assertLessEqual(at + size, self.domain['table_end'])
            for first, end in self.domain['sortable_write_ranges']:
                self.assertFalse(at < end and first < at + size)
        self.assertEqual(len(self.proof['complete_text_callers']['quoted']), 2)
        self.assertEqual(len(self.proof['complete_text_callers']['indent']), 3)

    def test_changed_table_or_escaping_byte_cannot_select_copy(self):
        for byte in (0, 10, 31, 34, 92, 128, 255):
            table = copy.deepcopy(self.table)
            index = next(i for i, row in enumerate(table.nodes) if row[0] == 3 and row[2])
            kind, flags, raw = table.nodes[index]
            table.nodes[index] = (kind, flags, bytes([byte]) + raw[1:])
            with self.subTest(byte=byte), self.assertRaises(ValueError):
                generator.current_text_table_domain(table)
        table = copy.deepcopy(self.table)
        index = next(i for i, row in enumerate(table.nodes) if row[0] == 4 and row[2])
        kind, flags, children = table.nodes[index]
        table.nodes[index] = (kind, flags, ((index + 1, children[0][1]), *children[1:]))
        with self.assertRaises(ValueError):
            generator.current_text_table_domain(table)

    def test_complete_source_mutations_and_bad_directions_refuse(self):
        for name in ('discovery', 'quoted', 'indent', 'render', 'hex_digit', 'hash_json'):
            nodes = copy.deepcopy(self.prior)
            next(node for node in nodes if node.name == name).body.append(ast.Pass())
            with self.subTest(function=name), self.assertRaises(ValueError):
                generator.current_text_lowering(nodes)
        for direction in (0, 1, None, 'inverse'):
            with self.subTest(direction=direction), self.assertRaises(ValueError):
                generator.current_text_lowering(self.prior, inverse=direction)
        for name in ('quoted', 'indent'):
            nodes = copy.deepcopy(self.selected)
            function = next(node for node in nodes if node.name == name)
            literal = next(n for n in ast.walk(function)
                           if isinstance(n, ast.Constant) and n.value == 65536)
            literal.value = 65535
            with self.subTest(selected=name), self.assertRaises(ValueError):
                generator.current_text_lowering(nodes, inverse=True)

    def test_generic_and_historical_authoring_keep_original_byte_helpers(self):
        original = ast.parse(self.source)
        original.body[0].body[-1].value = ast.Constant(0)
        generic = ast.unparse(ast.fix_missing_locations(original))
        with patch.object(generator, 'current_text_lowering',
                          side_effect=AssertionError('unproved text lowering selected')):
            generator.document(generic, word_memory=True)
            old, _ = generator.source_program(capabilities={}, schema_version=8)
            generator.document(old, word_memory=False)

    def compare(self, function, arguments, before):
        observations = []
        for program in self.programs:
            owner = _Owner(0, bytearray(before))
            machine = _Machine(program, 10000000, 8 << 20, None, 128)
            result = machine.invoke(machine.functions[self.functions[function]],
                                    [_View(owner, True), *arguments])
            observations.append((result, bytes(owner.data), machine.resources()))
        self.assertEqual(observations[0], observations[1])
        self.assertEqual(observations[1][0], [0])

    def work(self, cursor, fill):
        work = bytearray(bytes([fill]) * generator.WORK_BYTES)
        work[generator.TABLE_BASE:generator.TABLE_BASE + len(self.table_raw)] = self.table_raw
        # Preserve the nonzero high counter bytes: original get32 masks them;
        # both original and selected put32 must publish all eight final bytes.
        work[generator.COUNT_AT:generator.COUNT_AT + 4] = cursor.to_bytes(4, 'little')
        return work

    def test_real_core_vm_all_317_strings_full_tail_zero_and_crossing_outputs(self):
        observations = 0
        for identifier, at, size in self.domain['string_ranges']:
            for cursor in (0, 65535, 65536, max(0, 65536 - size // 2)):
                for fill in (0x5a, 0xc3):
                    with self.subTest(node=identifier, cursor=cursor, fill=fill):
                        self.compare('quoted', [at, size], self.work(cursor, fill))
                        observations += 1
        self.assertEqual(observations, 317 * 4 * 2)

    def test_real_core_vm_complete_hex_nibble_domain_and_counter_high_limit(self):
        for nibble in range(16):
            byte = nibble + 48 if nibble < 10 else nibble + 87
            for cursor in (0, 65503, 65535, 65536, (1 << 32) - 1):
                for fill in (0x5a, 0xc3):
                    work = self.work(cursor, fill)
                    work[generator.HEX_HASH:generator.HEX_HASH + 64] = bytes([byte]) * 64
                    with self.subTest(nibble=nibble, cursor=cursor, fill=fill):
                        self.compare('quoted', [generator.HEX_HASH, 64], work)

    def test_real_core_vm_all_original_indent_depths_and_pretty_selection(self):
        for depth in range(33):
            for cursor in (0, 65500, 65535, 65536, (1 << 32) - 1):
                for pretty in (0, 1, 2):
                    for fill in (0x5a, 0xc3):
                        with self.subTest(depth=depth, cursor=cursor, pretty=pretty, fill=fill):
                            self.compare('indent', [depth, pretty], self.work(cursor, fill))

    def test_every_private_size_at_all_piecewise_clipping_boundaries(self):
        for size in range(145):
            boundaries = (0, max(0, 65535 - size), 65536 - size,
                          65537 - size, 65535, 65536, 65537, 1 << 32)
            for cursor in boundaries:
                original = [65536 + cursor + index for index in range(size)
                            if cursor + index < 65536]
                copied = min(size, 65536 - cursor) if cursor < 65536 else 0
                current = list(range(65536 + cursor, 65536 + cursor + copied))
                self.assertEqual(original, current)
                if copied:
                    self.assertLessEqual(current[-1] + 1, 131072)
                self.assertLess(cursor + size + 1, 1 << 64)
        selected = document(self.selected, self.table_calls)
        operations = [operation['op'] for function in selected['functions']
                      for block in function['blocks'] for operation in block['ops']]
        self.assertEqual(operations.count('buffer.move_within'), 1)
        self.assertGreaterEqual(operations.count('buffer.fill_range'), 2)


if __name__ == '__main__':
    unittest.main()
