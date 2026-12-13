"""Current ABI routing and native-only builder admission controls."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import hia_selfhost_keyword_child as prior_child
from tools import hia_selfhost_keyword_child_v2 as current_child
from tools import hia_selfhost_keyword_current_cases as cases
from tools.build_hia_keyword_current import build


class KeywordCurrentTests(unittest.TestCase):
    def test_current_and_prior_observers_keep_distinct_complete_table_spans(self):
        self.assertEqual((prior_child.TABLE_START, prior_child.TABLE_END), (1016592, 1021888))
        self.assertEqual((current_child.TABLE_START, current_child.TABLE_END), (1035032, 1040712))
        self.assertEqual(current_child.LIMIT, prior_child.LIMIT)
        self.assertEqual(cases.CHILD.name, 'hia_selfhost_keyword_child_v2.py')

    def test_current_complete_plan_contains_every_lookup_and_original_abi_pair(self):
        plan = cases.case_plan((cases.ROOT / 'examples/hia_bootstrap/bytesum.hepta').read_bytes())
        actual, expected, keyword_pairs, program_pairs, abi_pairs = plan
        self.assertEqual(len(actual), 5369)
        self.assertEqual(len(keyword_pairs), 2624)
        self.assertEqual(len(program_pairs), 45)
        self.assertEqual(len(abi_pairs), 7)
        self.assertEqual(expected['initializer-only'], 5680)
        self.assertEqual(len({row['id'] for row in actual}), len(actual))
        self.assertTrue(set(expected) <= {row['id'] for row in actual})

    def test_current_observer_refuses_a_prior_request_before_any_image_read(self):
        with tempfile.TemporaryDirectory(prefix='hia-keyword-schema-') as temporary:
            path = Path(temporary) / 'request.json'
            path.write_text(json.dumps({'schema': 'hepta.hia.keyword-module-observer-request.v1'}))
            result = subprocess.run([sys.executable, '-I', '-S', '-B', str(cases.CHILD), str(path)],
                                    capture_output=True, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'unknown observer request', result.stderr)

    def test_native_keyword_builder_refuses_hosted_cold_before_creating_output(self):
        with tempfile.TemporaryDirectory(prefix='hia-keyword-native-gate-') as temporary:
            root = Path(temporary)
            compiler, cold, output = root / 'compiler', root / 'cold.json', root / 'output'
            compiler.write_bytes(b'not an admitted native compiler')
            cold.write_text(json.dumps({'schema': 'hepta.hia.selfhost-cold-replay.v1',
                                        'status': 'COLD_SELFHOST_REPLAY_PASS'}))
            with self.assertRaisesRegex(ValueError, 'native-v2'):
                build(output, compiler, cold)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
