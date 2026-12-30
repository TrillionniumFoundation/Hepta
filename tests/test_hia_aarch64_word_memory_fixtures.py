"""Keep the original word-memory corpus and a constant-size borrowed caller loop."""
from hashlib import sha256
import json
import unittest

from tools.hia_aarch64_word_memory_fixtures import borrowed_case, borrowed_rows, bounds_rows, owned_case


class BorrowedWordCallerTests(unittest.TestCase):
    def test_original_qualification_matrix_and_trace(self):
        rows = borrowed_rows()
        matrix = {'schema': 'hepta.aarch64-v9.independent-inputs.v1', 'borrowed_cases': rows,
                  'bounds_cases': bounds_rows(), 'owned_cases': owned_case()['rows']}
        raw = (json.dumps(matrix, indent=2, sort_keys=True) + '\n').encode()
        # Both original ARM64 jobs retained this complete WORD_INPUTS.json.
        self.assertEqual(sha256(raw).hexdigest(),
                         '66e2d19bb3801cb372e82445a58d0634e823b3adcef96df98b30915e9274edd7')
        self.assertEqual(len(rows), 240)
        spec = borrowed_case(rows)
        self.assertEqual(spec['foreign'], (('f0', 64),))
        self.assertEqual(spec['expected_lines'],
                         [f'HIA_DIRECT_AARCH64 case {i} 8' for i in range(240)]
                         + ['HIA_AARCH64 resources 0 0 0 0'])

    def test_each_original_row_in_order_and_one_check_loop(self):
        rows = borrowed_rows()
        caller = borrowed_case(rows)['caller']
        head, rest = caller.split('} cases[] = {\n')
        table, body = rest.split('\n};\n')
        actual = json.loads('[' + table.rstrip(',').replace('{', '[').replace('}', ']') + ']')
        self.assertEqual(actual, [[row[key] for key in
                                   ('size', 'command', 'initial', 'target_after', 'result_after')]
                                  for row in rows])
        # Increasing the corpus must add data only, never another copy of the checks.
        smaller = borrowed_case(rows[:1])['caller']
        self.assertTrue(smaller.startswith(head))
        self.assertEqual(smaller.split('\n};\n')[-1], body)
        self.assertIn('n < sizeof(cases) / sizeof(cases[0]); ++n', body)
        self.assertEqual(body.count('f0('), 1)
        self.assertEqual(body.count('trace_case(n, 8);'), 1)
        self.assertIn('source[i + 1] != cases[n].command[i]', body)
        self.assertIn('target[i + 1] != cases[n].target_after[i]', body)
        self.assertIn('result[i + 1] != cases[n].result_after[i]', body)
        for check in ('source[0]', 'source[18]', 'target[0]', 'target[65]', 'result[0]', 'result[9]'):
            self.assertIn(check, body)


if __name__ == '__main__':
    unittest.main()
