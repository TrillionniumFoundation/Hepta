"""Complete retained source controls for the shared-stage continuation route."""
import ast
from copy import deepcopy
from pathlib import Path
import unittest

from tools import hia_current_continuation_shared_source as current

ROOT = Path(__file__).resolve().parents[1]


class CurrentContinuationSharedSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = current.load_profile(ROOT)

    def test_all_three_complete_sources_recover_original_bytes_and_ast(self):
        report = current.verify(ROOT)
        self.assertEqual(report['source_paths'], 3)
        self.assertIs(report['complete_byte_and_ast_inverses_verified'], True)
        for path in current.PATHS:
            with self.subTest(path=path):
                raw = (ROOT / path).read_bytes()
                row = self.profile['relations'][path]
                old = current.predecessor(path, raw, profile=self.profile)
                self.assertEqual(old, row['before_source'].encode())
                selected = current.ast_transform(ast.parse(old), row['ast_edits'])
                self.assertEqual(current.dump(selected), current.dump(ast.parse(raw)))
                restored = current.ast_transform(selected, row['ast_edits'], reverse=True)
                self.assertEqual(current.dump(restored), current.dump(ast.parse(old)))

    def test_comment_body_unknown_path_and_nonbytes_drift_are_rejected(self):
        path = current.PATHS[0]
        raw = (ROOT / path).read_bytes()
        for value in (raw + b'\n# undeclared\n', raw[:-1], bytearray(raw),
                      raw.replace(b'len(matches) == count', b'len(matches) >= 0')):
            with self.subTest(type=type(value).__name__, size=len(value)):
                with self.assertRaises(ValueError):
                    current.predecessor(path, value, profile=self.profile)
        with self.assertRaises(ValueError):
            current.predecessor('tools/unknown.py', raw, profile=self.profile)

    def test_duplicate_ast_selection_and_changed_assertion_are_rejected(self):
        row = self.profile['relations'][current.PATHS[0]]
        edit = row['ast_edits'][0]
        duplicated = ast.parse('x = ' + edit['before'] + '\ny = ' + edit['before'])
        with self.assertRaisesRegex(ValueError, 'selection count'):
            current.ast_transform(duplicated, [edit])
        path = current.PATHS[2]
        changed = deepcopy(self.profile['relations'][path])
        changed['after_source'] = changed['after_source'].replace('changed, 61', 'changed, 0')
        with self.assertRaises(ValueError):
            current.checked_relation(path, changed)

    def test_original_release_assertions_limits_and_metadata_route_remain(self):
        row = self.profile['relations'][current.PATHS[2]]
        self.assertEqual(len(row['test_methods']), 8)
        self.assertIn('self.assertEqual(changed, 61)', row['before_source'])
        self.assertIn('self.assertEqual(changed, 61)', row['after_source'])
        self.assertIn('shared.predecessor(raw, stage, profile=self.shared_profile)', row['after_source'])
        self.assertIn('component.predecessor(raw)', row['after_source'])
        preparer = (ROOT / 'tools/hia_native_continuation_prepare.py').read_text()
        self.assertIn('from tools import hia_current_public_proof_binding as proof', preparer)
        self.assertEqual(self.profile['metadata_binding_module'], 'tools.hia_current_public_proof_binding')
        author_tests = self.profile['relations'][current.PATHS[1]]['after_source']
        for value in ("'qualification_wall_limit_seconds': 180", "'cleanup_wall_limit_seconds': 3",
                      'for repetition in range(2)', '_unchanged_selection(selection)'):
            self.assertIn(value, author_tests)
        report = current.verify(ROOT)
        for name in current.FALSE_CLAIMS:
            self.assertIs(report[name], False)


if __name__ == '__main__':
    unittest.main()
