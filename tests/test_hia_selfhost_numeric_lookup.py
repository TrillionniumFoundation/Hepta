"""Exact name lookup and bounded authoring compression, independently interpreted."""
from copy import deepcopy
from pathlib import Path
import ast
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import HIAProgramRejected, execute_program, verify_program
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from tools.generate_hia_selfhost import (Builder, document,
    fold_single_use_authoring_casts, source_program)
from tools.hia_selfhost_names import name_hash

ROOT = Path(__file__).resolve().parents[1]
WIDTHS = {'u8': 8, 'u16': 16, 'u32': 32, 'u64': 64, 'usize': 64,
          'i8': 8, 'i16': 16, 'i32': 32, 'i64': 64, 'isize': 64}


def literal_cast(target, value, *, mode='wrap', source='u64'):
    return {'schema': 'hepta.hia.program.v9', 'module': 'authoring_cast',
        'functions': [{'name': 'entry', 'params': [], 'returns': [target],
            'effects': ['trap'], 'entry': 'start', 'blocks': [{'id': 'start',
                'params': [], 'ops': [
                    {'op': 'const', 'args': [], 'out': [{'name': 'literal', 'type': source}],
                     'attrs': {'value': value}},
                    {'op': 'int.cast', 'args': ['literal'], 'out': [{'name': 'result', 'type': target}],
                     'attrs': {'mode': mode}}],
                'term': {'op': 'ret', 'values': ['result']}}]}]}


def interpreter(program, source, workspace, extra=()):
    machine = _Machine(program, 1_000_000, 2 << 20, None, 256)
    roots = [_Owner(-1, bytearray(source)), _Owner(-2, bytearray(workspace))]
    entry = program.as_dict()['functions'][0]
    values = machine.invoke(entry, [_View(roots[0], False), _View(roots[1], True), *extra])
    return values, bytes(roots[0].data), bytes(roots[1].data)


def lookup_program(*, reference):
    """Compile the actual authoring branch and its actual helper closure.

    The harness only removes the preceding scanner and following token advance.
    Inputs below supply the validated current identifier and exact symbol table.
    """
    nodes = {n.name: n for n in ast.parse(source_program()).body}
    if reference:
        function = nodes['read_function_name']
        declaration = next(n for n in function.body if isinstance(n, ast.If)
                           and ast.unparse(n.test) == 'definition == 1')
        selected = declaration.orelse[0]
        entry = ast.parse('def probe(s:readbuf,w:mutbuf) -> u64:\n    return 0\n').body[0]
        entry.body = deepcopy(selected.body) + [ast.Return(value=ast.Name(id='f', ctx=ast.Load()))]
        ast.fix_missing_locations(entry)
    else:
        entry = deepcopy(nodes['lookup_identifier'])
    needed = {entry.name: entry}
    pending = [entry]
    while pending:
        node = pending.pop()
        for call in ast.walk(node):
            if (isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                    and call.func.id in nodes and call.func.id not in needed):
                needed[call.func.id] = nodes[call.func.id]
                pending.append(nodes[call.func.id])
    ordered = list(needed.values())
    names = {n.name: 'f' + str(i) for i, n in enumerate(ordered)}
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in ordered}
    functions = []
    for node in ordered:
        builder = Builder(node, names, signatures)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(p) for p in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return verify_program({'schema': 'hepta.hia.program.v9', 'module': 'lookup_probe',
                           'functions': functions})


def table(names, query, *, forged_hashes=()):
    source = bytearray(query.encode('ascii') + b'\n')
    workspace = bytearray(45056)
    def put(at, value):
        workspace[at:at + 8] = value.to_bytes(8, 'little')
    put(456, 0)
    put(464, len(query))
    put(472, name_hash(query))
    put(1024, len(names))
    for index, name in enumerate(names):
        raw = name.encode('ascii')
        base = 4096 + index * 320 + 240
        put(base, len(source))
        put(base + 8, len(raw))
        put(base + 16, name_hash(query) if index in forged_hashes else name_hash(name))
        source.extend(raw + b'\n')
    return bytes(source), bytes(workspace)


