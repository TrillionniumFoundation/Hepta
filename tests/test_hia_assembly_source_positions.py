"""Protocol fixtures for the mechanical native assembly position bridge."""
import struct
import unittest

from hepta.hia_assembly_source_positions import decode_positions

MISSING = (1 << 64) - 1
WIRE = struct.Struct('<16Q')


def record(kind, path, *, span=(0, 1), value=None, fn=None, block=None,
           op=MISSING, item=0, line=1, flags=1):
    fn_index, fn_start, fn_end = fn if fn is not None else (MISSING,) * 3
    block_index, block_start, block_end = block if block is not None else (MISSING,) * 3
    value_start, value_end = value if value is not None else (MISSING,) * 2
    return WIRE.pack(kind, path, fn_index, block_index, op, item, *span,
                     value_start, value_end, line, flags,
                     fn_start, fn_end, block_start, block_end)


def changed(wire, field, value):
    fields = list(WIRE.unpack(wire))
    fields[field] = value
    return WIRE.pack(*fields)


class AssemblySourcePositionsTests(unittest.TestCase):
    def test_complete_closed_path_and_kind_table(self):
        raw = b'fnname blockname "value"'
        f = '/functions/2'
        b = f + '/blocks/3'
        o = b + '/ops/5'
        t = b + '/term'
        cases = [
            (1, 1, 'module', '/module', False, False, False, False),
            (2, 2, 'exports', '/exports', False, False, False, False),
            (3, 3, 'function', f, True, False, False, False),
            (4, 4, 'block', b, True, True, False, False),
            (5, 5, 'instruction', o, True, True, True, False),
            (6, 6, 'terminator', t, True, True, False, False),
            (7, 11, 'value_definition', f + '/params/4', True, False, False, True),
            (7, 12, 'value_definition', b + '/params/4', True, True, False, True),
            (7, 13, 'value_definition', o + '/out/4', True, True, True, True),
            (8, 14, 'value_use', o + '/args/4', True, True, True, True),
            (8, 15, 'value_use', t + '/values/4', True, True, False, True),
            (8, 16, 'value_use', t + '/args/4', True, True, False, True),
            (8, 17, 'value_use', t + '/then/args/4', True, True, False, True),
            (8, 18, 'value_use', t + '/else/args/4', True, True, False, True),
            (8, 19, 'value_use', t + '/cond', True, True, False, False),
            (9, 20, 'function_reference', o + '/attrs/function', True, True, True, False),
            (10, 21, 'block_reference', t + '/target', True, True, False, False),
            (10, 22, 'block_reference', t + '/then/target', True, True, False, False),
            (10, 23, 'block_reference', t + '/else/target', True, True, False, False),
            (11, 24, 'returned_loan_origin', f + '/return_loans/4', True, False, False, True),
            (13, 25, 'attributes', o + '/attrs', True, True, True, False),
            (12, 26, 'expanded_value_definition', b + '/params/4', True, True, False, True),
        ]
        records = []
        for kind, code, _, _, fn, block, op, item in cases:
            flags = 1 if kind in (2, 3, 4, 5, 6, 13) else 2 if kind == 11 else 0
            records.append(record(kind, code, span=(18, 23),
                value=None if flags == 1 else (18, 23), flags=flags,
                fn=(2, 0, 6) if fn else None, block=(3, 7, 16) if block else None,
                op=5 if op else MISSING, item=4 if item else 0))
        nodes = decode_positions(raw, b''.join(records))
        self.assertEqual([(n['kind'], n['path']) for n in nodes], [(c[2], c[3]) for c in cases])
        for node, case in zip(nodes, cases):
            with self.subTest(path=case[3]):
                self.assertEqual(node.get('function'), 'fnname' if case[4] else None)
                self.assertEqual(node.get('block'), 'blockname' if case[5] else None)
                if case[0] in (2, 3, 4, 5, 6, 13):
                    self.assertNotIn('value', node)
                else:
                    self.assertEqual(node['value'], 'value')
        self.assertEqual(nodes[-1]['origin_path'], f + '/params/4')

    def test_unicode_columns_keep_original_crlf_and_eof_byte_offsets(self):
        raw = 'é😀\tname\r\n汉字 block'.encode()
        nodes = decode_positions(raw,
            record(1, 1, span=(7, 11), value=(7, 11), flags=0)
            + record(1, 1, span=(20, 25), value=(20, 25), flags=0, line=2))
        self.assertEqual(nodes, [
            {'path': '/module', 'kind': 'module', 'line': 1, 'column': 4,
             'end_line': 1, 'end_column': 8, 'byte_start': 7, 'byte_end': 11, 'value': 'name'},
            {'path': '/module', 'kind': 'module', 'line': 2, 'column': 4,
             'end_line': 2, 'end_column': 9, 'byte_start': 20, 'byte_end': 25, 'value': 'block'},
        ])

    def test_multiline_span_is_mechanically_expanded(self):
        raw = 'aé\nz'.encode()
        node, = decode_positions(raw, record(2, 2, span=(0, 5)))
        self.assertEqual((node['line'], node['column'], node['end_line'], node['end_column']),
                         (1, 1, 2, 2))

    def test_escaped_loan_strings_keep_actual_item_indices_and_null_has_no_value(self):
        raw = b'f ["plain","\\u0070","\\\"quoted\\\"",null,"\\ud83d\\ude00"]'
        tokens = [b'"plain"', b'"\\u0070"', b'"\\\"quoted\\\""', b'null', b'"\\ud83d\\ude00"']
        records = []
        for item, token in enumerate(tokens):
            begin = raw.index(token)
            if token == b'null':
                records.append(record(11, 24, span=(begin, begin + 4), fn=(7, 0, 1), item=item, flags=3))
            else:
                span = (begin + 1, begin + len(token) - 1)
                records.append(record(11, 24, span=span, value=span, fn=(7, 0, 1), item=item, flags=2))
        nodes = decode_positions(raw, b''.join(records))
        self.assertEqual([n['path'] for n in nodes], [f'/functions/7/return_loans/{i}' for i in range(5)])
        self.assertEqual([n.get('value') for n in nodes], ['plain', 'p', '"quoted"', None, '😀'])
        self.assertNotIn('value', nodes[3])
        self.assertEqual([raw[n['byte_start']:n['byte_end']] for n in nodes],
                         [b'plain', b'\\u0070', b'\\"quoted\\"', b'null', b'\\ud83d\\ude00'])

    def test_empty_json_string_is_a_value_without_identifier_admission(self):
        raw = b'f [""]'
        node, = decode_positions(raw, record(11, 24, span=(4, 4), value=(4, 4), fn=(0, 0, 1), flags=2))
        self.assertEqual(node['value'], '')
        self.assertEqual(node['column'], node['end_column'])

    def test_expansion_value_may_point_to_an_earlier_source_token(self):
        raw = b'f b origin\n*'
        node, = decode_positions(raw, record(12, 26, span=(11, 12), value=(4, 10),
            fn=(5, 0, 1), block=(6, 2, 3), item=7, line=2, flags=0))
        self.assertEqual(node, {'path': '/functions/5/blocks/6/params/7',
            'kind': 'expanded_value_definition', 'line': 2, 'column': 1,
            'end_line': 2, 'end_column': 2, 'byte_start': 11, 'byte_end': 12,
            'function': 'f', 'block': 'b', 'value': 'origin', 'origin_path': '/functions/5/params/7'})

    def test_duplicate_paths_and_unverified_core_indices_preserve_record_order(self):
        raw = b'f a b'
        first = record(7, 11, span=(2, 3), value=(2, 3), fn=(MISSING - 1, 0, 1), item=99, flags=0)
        second = record(7, 11, span=(4, 5), value=(4, 5), fn=(MISSING - 1, 0, 1), item=99, flags=0)
        nodes = decode_positions(raw, second + first + second)
        self.assertEqual([n['value'] for n in nodes], ['b', 'a', 'b'])
        self.assertEqual(len({n['path'] for n in nodes}), 1)
        self.assertIsNot(nodes[0], nodes[2])

    def test_empty_records_and_exact_count_limit(self):
        self.assertEqual(decode_positions(b'', b''), [])
        wire = record(1, 1, value=(0, 1), flags=0)
        self.assertEqual(len(decode_positions(b'x', wire * 2)), 2)
        with self.assertRaises(ValueError):
            decode_positions(b'x', wire * 3)

    def test_rejects_wrong_types_framing_and_source_budget(self):
        for raw, records in [('x', b''), (bytearray(b'x'), b''), (b'x', bytearray()),
                             (b'x', b'\0' * 127), (b'x', b'\0' * 129),
                             (b'x' * ((1 << 20) + 1), b'')]:
            with self.subTest(types=(type(raw), type(records)), bytes=len(records)):
                with self.assertRaises(ValueError):
                    decode_positions(raw, records)

    def test_rejects_invalid_utf8_even_without_records(self):
        for raw in (b'\xff', b'\xc0\xaf', b'\xed\xa0\x80', b'\xe2\x82'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    decode_positions(raw, b'')

    def test_all_source_offset_fields_require_utf8_boundaries(self):
        raw = 'f b é'.encode()
        wire = record(8, 14, span=(0, 6), value=(0, 1), fn=(0, 0, 1), block=(0, 2, 3), op=0, flags=0)
        for field in (6, 7, 8, 9, 12, 13, 14, 15):
            with self.subTest(field=field):
                candidate = changed(wire, field + 1, 6) if field in (8, 12, 14) else wire
                with self.assertRaisesRegex(ValueError, 'UTF-8 boundaries'):
                    decode_positions(raw, changed(candidate, field, 5))

    def test_rejects_unknown_or_incompatible_kind_path_and_flags(self):
        wire = record(1, 1, value=(0, 1), flags=0)
        for field, value in [(0, 0), (0, 14), (0, 2), (1, 0), (1, 7), (1, 27),
                             (1, 2), (11, 1), (11, 2), (11, 3), (11, 4), (11, MISSING)]:
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    decode_positions(b'x', changed(wire, field, value))

    def test_rejects_context_sentinel_disagreement(self):
        raw = b'f b x'
        wire = record(8, 14, span=(4, 5), value=(4, 5), fn=(0, 0, 1), block=(0, 2, 3), op=0, flags=0)
        for field in (2, 3, 4, 5, 12, 13, 14, 15):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    decode_positions(raw, changed(wire, field, MISSING))
        module = record(1, 1, value=(4, 5), flags=0)
        for field in (2, 3, 4, 12, 13, 14, 15):
            with self.subTest(unexpected_context=field):
                with self.assertRaises(ValueError):
                    decode_positions(raw, changed(module, field, 0))

    def test_rejects_wrong_line_reversed_and_outside_ranges(self):
        raw = b'x\ny'
        wire = record(1, 1, span=(2, 3), value=(2, 3), line=2, flags=0)
        for field, value in [(10, 0), (10, 1), (10, MISSING), (6, 4), (7, 1),
                             (7, 4), (8, MISSING), (9, MISSING), (9, 1)]:
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    decode_positions(raw, changed(wire, field, value))

    def test_rejects_non_ascii_name_values_and_context(self):
        raw = 'f b é'.encode()
        wire = record(8, 14, span=(4, 6), value=(4, 6), fn=(0, 0, 1), block=(0, 2, 3), op=0, flags=0)
        with self.assertRaises(ValueError):
            decode_positions(raw, wire)
        wire = record(3, 3, span=(0, 6), fn=(0, 4, 6))
        with self.assertRaises(ValueError):
            decode_positions(raw, wire)

    def test_rejects_bad_complete_json_strings_and_absent_value_offsets(self):
        for raw, span in [(b'f ["\\q"]', (4, 6)), (b'f ["x" "y"]', (4, 9)),
                          (b'f ["\x01"]', (4, 5)), (b'f [x]', (3, 4)), (b'f ["x"]', (0, 1))]:
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    decode_positions(raw, record(11, 24, span=span, value=span, fn=(0, 0, 1), flags=2))
        raw = b'f null'
        wire = record(11, 24, span=(2, 6), fn=(0, 0, 1), flags=3)
        for field in (8, 9):
            with self.subTest(null_value_offset=field):
                with self.assertRaises(ValueError):
                    decode_positions(raw, changed(wire, field, 2))

    def test_maximum_source_is_indexed_without_an_assembly_parser(self):
        raw = b'x' * (1 << 20)
        end = len(raw)
        wire = record(1, 1, span=(end - 1, end), value=(end - 1, end), flags=0)
        nodes = decode_positions(raw, wire * 128)
        self.assertEqual(len(nodes), 128)
        self.assertEqual((nodes[-1]['column'], nodes[-1]['end_column']), (end, end + 1))
        self.assertEqual(nodes[-1]['value'], 'x')
        self.assertNotIn('admitted', nodes[-1])


if __name__ == '__main__':
    unittest.main()
