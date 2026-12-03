"""Exact-parent and independent VM controls for bounded compiler line scans."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import hia_selfhost_line_scan as candidate

ROOT = Path(__file__).resolve().parents[1]


def scanner_source(word_scan):
    body = (candidate.WORD_PREFIX if word_scan else '') + candidate.BYTE_LOOP + 'return scan\n'
    program = ast.parse('def compile(s:readbuf, scan:u64) -> u64:\n' + ''.join('    ' + line + '\n' for line in body.splitlines()))
    if word_scan:
        candidate.bind_scan_scalars(program.body[0])
    return ast.unparse(ast.fix_missing_locations(program)) + '\n'


def scan(checked, source, start):
    machine = _Machine(checked, 100000, 1 << 20, None, 16)
    owner = _Owner(-1, bytearray(source))
    result = machine.invoke(checked.as_dict()['functions'][0], [_View(owner, False), start])
    if bytes(owner.data) != source:
        raise AssertionError('read-only scanner changed the source')
    return result


class LineScanSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = candidate.parent_program()
        cls.program = candidate.line_scan_program(cls.parent)
        cls.doc, cls.names = candidate.document()

    def test_complete_original_inverse_and_checked_in_candidate(self):
        self.assertEqual(candidate.ast_key(ast.parse(candidate.inverse(self.program))),
                         candidate.ast_key(ast.parse(self.parent)))
        restored, _ = candidate.lower(candidate.inverse(self.program))
        original = (ROOT / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()
        self.assertEqual(render_assembly(restored).encode(), original)
        actual = (ROOT / 'examples/hia_bootstrap/selfhost_line_scan.hepta').read_bytes()
        self.assertEqual(render_assembly(self.doc).encode(), actual)
        self.assertEqual(len(actual), 477285)
        self.assertEqual(sha256(actual).hexdigest(),
                         'f1f4895f38133565e47fafee076e2ed48aba127596795867cb743c00c8c0c951')
        assemble_program(actual)

    def test_only_registered_function_changes_and_original_limits_hold(self):
        before, names = candidate.lower(self.parent)
        self.assertEqual(self.names, names)
        self.assertEqual(len(self.doc['functions']), 127)
        self.assertEqual([a['name'] for a, b in zip(before['functions'], self.doc['functions'], strict=True) if a != b],
                         [self.names['discover_blocks']])
        self.assertLessEqual(max(len(b['params']) for f in self.doc['functions'] for b in f['blocks']), 16)
        self.assertLessEqual(sum(len(f['blocks']) for f in self.doc['functions']), 1536)
        self.assertLessEqual(sum(len(b['ops']) for f in self.doc['functions'] for b in f['blocks']), 8192)
        self.assertLessEqual(max(sum(len(b['params']) + sum(len(o['out']) for o in b['ops'])
                                    for b in f['blocks']) for f in self.doc['functions']), 2048)

    def test_parent_bytes_and_all_candidate_ast_edits_fail_closed(self):
        for changed in (self.parent + '\n', self.parent.replace('return 0', 'return 1', 1)):
            with self.assertRaises(ValueError):
                candidate.line_scan_program(changed)
        mutations = (
            ('scan <= word_end', 'scan < word_end'),
            ('word_end - scan >= scan_eight', 'word_end - scan >= scan_one'),
            ('word_load(s, scan)', 'word_load(s, scan + 1)'),
            ('723401728380766730', '723401728380766731'),
            ('scanned_word - 72340172838076673', 'scanned_word - 72340172838076674'),
            ('18446744073709551615', '18446744073709551614'),
            ('9259542123273814144', '9259542123273814145'),
            ('scan = scan + scan_eight', 'scan = scan + scan_one'),
            ('word_end = scan', 'word_end = source_end'),
            ('byte(s, scan) != 10', 'byte(s, scan) != 11'),
            ('scan_eight = 8', 'scan_eight = 7'),
            ('source_end = length(s)', 'source_end = length(s) - scan_one'),
            ('return 0', 'return 1'),
        )
        for before, after in mutations:
            with self.subTest(before=before):
                self.assertIn(before, self.program)
                with self.assertRaises(ValueError):
                    candidate.inverse(self.program.replace(before, after, 1))
        nodes = ast.parse(self.program)
        nodes.body[1], nodes.body[2] = nodes.body[2], nodes.body[1]
        with self.assertRaises(ValueError):
            candidate.inverse(ast.unparse(nodes))

    def test_all_u64_words_have_exact_boolean_zero_detection(self):
        proof = candidate.zero_byte_proof()
        self.assertEqual(proof['covered_words'], str(1 << 64))
        self.assertEqual(proof['transitions'], 5376)
        self.assertTrue(proof['boolean_predicate_equivalent'])
        self.assertFalse(proof['exact_zero_positions_claimed'])
        for level in proof['levels']:
            self.assertTrue(all(zero == detected for _, zero, detected in level['reachable_states']))
        # Bind the proof constants and wrapping operation to the actual prefix.
        loop = ast.parse(candidate.WORD_PREFIX).body[-1]
        self.assertEqual(ast.unparse(loop.body[0].value),
                         f'word_load(s, scan) ^ {candidate.REPEATED_NEWLINE}')
        expected = ast.parse(f'(scanned_word - {candidate.REPEATED_ONE}) & '
            f'(scanned_word ^ {candidate.MASK}) & {candidate.HIGH_BITS} == 0', mode='eval').body
        self.assertEqual(candidate.ast_key(loop.body[1].test), candidate.ast_key(expected))
        target = next(f for f in self.doc['functions'] if f['name'] == self.names['discover_blocks'])
        operations = [o['op'] for b in target['blocks'] for o in b['ops']]
        self.assertIn('buffer.load.u64.le', operations)
        self.assertIn('int.sub.wrap', operations)


class LineScanVMTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.programs = [assemble_program(render_assembly(candidate.lower(scanner_source(word))[0]))
                        for word in (False, True)]

    def check_case(self, data, start):
        found = data.find(b'\n', start) if start <= len(data) else -1
        expected = start if start >= len(data) else len(data) if found < 0 else found
        before, after = [scan(program, data, start) for program in self.programs]
        self.assertEqual(before, [expected], (data.hex(), start, 'original'))
        self.assertEqual(after, before, (data.hex(), start, 'candidate'))

    def test_every_byte_value_at_every_word_position(self):
        for value in range(256):
            for position in range(8):
                data = bytearray(b'\xff' * 16 + b'tail\nrest')
                data[position] = value
                self.check_case(bytes(data), 0)

    def test_every_short_tail_and_newline_position_and_unaligned_start(self):
        for length in range(25):
            for position in range(length + 1):
                data = bytearray(b'\x00' * length)
                if position < length:
                    data[position] = 10
                for start in (0, min(1, length), min(7, length), length, length + 1):
                    self.check_case(bytes(data), start)

    def test_borrow_chains_high_bits_and_out_of_range_indices(self):
        patterns = (
            b'\x0a\x0b\x0b\x0b\x0b\x0b\x0b\x0b',
            b'\x8a\x8b\x0b\x0b\x0b\x0b\x0b\x0b',
            b'\x0b' * 64, b'\x80' * 64, b'\xff' * 64,
            b'\n' * 64, bytes(range(256)),
        )
        for data in patterns:
            for start in (0, 1, 7, 8, len(data) - 1, len(data), len(data) + 1,
                          (1 << 64) - 8, (1 << 64) - 1):
                self.check_case(data, start)


if __name__ == '__main__':
    unittest.main()