class AuthoringLiteralCastTests(unittest.TestCase):
    def test_all_integer_targets_match_independent_typed_vm(self):
        values = [0, 1, 127, 128, 255, 256, 32767, 32768, 65535, 65536,
                  (1 << 31) - 1, 1 << 31, (1 << 32) - 1, 1 << 32,
                  (1 << 63) - 1, 1 << 63, (1 << 64) - 1]
        for target in WIDTHS:
            for value in values:
                with self.subTest(target=target, value=value):
                    original = literal_cast(target, value)
                    captured = deepcopy(original)
                    folded = fold_single_use_authoring_casts(original)
                    before = execute_program(verify_program(original), 'entry', [])
                    after = execute_program(verify_program(folded), 'entry', [])
                    self.assertEqual(before['status'], 'returned')
                    self.assertEqual(after['status'], before['status'])
                    self.assertEqual(after['values'], before['values'])
                    self.assertEqual(original, captured)
                    self.assertEqual(len(folded['functions'][0]['blocks'][0]['ops']), 1)

    def test_checked_shared_nonadjacent_and_non_u64_inputs_are_retained(self):
        checked = literal_cast('u8', 256, mode='checked')
        shared = literal_cast('u8', 255)
        shared['functions'][0]['returns'] = ['u64', 'u8']
        shared['functions'][0]['blocks'][0]['term']['values'] = ['literal', 'result']
        nonadjacent = literal_cast('u8', 255)
        nonadjacent['functions'][0]['blocks'][0]['ops'].insert(1,
            {'op': 'const', 'args': [], 'out': [{'name': 'other', 'type': 'u64'}],
             'attrs': {'value': 7}})
        narrower = literal_cast('u8', 255, source='u16')
        for original in (checked, shared, nonadjacent, narrower):
            self.assertEqual(fold_single_use_authoring_casts(original), original)
        with self.assertRaises(HIAProgramTrap) as trap:
            execute_program(verify_program(checked), 'entry', [])
        self.assertEqual(trap.exception.code, 'overflow')

    def test_invalid_literal_or_extra_cast_attributes_do_not_acquire_admission(self):
        for original in (literal_cast('u8', -1), literal_cast('u8', 1 << 64)):
            with self.assertRaises(HIAProgramRejected):
                fold_single_use_authoring_casts(original)
        original = literal_cast('u8', 255)
        original['functions'][0]['blocks'][0]['ops'][1]['attrs']['extra'] = True
        with self.assertRaises(HIAProgramRejected):
            fold_single_use_authoring_casts(original)


class NumericFunctionLookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = lookup_program(reference=True)
        cls.generic = lookup_program(reference=False)

    def test_every_canonical_slot_and_reordered_table_matches_independent_linear_lookup(self):
        canonical = ['f' + str(i) for i in range(128)]
        tables = [canonical, list(reversed(canonical)), canonical[47:] + canonical[:47]]
        for names in tables:
            for query in canonical:
                source, workspace = table(names, query)
                actual, actual_source, actual_workspace = interpreter(self.reference, source, workspace)
                self.assertEqual(actual, [names.index(query)])
                self.assertEqual(actual_source, source)
                self.assertEqual(actual_workspace, workspace)

    def test_noncanonical_missing_colliding_and_maximum_spellings_use_exact_fallback(self):
        names = ['f00', 'f01', 'f1', 'f0', 'f000', 'f127', 'f128', 'f999',
                 'f1000', 'f18446744073709551615', 'aaB', 'aba', 'entry', 'x' * 128]
        self.assertEqual(name_hash('aaB'), name_hash('aba'))
        for query in [*names, 'f2', 'f12', 'f00x', 'fA', 'f', 'f0000', 'missing']:
            source, workspace = table(names, query)
            actual, actual_source, actual_workspace = interpreter(self.reference, source, workspace)
            expected = bytearray(workspace)
            if query in names:
                value = names.index(query)
            else:
                value = 0
                expected[40:48] = (23).to_bytes(8, 'little')
            self.assertEqual(actual, [value], query)
            self.assertEqual(actual_source, source)
            self.assertEqual(actual_workspace, expected)

    def test_guess_hash_is_only_a_filter_and_every_name_byte_is_compared(self):
        for names in (['f2', 'entry', 'g2'], ['f2', 'entry', 'f02']):
            source, workspace = table(names, 'f2', forged_hashes=(2,))
            actual, actual_source, actual_workspace = interpreter(self.reference, source, workspace)
            self.assertEqual(actual, [0])
            self.assertEqual(actual_source, source)
            self.assertEqual(actual_workspace, workspace)

    def test_generic_first_match_and_zero_count_do_not_gain_fast_path_reads(self):
        for names, query in ((['f2', 'x', 'f2'], 'f2'), (['aaB', 'aba', 'aaB'], 'aaB')):
            source, workspace = table(names, query)
            actual, _, actual_workspace = interpreter(self.generic, source, workspace,
                                                      (4336, 320, len(names)))
            self.assertEqual(actual, [0])
            self.assertEqual(actual_workspace, workspace)
        self.assertEqual(interpreter(self.generic, b'', b'', (0, 0, 0)), ([0], b'', b''))
        workspace = bytearray(1032)
        actual, actual_source, actual_workspace = interpreter(self.reference, b'', workspace)
        self.assertEqual(actual, [0])
        self.assertEqual(actual_source, b'')
        workspace[40:48] = (23).to_bytes(8, 'little')
        self.assertEqual(actual_workspace, workspace)

    def test_full_generated_compiler_is_reproducible_inside_unchanged_limits(self):
        generated, _ = document()
        raw = render_assembly(generated).encode()
        self.assertEqual(raw, (ROOT / 'examples/hia_bootstrap/selfhost.hepta').read_bytes())
        repeated, _ = document()
        self.assertEqual(render_assembly(repeated).encode(), raw)
        admitted = assemble_program(raw).as_dict()
        self.assertEqual(len(admitted['functions']), 127)
        self.assertLessEqual(sum(len(f['blocks']) for f in admitted['functions']), 1536)
        self.assertLessEqual(sum(len(b['ops']) for f in admitted['functions'] for b in f['blocks']), 8192)
        self.assertTrue(all(len(f['blocks']) <= 256 for f in admitted['functions']))


if __name__ == '__main__':
    unittest.main()
