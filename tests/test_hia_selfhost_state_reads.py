"""Original byte/trap behavior and complete-parent controls for state reads."""
from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from tools import hia_selfhost_line_scan as retained
from tools import hia_selfhost_state_reads as candidate

ROOT = Path(__file__).resolve().parents[1]


class TrackedBytes(bytearray):
    def __init__(self, value):
        super().__init__(value)
        self.reads = []

    def __getitem__(self, index):
        self.reads.append(index)
        return super().__getitem__(index)


def checked_helper(body):
    source = 'def compile(w:mutbuf, at:u64) -> u64:\n' + ''.join(
        '    ' + line + '\n' for line in body.splitlines())
    return assemble_program(render_assembly(retained.lower(source)[0]))


def observe(checked, data, at):
    machine = _Machine(checked, 10000, 1 << 20, None, 16)
    tracked = TrackedBytes(data)
    owner = _Owner(-1, tracked)
    try:
        value = machine.invoke(checked.as_dict()['functions'][0], [_View(owner, True), at])
        result = ('value', value)
    except HIAProgramTrap as trap:
        result = ('trap', trap.code, str(trap))
    if bytes(owner.data) != data:
        raise AssertionError('state reader changed borrowed bytes')
    return result, tracked.reads


class StateReadSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = candidate.parent_program()
        cls.changed = candidate.state_read_program(cls.parent)
        cls.doc, cls.names = candidate.document()

    def test_complete_original_inverse_and_checked_in_candidate(self):
        restored = candidate.inverse(self.changed)
        self.assertEqual(candidate.key(ast.parse(restored)), candidate.key(ast.parse(self.parent)))
        raw = render_assembly(retained.lower(restored)[0]).encode()
        self.assertEqual(raw, (ROOT / 'examples/hia_bootstrap/selfhost.hepta').read_bytes())
        self.assertEqual(len(raw), retained.PARENT_HIA_BYTES)
        self.assertEqual(sha256(raw).hexdigest(), retained.PARENT_HIA_SHA256)
        changed = render_assembly(self.doc).encode()
        self.assertEqual(changed, (ROOT / 'examples/hia_bootstrap/selfhost_state_reads.hepta').read_bytes())
        assemble_program(changed)

    def test_only_one_function_changes_and_every_original_bound_remains(self):
        before, names = retained.lower(self.parent)
        self.assertEqual(names, self.names)
        self.assertEqual([a['name'] for a, b in zip(before['functions'], self.doc['functions'], strict=True) if a != b],
                         [self.names['state_get32']])
        self.assertEqual(len(self.doc['functions']), 127)
        observed = candidate.metrics(self.doc)
        for name, maximum in (('functions', 128), ('blocks', 1536), ('ops', 8192),
                              ('max_block_params', 16), ('max_function_values', 2048)):
            self.assertLessEqual(observed[name], maximum, name)

    def test_all_outside_edits_and_unsafe_guards_fail_closed(self):
        for changed in (self.parent + '\n', self.parent.replace('return 0', 'return 1', 1)):
            with self.assertRaises(ValueError):
                candidate.state_read_program(changed)
        for old, new in (
                ('at <= n', 'at < n'), ('n - at >= 8', 'n - at >= 7'),
                ('word_load(w, at)', 'word_load(w, at + 1)'),
                ('4294967295', '4294967294'), ('while i < 4:', 'while i < 5:'),
                ('i * 8', 'i * 16'), ('byte(w, at + i)', 'word_load(w, at + i)'),
                ('return 0', 'return 1')):
            with self.subTest(old=old):
                self.assertIn(old, self.changed)
                with self.assertRaises(ValueError):
                    candidate.inverse(self.changed.replace(old, new, 1))
        changed = ast.parse(self.changed)
        changed.body[0], changed.body[1] = changed.body[1], changed.body[0]
        with self.assertRaises(ValueError):
            candidate.inverse(ast.unparse(changed))

    def test_word_mask_and_fixed_fallback_cover_complete_scalar_domain(self):
        proof = candidate.finite_read_identity()
        self.assertEqual(proof['covered_words'], str(1 << 64))
        self.assertEqual(proof['independent_byte_contributions'], 2048)
        self.assertEqual(proof['fallback_positions'], [0, 1, 2, 3])
        self.assertEqual(proof['fallback_shifts'], [0, 8, 16, 24])
        changed = candidate._target(ast.parse(self.changed))
        self.assertEqual([candidate.key(n) for n in changed.body],
                         [candidate.key(n) for n in ast.parse(candidate.STATE_READ_BODY).body])
        target = next(f for f in self.doc['functions'] if f['name'] == self.names['state_get32'])
        operations = [op['op'] for block in target['blocks'] for op in block['ops']]
        self.assertIn('buffer.load.u64.le', operations)
        self.assertIn('buffer.load', operations)
        self.assertNotIn('buffer.store', operations)


class StateReadVMTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.programs = [checked_helper(body) for body in
                        (candidate.ORIGINAL_BODY, candidate.STATE_READ_BODY)]

    def check_case(self, data, at):
        original, changed = [observe(program, data, at) for program in self.programs]
        self.assertEqual(changed[0], original[0], (data.hex(), at))
        if at <= len(data) and len(data) - at >= 4:
            self.assertEqual(original[0], ('value', [int.from_bytes(data[at:at + 4], 'little')]))
        else:
            self.assertEqual(original[0][0:2], ('trap', 'bounds'))
        if not (at <= len(data) and len(data) - at >= 8):
            self.assertEqual(changed[1], original[1], (data.hex(), at, 'exact fallback read order'))

    def test_all_byte_values_in_all_word_positions_and_nonzero_high_bytes(self):
        for background in (0, 255):
            for value in range(256):
                for position in range(8):
                    data = bytearray([background] * 19)
                    data[3 + position] = value
                    self.check_case(bytes(data), 3)

    def test_every_short_buffer_alignment_boundary_and_overflow_offset(self):
        for length in range(25):
            data = bytes((i * 73 + 165) & 255 for i in range(length))
            for at in list(range(length + 3)) + [(1 << 64) - d for d in range(1, 9)]:
                self.check_case(data, at)

    def test_large_offsets_high_words_and_all_existing_private_header_fields(self):
        data = bytes(range(256)) * 4
        for at in (0, 8, 24, 40, 56, 80, 88, 96, 104, 112, 120, 136, 224, 240, 248,
                   249, 255, 256, 1016, 1017, 1020, 1021, 1024, 1025):
            self.check_case(data, at)


if __name__ == '__main__':
    unittest.main()
